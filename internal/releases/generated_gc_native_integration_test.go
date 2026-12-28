//go:build integration

package releases

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"log/slog"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
)

func generatedGCFixture(t *testing.T, ctx context.Context, admin *pgx.Conn, s Store, current func() Snapshot, counts func() string) {
	t.Helper()
	// The read-only native container exposes only its owned proof mount.
	t.Setenv("TMPDIR", "/proof")
	before, beforeCounts := current(), counts()
	operatorPool, e := pgxpool.New(ctx, dsn(t, "operator"))
	if e != nil {
		t.Fatal(e)
	}
	defer operatorPool.Close()
	collector := Store{DB: operatorPool, Engineering: true}
	var registered []byte
	if e := admin.QueryRow(ctx, `SELECT payload FROM platform.release_artifacts ORDER BY sha256 LIMIT 1`).Scan(&registered); e != nil {
		t.Fatal(e)
	}
	cutoff := time.Now().UTC().Add(-time.Hour).Truncate(time.Microsecond)
	old := cutoff.Add(-time.Second)
	rootPath := t.TempDir()
	root, e := os.OpenRoot(rootPath)
	if e != nil {
		t.Fatal(e)
	}
	defer root.Close()
	write := func(raw []byte, when time.Time) string {
		t.Helper()
		h := digest.Hex(raw)
		if e := os.WriteFile(filepath.Join(rootPath, h+".blob"), raw, 0600); e != nil {
			t.Fatal(e)
		}
		if e := os.Chtimes(filepath.Join(rootPath, h+".blob"), when, when); e != nil {
			t.Fatal(e)
		}
		return h
	}
	protected := write(registered, old)
	orphan := write([]byte("explicitly disposable generated payload"), old)
	boundary := write([]byte("retain exact cutoff"), cutoff)
	recent := write([]byte("retain newer than cutoff"), cutoff.Add(time.Second))
	boundaryInfo, e := root.Stat(boundary + ".blob")
	if e != nil {
		t.Fatal(e)
	}
	t.Logf("frozen filesystem cutoff: requested=%s observed=%s", cutoff.Format(time.RFC3339Nano), boundaryInfo.ModTime().UTC().Format(time.RFC3339Nano))
	// Freeze the exact observed filesystem timestamp, without assuming the
	// host-mounted filesystem preserves an authored microsecond verbatim.
	cutoff = boundaryInfo.ModTime()
	policy := GCPolicy{Before: cutoff, MaxBytes: 1024, DryRun: true}
	var sink bytes.Buffer
	logger := slog.New(slog.NewJSONHandler(&sink, nil))
	if _, e = collector.CollectGenerated(ctx, root, policy, logger); !errors.Is(e, ErrInput) {
		t.Fatal("unmarked cache accepted", e)
	}
	if e = os.WriteFile(filepath.Join(rootPath, ".maps-generated-payloads"), []byte(GeneratedCacheMarker), 0600); e != nil {
		t.Fatal(e)
	}
	if r, err := s.CollectGenerated(ctx, root, policy, logger); !errors.Is(err, access.ErrUnavailable) || len(r.Deleted) != 0 {
		t.Fatal("domain service gained operator GC privileges", r, err)
	}
	production := Store{DB: s.DB}
	if _, e = production.CollectGenerated(ctx, root, policy, logger); !errors.Is(e, ErrInput) {
		t.Fatal("production collection enabled", e)
	}
	bad := policy
	bad.Before = time.Now().UTC().Add(time.Hour)
	if _, e = collector.CollectGenerated(ctx, root, bad, logger); !errors.Is(e, ErrInput) {
		t.Fatal("future cutoff accepted", e)
	}
	bad = policy
	bad.MaxBytes = 1
	if r, err := collector.CollectGenerated(ctx, root, bad, logger); !errors.Is(err, ErrQuota) || len(r.Deleted) != 0 {
		t.Fatal("byte budget caused file effects", r, err)
	}
	// A writer's registry lock must fence file effects, including cancellation.
	writer, e := admin.Begin(ctx)
	if e != nil {
		t.Fatal(e)
	}
	if _, e = writer.Exec(ctx, `LOCK TABLE platform.release_artifacts IN ROW EXCLUSIVE MODE`); e != nil {
		writer.Rollback(ctx)
		t.Fatal(e)
	}
	short, cancel := context.WithTimeout(ctx, 100*time.Millisecond)
	r, blockedErr := collector.CollectGenerated(short, root, policy, logger)
	cancel()
	writer.Rollback(ctx)
	if !errors.Is(blockedErr, access.ErrUnavailable) || len(r.Deleted) != 0 {
		t.Fatal("registry writer did not fence collection", r, blockedErr)
	}
	dry, e := collector.CollectGenerated(ctx, root, policy, logger)
	if e != nil || !reflect.DeepEqual(dry.Eligible, []string{orphan}) || len(dry.Deleted) != 0 || len(dry.Retained) != 3 {
		t.Fatal("dry-run reference or cutoff accounting", dry, e)
	}
	for _, h := range []string{protected, orphan, boundary, recent} {
		if _, e = root.Stat(h + ".blob"); e != nil {
			t.Fatal("dry-run removed file", e)
		}
	}
	// Preflight must reject a mismatched hash and an unexpected symlink before
	// touching any eligible payload, regardless of directory iteration order.
	corrupt := strings.Repeat("0", 64) + ".blob"
	if e = os.WriteFile(filepath.Join(rootPath, corrupt), []byte("wrong hash"), 0600); e != nil {
		t.Fatal(e)
	}
	policy.DryRun = false
	if r, err := collector.CollectGenerated(ctx, root, policy, logger); !errors.Is(err, ErrCompatibility) || len(r.Deleted) != 0 {
		t.Fatal("corrupt cache caused effects", r, err)
	}
	os.Remove(filepath.Join(rootPath, corrupt))
	link := strings.Repeat("1", 64) + ".blob"
	if e = os.Symlink(filepath.Join(rootPath, orphan+".blob"), filepath.Join(rootPath, link)); e != nil {
		t.Fatal(e)
	}
	if r, err := collector.CollectGenerated(ctx, root, policy, logger); !errors.Is(err, ErrInput) || len(r.Deleted) != 0 {
		t.Fatal("symlink cache caused effects", r, err)
	}
	os.Remove(filepath.Join(rootPath, link))
	actual, e := collector.CollectGenerated(ctx, root, policy, logger)
	if e != nil || !reflect.DeepEqual(actual.Deleted, []string{orphan}) || actual.Bytes != int64(len("explicitly disposable generated payload")) {
		t.Fatal("actual orphan collection", actual, e)
	}
	if _, e = root.Stat(orphan + ".blob"); !os.IsNotExist(e) {
		t.Fatal("orphan remains", e)
	}
	for _, h := range []string{protected, boundary, recent} {
		if _, e = root.Stat(h + ".blob"); e != nil {
			t.Fatal("protected payload removed", e)
		}
	}
	if !reflect.DeepEqual(current(), before) || counts() != beforeCounts {
		t.Fatal("GC changed publication, receipts, outbox or user records")
	}
	for _, line := range strings.Split(strings.TrimSpace(sink.String()), "\n") {
		var event map[string]any
		if json.Unmarshal([]byte(line), &event) != nil || event["operation"] != "release_generated_gc" || event["stage"] == nil || event["run_id"] == "" || event["duration_seconds"] == nil || event["error_kind"] == nil || len(event) != 9 {
			t.Fatal("missing safe actionable diagnostic", line)
		}
		if strings.Contains(line, rootPath) || strings.Contains(line, orphan) || strings.Contains(line, string(registered)) {
			t.Fatal("payload or path in ordinary diagnostics")
		}
	}
	proof, _ := json.Marshal(map[string]any{"dry_run": dry, "actual": actual, "unchanged_active_sha256": before.SHA256, "scope": "Marked generated payload cache only; all registered artifacts retained conservatively. Native bundles/deployed policy/full P13-T026 remain open."})
	if e = os.WriteFile("/proof/generated-gc.json", proof, 0600); e != nil {
		t.Fatal(e)
	}
}
