//go:build integration

package jobs

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"sync"
	"syscall"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/digest"
)

type cliReply struct {
	State    State            `json:"state"`
	Issue    *ingestion.Issue `json:"issue"`
	Admitted bool             `json:"production_admitted"`
}

func TestNativeJobs(t *testing.T) {
	if os.Getenv("MAPS_INGEST_FIXTURE") != "owned-disposable" {
		t.Fatal("use make ingestion-jobs-test")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 150*time.Second)
	defer cancel()
	raw, _ := os.ReadFile("/secrets/operator_dsn")
	dsn := strings.TrimSpace(string(raw))
	admin, err := pgx.Connect(ctx, dsn)
	if err != nil {
		t.Fatal("database unavailable")
	}
	defer admin.Close(context.Background())
	if err = database.Bootstrap(ctx, admin); err != nil {
		t.Fatal(err)
	}
	if _, err = database.Migrate(ctx, admin); err != nil {
		t.Fatal(err)
	}
	if _, err = database.Fixtures(ctx, admin, true); err != nil {
		t.Fatal(err)
	}
	raw, _ = os.ReadFile("/secrets/ingest_dsn")
	workerDSN := strings.TrimSpace(string(raw))
	cfg, _ := pgx.ParseConfig(workerDSN)
	var sql string
	if err = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, cfg.User, cfg.Password).Scan(&sql); err != nil {
		t.Fatal("role SQL")
	}
	if _, err = admin.Exec(ctx, sql); err != nil {
		t.Fatal("role setup")
	}
	if _, err = admin.Exec(ctx, `GRANT maps_ingest TO `+pgx.Identifier{cfg.User}.Sanitize()); err != nil {
		t.Fatal("role grant")
	}
	scalar := func(query string, args ...any) string {
		t.Helper()
		var s string
		if err := admin.QueryRow(ctx, query, args...).Scan(&s); err != nil {
			t.Fatal(err)
		}
		return s
	}
	const serving = `SELECT json_agg(s ORDER BY id)::text FROM(SELECT id,revision,public.ST_AsEWKB(geom) geom FROM spatial.engineering_fixtures UNION ALL SELECT id,revision,public.ST_AsEWKB(geom) FROM routing.engineering_fixtures UNION ALL SELECT id,revision,public.ST_AsEWKB(geom) FROM tiles_public.engineering_fixtures)s`
	baseline := scalar(serving)
	observer, err := pgx.Connect(ctx, dsn)
	if err != nil {
		t.Fatal(err)
	}
	defer observer.Close(context.Background())
	// A separate live HTTP fixture reads actual unchanged serving rows. It is
	// not a product activation API or a rendered browser journey.
	servingConn, _ := pgx.Connect(ctx, dsn)
	defer servingConn.Close(context.Background())
	var mu sync.Mutex
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		mu.Lock()
		defer mu.Unlock()
		var s string
		if err := servingConn.QueryRow(r.Context(), serving).Scan(&s); err != nil {
			w.WriteHeader(503)
			return
		}
		_, _ = io.WriteString(w, s)
	}))
	defer server.Close()
	checkLive := func() {
		t.Helper()
		c := http.Client{Timeout: time.Second}
		r, e := c.Get(server.URL)
		if e != nil {
			t.Fatal(e)
		}
		b, _ := io.ReadAll(r.Body)
		r.Body.Close()
		if r.StatusCode != 200 || string(b) != baseline {
			t.Fatal("live serving A changed")
		}
		t.Logf("live_serving status=200 sha256=%s", digest.Hex(b))
	}
	workspace := "/state/jobs"
	if err := Init(workspace, "fixture"); err != nil {
		t.Fatal(err)
	}
	var sequence int
	release := func() string { sequence++; return fmt.Sprintf("00000000-0000-4000-8000-%012d", sequence) }
	args := func(w, id, name string, extra ...string) []string {
		return append([]string{"run", "--workspace", w, "--owner", "fixture", "--release", id, "--root", "/fixtures", "--manifest", name + "-manifest.json", "--dsn-file", "/secrets/ingest_dsn", "--local-insecure"}, extra...)
	}
	decode := func(t *testing.T, output []byte, want string, commandErr error) cliReply {
		t.Helper()
		var r cliReply
		if json.Unmarshal(output, &r) != nil {
			t.Fatalf("unsafe command output %q", output)
		}
		if bytes.Contains(output, []byte(cfg.Password)) {
			t.Fatal("secret leak")
		}
		if want == "" {
			if commandErr != nil || r.Issue != nil || r.Admitted {
				t.Fatalf("command failed: %s", output)
			}
		} else if commandErr == nil || r.Issue == nil || r.Issue.Code != want {
			t.Fatalf("want %s got %s", want, output)
		}
		return r
	}
	invoke := func(t *testing.T, a []string, want string) cliReply {
		t.Helper()
		b, e := exec.CommandContext(ctx, "/maps-jobs", a...).CombinedOutput()
		r := decode(t, b, want, e)
		t.Logf("argv=%q result=%s", a, bytes.TrimSpace(b))
		return r
	}
	wait := func(t *testing.T, predicate func() bool) {
		t.Helper()
		end := time.Now().Add(4 * time.Second)
		for time.Now().Before(end) {
			if predicate() {
				return
			}
			time.Sleep(5 * time.Millisecond)
		}
		t.Fatal("bounded barrier not reached")
	}
	states := func(w, id string) []State {
		t.Helper()
		p := filepath.Join(w, "candidates", id)
		entries, e := os.ReadDir(p)
		if e != nil {
			t.Fatal(e)
		}
		out := []State{}
		for _, entry := range entries {
			if !strings.HasPrefix(entry.Name(), "event-") {
				continue
			}
			b, _ := os.ReadFile(filepath.Join(p, entry.Name()))
			var s State
			if json.Unmarshal(b, &s) != nil {
				t.Fatal("invalid event")
			}
			out = append(out, s)
		}
		return out
	}
	blocked := func(t *testing.T, id string, command *exec.Cmd) {
		t.Helper()
		wait(t, func() bool {
			var n int
			e := observer.QueryRow(ctx, `SELECT count(*) FROM pg_stat_activity WHERE application_name='maps-jobs' AND wait_event_type='Lock'`).Scan(&n)
			return e == nil && n > 0
		})
		events := states(workspace, id)
		if events[len(events)-1].Checkpoint != "parsed" {
			t.Fatal("SQL barrier did not retain parse")
		}
	}
	lockTable := func() pgx.Tx {
		t.Helper()
		tx, e := admin.Begin(ctx)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = tx.Exec(ctx, `LOCK ingest.objects IN ACCESS EXCLUSIVE MODE`); e != nil {
			t.Fatal(e)
		}
		return tx
	}
	count := func(id string) string {
		return scalar(`SELECT count(*)::text FROM ingest.features WHERE release_id=$1`, id)
	}
	checkLive()
	t.Run("CheckpointCrashesPreserveConcurrentCandidateAndServing", func(t *testing.T) {
		startChild := func(id, checkpoint string) *exec.Cmd {
			t.Helper()
			cmd := exec.CommandContext(ctx, "/jobs.test", "-test.run", "^TestJobCheckpointCrashHelper$", "-test.timeout", "35s")
			cmd.Env = append(os.Environ(), "MAPS_JOB_CRASH_RELEASE="+id, "MAPS_JOB_CRASH_CHECKPOINT="+checkpoint)
			if e := cmd.Start(); e != nil {
				t.Fatal(e)
			}
			t.Cleanup(func() { _ = cmd.Process.Kill() })
			wait(t, func() bool { _, e := os.Stat("/state/checkpoint-" + id + ".ready"); return e == nil })
			return cmd
		}
		capture := func(id string) string {
			t.Helper()
			var all []byte
			entries, e := os.ReadDir(filepath.Join(workspace, "candidates", id))
			if e != nil {
				t.Fatal(e)
			}
			for _, entry := range entries {
				if entry.Name() == "parsed.json" || strings.HasPrefix(entry.Name(), "event-") {
					raw, e := os.ReadFile(filepath.Join(workspace, "candidates", id, entry.Name()))
					if e != nil {
						t.Fatal(e)
					}
					all = append(all, []byte(entry.Name())...)
					all = append(all, raw...)
				}
			}
			return digest.Hex(all)
		}
		otherID := release()
		other := startChild(otherID, "parsed")
		otherBefore := capture(otherID)
		for _, checkpoint := range []string{"acquired", "parsed", "staged"} {
			id := release()
			child := startChild(id, checkpoint)
			if e := child.Process.Kill(); e != nil {
				t.Fatal(e)
			}
			if e := child.Wait(); e == nil {
				t.Fatal("checkpoint child was not killed")
			}
			resumed := invoke(t, args(workspace, id, "small"), "")
			if resumed.State.Status != "succeeded" || resumed.State.Attempts != 2 || count(id) != "2" || capture(otherID) != otherBefore || other.Process.Signal(syscall.Signal(0)) != nil {
				t.Fatal("cross-candidate mutation or failed recovery", checkpoint)
			}
			interruptions := 0
			for _, event := range states(workspace, id) {
				if event.Status == "interrupted" {
					interruptions++
				}
			}
			if interruptions != 1 {
				t.Fatal("lost first killed attempt", checkpoint, interruptions)
			}
			checkLive()
			t.Logf("checkpoint=%s actual_sigkill=true resumed_sha256=%s attempts=2 concurrent_candidate_sha256=%s serving_unchanged=true", checkpoint, resumed.State.OutputSHA, otherBefore)
		}
		if e := other.Process.Kill(); e != nil {
			t.Fatal(e)
		}
		_ = other.Wait()
		if r := invoke(t, args(workspace, otherID, "small"), ""); r.State.Status != "succeeded" || count(otherID) != "2" {
			t.Fatal("independent candidate recovery")
		}
	})
	t.Run("ChangedUpstreamURLRetainsOriginalAndQuarantinesCandidate", func(t *testing.T) {
		readSource := func(name string) (map[string]any, []byte) {
			t.Helper()
			raw, err := os.ReadFile("/fixtures/" + name + "-manifest.json")
			if err != nil {
				t.Fatal(err)
			}
			var m map[string]any
			if json.Unmarshal(raw, &m) != nil {
				t.Fatal("manifest")
			}
			body, err := os.ReadFile("/fixtures/" + m["original_object_uri"].(string))
			if err != nil {
				t.Fatal(err)
			}
			if digest.Hex(body) != m["sha256"] {
				t.Fatal("immutable source hash")
			}
			return m, body
		}
		good, original := readSource("upstream-good")
		changed, _ := readSource("upstream-changed")
		if good["origin_url"] != changed["origin_url"] || good["sha256"] == changed["sha256"] {
			t.Fatal("changing URL fixture is not distinct")
		}
		goodID, badID := release(), release()
		if r := invoke(t, args(workspace, goodID, "upstream-good"), ""); r.State.Status != "succeeded" {
			t.Fatal("last-good source")
		}
		rejected := invoke(t, args(workspace, badID, "upstream-changed"), "MALFORMED_JSON")
		if rejected.State.Status != "failed" || rejected.State.Reason != "MALFORMED_JSON" || count(badID) != "0" || count(goodID) != "2" {
			t.Fatal("bad source escaped quarantine")
		}
		_, stillOriginal := readSource("upstream-good")
		if !bytes.Equal(original, stillOriginal) {
			t.Fatal("latest URL replaced immutable original")
		}
		checkLive()
		t.Logf("same_upstream_url=true old_sha256=%s changed_sha256=%s candidate_failure=MALFORMED_JSON original_and_serving_preserved=true", good["sha256"], changed["sha256"])
	})
	t.Run("P04T020ConcurrentAndRepeated", func(t *testing.T) {
		id := release()
		tx := lockTable()
		defer tx.Rollback(ctx)
		cmd := exec.CommandContext(ctx, "/maps-jobs", args(workspace, id, "small")...)
		var out bytes.Buffer
		cmd.Stdout = &out
		cmd.Stderr = &out
		if err := cmd.Start(); err != nil {
			t.Fatal(err)
		}
		defer cmd.Process.Kill()
		defer func() { t.Logf("retained_worker_output=%s", out.Bytes()) }()
		blocked(t, id, cmd)
		invoke(t, args(workspace, id, "small"), "JOB_BUSY")
		other := "/state/other-jobs"
		if e := Init(other, "fixture"); e != nil {
			t.Fatal(e)
		}
		invoke(t, args(other, id, "small"), "JOB_BUSY")
		if err := tx.Commit(ctx); err != nil {
			t.Fatal(err)
		}
		e := cmd.Wait()
		first := decode(t, out.Bytes(), "", e)
		t.Logf("concurrent_primary=%s", out.Bytes())
		again := invoke(t, args(workspace, id, "small"), "")
		remote := invoke(t, args(other, id, "small"), "")
		if remote.State.OutputSHA != first.State.OutputSHA {
			t.Fatal("cross-workspace duplicate changed output")
		}
		if first.State.Status != "succeeded" || again.State.Event != first.State.Event || again.State.OutputSHA != first.State.OutputSHA || count(id) != "2" {
			t.Fatal("duplicate effect/history or unstable output")
		}
		var actual int64
		entries, e := os.ReadDir(filepath.Join(workspace, "candidates", id))
		if e != nil {
			t.Fatal(e)
		}
		for _, entry := range entries {
			info, e := entry.Info()
			if e != nil {
				t.Fatal(e)
			}
			actual += info.Size()
		}
		if first.State.TotalWritten != actual+ReserveBytes || first.State.PeakScratch != actual+ReserveBytes {
			t.Fatalf("logical scratch counters differ: %+v actual=%d", first.State, actual)
		}
		checkLive()
	})
	t.Run("P04T021KilledAfterParsedCheckpoint", func(t *testing.T) {
		id := release()
		r := invoke(t, args(workspace, id, "small", "--steps", "2"), "")
		if r.State.Status != "paused" || r.State.Checkpoint != "parsed" {
			t.Fatal("missing parse checkpoint")
		}
		parsed := filepath.Join(workspace, "candidates", id, "parsed.json")
		before, _ := os.Stat(parsed)
		body, _ := os.ReadFile(parsed)
		tx := lockTable()
		cmd := exec.CommandContext(ctx, "/maps-jobs", args(workspace, id, "small")...)
		if e := cmd.Start(); e != nil {
			t.Fatal(e)
		}
		defer cmd.Process.Kill()
		blocked(t, id, cmd)
		if e := cmd.Process.Kill(); e != nil {
			t.Fatal(e)
		}
		if e := cmd.Wait(); e == nil {
			t.Fatal("worker not killed")
		}
		if e := tx.Commit(ctx); e != nil {
			t.Fatal(e)
		}
		resumed := invoke(t, args(workspace, id, "small"), "")
		clean := invoke(t, args(workspace, release(), "small"), "")
		after, _ := os.Stat(parsed)
		current, _ := os.ReadFile(parsed)
		if !before.ModTime().Equal(after.ModTime()) || !bytes.Equal(body, current) || resumed.State.OutputSHA != clean.State.OutputSHA || count(id) != "2" {
			t.Fatal("checkpoint replay or output mismatch")
		}
		interrupted, acquired, parsedEvents := 0, 0, 0
		last := ""
		for _, s := range states(workspace, id) {
			if s.Status == "interrupted" {
				interrupted++
			}
			if s.Checkpoint != last {
				if s.Checkpoint == "acquired" {
					acquired++
				}
				if s.Checkpoint == "parsed" {
					parsedEvents++
				}
			}
			last = s.Checkpoint
		}
		if interrupted != 1 || acquired != 1 || parsedEvents != 1 {
			t.Fatal("history lost interruption or duplicated accepted steps")
		}
		t.Logf("killed_worker resumed_sha256=%s parse_mtime_unchanged=true acquired_events=%d parsed_events=%d interruptions=%d", resumed.State.OutputSHA, acquired, parsedEvents, interrupted)
	})
	t.Run("P04T021LostDatabaseCommitAcknowledgement", func(t *testing.T) {
		id := release()
		invoke(t, args(workspace, id, "small", "--steps", "2"), "")
		raw, e := os.ReadFile(filepath.Join(workspace, "candidates", id, "parsed.json"))
		if e != nil {
			t.Fatal(e)
		}
		var object ingestion.Object
		_ = json.Unmarshal(raw, &object)
		conn, e := pgx.Connect(ctx, workerDSN)
		if e != nil {
			t.Fatal(e)
		}
		want, e := stage(ctx, conn, id, &object)
		conn.Close(ctx)
		if e != nil {
			t.Fatal(e)
		}
		// Fault boundary: database really committed, durable job event remains
		// parsed because the process never received/persisted the commit result.
		r := invoke(t, args(workspace, id, "small"), "")
		if r.State.OutputSHA != want || count(id) != "2" {
			t.Fatal("lost commit duplicated or changed output")
		}
		t.Log("actual committed DB effect reconciled from parsed checkpoint")
	})
	t.Run("IdentityCorruptionAndCompletedCleanupDenied", func(t *testing.T) {
		id := release()
		invoke(t, args(workspace, id, "small", "--steps", "1"), "")
		invoke(t, args(workspace, id, "small", "--compression", "gzip"), "JOB_IDENTITY_CONFLICT")
		invoke(t, args(workspace, id, "small"), "")
		invoke(t, []string{"cleanup", "--workspace", workspace, "--owner", "fixture", "--release", id}, "CLEANUP_INELIGIBLE")
		id = release()
		invoke(t, args(workspace, id, "small", "--steps", "2"), "")
		p := filepath.Join(workspace, "candidates", id, "parsed.json")
		if e := os.WriteFile(p, []byte("corrupted"), 0600); e != nil {
			t.Fatal(e)
		}
		r := invoke(t, args(workspace, id, "small"), "CHECKPOINT_CORRUPT")
		if r.State.Status != "failed" || count(id) != "0" {
			t.Fatal("corrupt checkpoint staged")
		}
	})
	t.Run("P04T022ActualENOSPCAndRetry", func(t *testing.T) {
		w := "/scratch-full/jobs"
		if e := Init(w, "fixture"); e != nil {
			t.Fatal(e)
		}
		id := release()
		invoke(t, args(w, id, "heavy", "--steps", "1"), "")
		var stat syscall.Statfs_t
		if e := syscall.Statfs("/scratch-full", &stat); e != nil {
			t.Fatal(e)
		}
		available := int64(stat.Bavail) * int64(stat.Bsize)
		leave := int64(80 * 1024)
		f, e := os.Create("/scratch-full/owned-fill")
		if e != nil {
			t.Fatal(e)
		}
		_, e = io.CopyN(f, zeroReader{}, available-leave)
		if e == nil {
			e = f.Sync()
		}
		f.Close()
		if e != nil {
			t.Fatal(e)
		}
		r := invoke(t, args(w, id, "heavy"), "SCRATCH_FULL")
		if r.State.Status != "failed" || r.State.Reason != "SCRATCH_FULL" || r.State.Checkpoint != "acquired" || count(id) != "0" {
			t.Fatalf("missing actual scratch failure %+v", r.State)
		}
		checkLive()
		if e = os.Remove("/scratch-full/owned-fill"); e != nil {
			t.Fatal(e)
		}
		r = invoke(t, args(w, id, "heavy"), "")
		if r.State.Status != "succeeded" || count(id) != "900" {
			t.Fatal("disk retry failed")
		}
		events, _ := os.ReadDir(filepath.Join(w, "candidates", id))
		_ = os.Mkdir("/state/enospc-events", 0700)
		for _, event := range events {
			if strings.HasPrefix(event.Name(), "event-") {
				b, _ := os.ReadFile(filepath.Join(w, "candidates", id, event.Name()))
				if e := os.WriteFile(filepath.Join("/state/enospc-events", event.Name()), b, 0600); e != nil {
					t.Fatal(e)
				}
			}
		}
		t.Logf("real_errno=ENOSPC free_before_fill=%d leave=%d partial_peak_logical_bytes=%d active_unchanged=true", available, leave, r.State.PeakScratch)
	})
	t.Run("P04T023SignalAndSQLDeadline", func(t *testing.T) {
		for _, mode := range []string{"signal", "timeout"} {
			id := release()
			invoke(t, args(workspace, id, "heavy", "--steps", "2"), "")
			tx := lockTable()
			a := args(workspace, id, "heavy", "--timeout", "1500ms")
			cmd := exec.CommandContext(ctx, "/maps-jobs", a...)
			var out bytes.Buffer
			cmd.Stdout = &out
			cmd.Stderr = &out
			if e := cmd.Start(); e != nil {
				t.Fatal(e)
			}
			blocked(t, id, cmd)
			started := time.Now()
			if mode == "signal" {
				if e := cmd.Process.Signal(syscall.SIGTERM); e != nil {
					t.Fatal(e)
				}
			}
			e := cmd.Wait()
			wanted := "CANCELLED"
			if mode == "timeout" {
				wanted = "TIMEOUT"
			}
			r := decode(t, out.Bytes(), wanted, e)
			tx.Rollback(ctx)
			if r.State.Status != "cancelled" || (mode == "signal" && r.State.Reason != "CANCELLED") || (mode == "timeout" && r.State.Reason != "TIMEOUT") || time.Since(started) > 3*time.Second || count(id) != "0" {
				t.Fatalf("worker did not cancel safely %+v", r.State)
			}
			wait(t, func() bool {
				return scalar(`SELECT count(*)::text FROM pg_stat_activity WHERE application_name='maps-jobs' AND state<>'idle'`) == "0"
			})
			invoke(t, args(workspace, id, "heavy"), "")
			t.Logf("cancel_mode=%s elapsed_ms=%d no_orphan_sql=true", mode, time.Since(started).Milliseconds())
		}
	})
	t.Run("P04T023ParserDeadline", func(t *testing.T) {
		id := release()
		invoke(t, args(workspace, id, "heavy", "--steps", "1"), "")
		r := invoke(t, args(workspace, id, "heavy", "--parse-timeout", "10ms"), "PARSER_TIMEOUT")
		if r.State.Status != "failed" || r.State.Reason != "PARSER_TIMEOUT" || r.State.Checkpoint != "acquired" || count(id) != "0" {
			t.Fatal("parser exceeded deadline or staged")
		}
		parsing := false
		for _, s := range states(workspace, id) {
			parsing = parsing || s.Reason == "PARSING"
		}
		if !parsing || !strings.Contains(strings.Join(r.State.ParserStages, ","), "decoded") {
			t.Fatal("parser was never entered")
		}
		t.Logf("entered parser under deadline; stages=%v worker exited without SQL staging", r.State.ParserStages)
	})
	t.Run("P04T026OwnedCleanupAndSentinels", func(t *testing.T) {
		for _, name := range []string{"active-A", "prior-release", "original-upload", "unrelated"} {
			if e := os.WriteFile(filepath.Join("/state", name), []byte("preserve:"+name), 0400); e != nil {
				t.Fatal(e)
			}
		}
		id := release()
		invoke(t, args(workspace, id, "small", "--steps", "2"), "")
		p := filepath.Join(workspace, "candidates", id)
		_ = os.WriteFile(filepath.Join(p, "parsed.json"), []byte("bad"), 0600)
		invoke(t, args(workspace, id, "small"), "CHECKPOINT_CORRUPT")
		invoke(t, []string{"cleanup", "--workspace", workspace, "--owner", "foreign", "--release", id}, "OWNER_MISMATCH")
		_ = os.Symlink("/state/original-upload", filepath.Join(p, "unexpected"))
		invoke(t, []string{"cleanup", "--workspace", workspace, "--owner", "fixture", "--release", id}, "UNSAFE_WORKSPACE")
		_ = os.Remove(filepath.Join(p, "unexpected"))
		r := invoke(t, []string{"cleanup", "--workspace", workspace, "--owner", "fixture", "--release", id}, "")
		if r.State.Status != "cleaned" {
			t.Fatal("cleanup status")
		}
		if _, e := os.Stat(filepath.Join(p, "parsed.json")); !errors.Is(e, os.ErrNotExist) {
			t.Fatal("scratch not deleted")
		}
		if len(states(workspace, id)) < 4 {
			t.Fatal("history deleted")
		}
		for _, name := range []string{"active-A", "prior-release", "original-upload", "unrelated"} {
			b, e := os.ReadFile(filepath.Join("/state", name))
			if e != nil || string(b) != "preserve:"+name {
				t.Fatal("sentinel changed")
			}
		}
		invoke(t, args(workspace, id, "small"), "CANDIDATE_CLEANED")
		checkLive()
	})
	t.Run("WorkerAndRetryQuotas", func(t *testing.T) {
		r, _ := openWorkspace(workspace, "fixture")
		l1, e := lockFile(r, "slot-0.lock")
		if e != nil {
			t.Fatal(e)
		}
		l2, e := lockFile(r, "slot-1.lock")
		if e != nil {
			t.Fatal(e)
		}
		id := release()
		invoke(t, args(workspace, id, "small"), "WORKER_QUOTA")
		unlock(l1)
		unlock(l2)
		r.Close()
		id = release()
		for n := 0; n < MaxAttempts; n++ {
			r := invoke(t, args(workspace, id, "malformed"), "MALFORMED_JSON")
			if r.State.Attempts != n+1 || r.State.Status != "failed" {
				t.Fatal("retry count")
			}
		}
		invoke(t, args(workspace, id, "malformed"), "RETRY_QUOTA")
	})
	t.Run("RolesResourcesAndSourcePreservation", func(t *testing.T) {
		conn, e := pgx.Connect(ctx, workerDSN)
		if e != nil {
			t.Fatal(e)
		}
		defer conn.Close(ctx)
		for _, q := range []string{`DELETE FROM ingest.features`, `UPDATE spatial.engineering_fixtures SET revision=revision+1`, `CREATE TABLE ingest.forbidden(id int)`} {
			if _, e := conn.Exec(ctx, q); e == nil {
				t.Fatal("worker privilege exceeded")
			}
		}
		for _, n := range []string{"memory.peak", "memory.max", "pids.max", "cpu.max"} {
			b, e := os.ReadFile("/sys/fs/cgroup/" + n)
			if e != nil {
				t.Fatal(e)
			}
			t.Logf("worker_cgroup_%s=%s", strings.ReplaceAll(n, ".", "_"), strings.TrimSpace(string(b)))
		}
		for _, name := range []string{"small", "heavy", "malformed"} {
			b, _ := os.ReadFile("/fixtures/" + name + "-manifest.json")
			m, e := ingestion.LoadManifest(b)
			if e != nil {
				t.Fatal(e)
			}
			body, e := os.ReadFile(filepath.Join("/fixtures", m.OriginalURI))
			if e != nil || digest.Hex(body) != m.SHA256 {
				t.Fatal("source changed")
			}
			t.Logf("source=%s original_sha256=%s", name, m.SHA256)
		}
		checkLive()
	})
	if scalar(serving) != baseline {
		t.Fatal("serving data changed")
	}
}

type zeroReader struct{}

func (zeroReader) Read(b []byte) (int, error) { clear(b); return len(b), nil }

// Run only in an owned Linux child; the parent kills this actual worker after
// the selected checkpoint has been fsynced by the production runner.
func TestJobCheckpointCrashHelper(t *testing.T) {
	id, checkpoint := os.Getenv("MAPS_JOB_CRASH_RELEASE"), os.Getenv("MAPS_JOB_CRASH_CHECKPOINT")
	if id == "" || os.Getenv("MAPS_INGEST_FIXTURE") != "owned-disposable" {
		t.Skip("owned checkpoint child only")
	}
	raw, err := os.ReadFile("/secrets/ingest_dsn")
	if err != nil {
		t.Fatal(err)
	}
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	_, err = run(ctx, Config{Workspace: "/state/jobs", Owner: "fixture", Release: id, SourceRoot: "/fixtures", Manifest: "small-manifest.json", Format: "geojson", Compression: "none", Connect: func(c context.Context) (*pgx.Conn, error) { return pgx.Connect(c, strings.TrimSpace(string(raw))) }}, func(name string) {
		if name == checkpoint {
			if e := os.WriteFile("/state/checkpoint-"+id+".ready", []byte(name), 0600); e != nil {
				t.Fatal(e)
			}
			<-ctx.Done()
		}
	})
	if err != nil {
		t.Fatal("checkpoint child ended without parent kill", err)
	}
}
