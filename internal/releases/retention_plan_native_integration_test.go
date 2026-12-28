//go:build integration

package releases

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"os"
	osexec "os/exec"
	"path/filepath"
	"reflect"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
)

func retentionInventoryFixture(t *testing.T, ctx context.Context, admin *pgx.Conn, s Store, a, p principal, next func() string, current func() Snapshot, counts func() string) {
	t.Helper()
	original := current()
	rules := RetentionRules{24 * time.Hour, 1}
	exec := func(query string, args ...any) {
		t.Helper()
		if _, e := admin.Exec(ctx, query, args...); e != nil {
			t.Fatal(e)
		}
	}
	create := func(name string, publish bool) Receipt {
		t.Helper()
		m := *original.Manifest
		m.Name = name
		r, e := s.Prepare(ctx, a, next(), m)
		if e != nil {
			t.Fatal(e)
		}
		r, e = s.Review(ctx, p, next(), r.SHA256, r.CandidateRevision, true, digest.Hex([]byte("review complete retention fixture")))
		if e != nil {
			t.Fatal(e)
		}
		if publish {
			r, e = s.Switch(ctx, p, next(), r.SHA256, current().Revision, false)
			if e != nil {
				t.Fatal(e)
			}
		}
		return r
	}
	oldest := create("retention-oldest", true)
	previous := create("retention-previous", true)
	active := create("retention-active", true)
	candidate := create("retention-unpublished", false)
	inspect := func() RetentionInventory {
		t.Helper()
		var out RetentionInventory
		if e := s.InspectRetention(ctx, rules, func(_ context.Context, x RetentionInventory) error { out = x; return nil }); e != nil {
			t.Fatal(e)
		}
		return out
	}
	before := counts()
	initial := inspect()
	if initial.Active != active.SHA256 || len(initial.OutsideRollbackPolicy) != 0 {
		t.Fatal("recent rollback inventory", initial)
	}
	// Age only the owned fixture journal, preserving monotonic order and exact
	// original values for restoration. Policy uses database time, never file mtime.
	type clock struct {
		id string
		at time.Time
	}
	clocks := []clock{}
	rows, e := admin.Query(ctx, `SELECT id,recorded_at FROM platform.release_events WHERE operation IN ('publish','revert')`)
	if e != nil {
		t.Fatal(e)
	}
	for rows.Next() {
		var c clock
		if e = rows.Scan(&c.id, &c.at); e != nil {
			t.Fatal(e)
		}
		clocks = append(clocks, c)
	}
	rows.Close()
	restore := func() {
		for _, c := range clocks {
			_, _ = admin.Exec(context.Background(), `UPDATE platform.release_events SET recorded_at=$2 WHERE id=$1`, c.id, c.at)
		}
	}
	defer restore()
	exec(`UPDATE platform.release_events SET recorded_at=clock_timestamp()-interval '3 days'+((convert_from(receipt,'UTF8')::jsonb->>'active_revision')::bigint)*interval '1 second' WHERE operation IN ('publish','revert')`)
	aged := inspect()
	reason := func(out RetentionInventory, hash, want string) bool {
		for _, p := range out.Protected {
			if p.SHA256 == hash {
				for _, r := range p.Reasons {
					if r == want {
						return true
					}
				}
			}
		}
		return false
	}
	if !reason(aged, active.SHA256, "active") || !reason(aged, previous.SHA256, "minimum_previous") || !reason(aged, candidate.SHA256, "unpublished_candidate") {
		t.Fatal("active/prior/candidate protection", aged)
	}
	outside := false
	for _, hash := range aged.OutsideRollbackPolicy {
		if hash == oldest.SHA256 {
			outside = true
		}
	}
	if !outside {
		t.Fatal("expired oldest remained in rollback policy")
	}
	// Invoke the actual operator command against the same frozen fixture state.
	// Its output is protected evidence; ordinary error logs remain finite fields.
	policyBytes, e := os.ReadFile("/retention-policy.json")
	if e != nil {
		t.Fatal(e)
	}
	policySHA := digest.Hex(policyBytes)
	cliArgs := []string{"--dsn-file", "/secrets/spatial_dsn", "--local-insecure", "--synthetic", "--retention-policy", "/retention-policy.json", "--policy-sha256", policySHA, "retention"}
	invoke := func(args []string) ([]byte, []byte, error) {
		command := osexec.CommandContext(ctx, "/maps-db", args...)
		var stderr bytes.Buffer
		command.Stderr = &stderr
		out, e := command.Output()
		return out, stderr.Bytes(), e
	}
	cliOut, cliErr, e := invoke(cliArgs)
	var cli struct {
		Status       string             `json:"status"`
		PolicySHA256 string             `json:"policy_sha256"`
		Inventory    RetentionInventory `json:"inventory"`
	}
	if e != nil || len(cliErr) != 0 || json.Unmarshal(cliOut, &cli) != nil || cli.Status != "inspected" || cli.PolicySHA256 != policySHA || cli.Inventory.Active != aged.Active || cli.Inventory.ActiveRevision != aged.ActiveRevision || !reflect.DeepEqual(cli.Inventory.Protected, aged.Protected) || !reflect.DeepEqual(cli.Inventory.OutsideRollbackPolicy, aged.OutsideRollbackPolicy) || !reflect.DeepEqual(cli.Inventory.Components, aged.Components) {
		t.Fatal("operator read-only inventory differs from native reference oracle", e)
	}
	if e = os.WriteFile("/proof/retention-cli.json", cliOut, 0600); e != nil {
		t.Fatal(e)
	}
	// The optional physical inventory uses the same live publication callback and
	// actual operator executable. These are authored structural files, not a
	// native graph compatibility or serving proof.
	t.Setenv("TMPDIR", "/proof")
	nativeDir := t.TempDir()
	nativeRoot := filepath.Join(nativeDir, "shared")
	if e = os.Mkdir(nativeRoot, 0700); e != nil {
		t.Fatal(e)
	}
	files := map[string]string{"graph.gph": "authored graph bytes", "tiles.mbtiles": "authored archive bytes", "style.json": "authored style bytes", "search.dump": "authored search bytes", "corpus.json": "authored corpus bytes"}
	var expectedBytes int64
	for name, raw := range files {
		if e = os.WriteFile(filepath.Join(nativeRoot, name), []byte(raw), 0600); e != nil {
			t.Fatal(e)
		}
		expectedBytes += int64(len(raw))
	}
	configuration := map[string]any{"version": 1, "mode": "engineering", "listen": "127.0.0.1:8780", "public_url": "https://maps.example/", "web_directory": nativeRoot, "database_file": "/secrets/spatial_dsn", "cursor_key_file": "/secrets/private-cursor-key", "descriptors_directory": nativeRoot, "graph_directory": nativeRoot, "graph_engine_url": "http://graph:8002", "profile_corpus_file": filepath.Join(nativeRoot, "corpus.json"), "coverage_release": "owned-coverage", "postal_release": "owned-postal", "map_directory": nativeRoot, "assets_directory": nativeRoot, "martin_url": "http://martin:3000", "search_directory": nativeRoot, "discovery_release": "owned-discovery"}
	previousConfig := map[string]any{}
	for key, value := range configuration {
		previousConfig[key] = value
	}
	configuration["retained"] = map[string]any{oldest.SHA256: previousConfig}
	configRaw, _ := json.Marshal(configuration)
	configFile := filepath.Join(nativeDir, "config.json")
	if e = os.WriteFile(configFile, configRaw, 0600); e != nil {
		t.Fatal(e)
	}
	savedReferencesFixture(t, ctx, admin, s, rules)
	nativeArgs := append(append([]string{}, cliArgs[:len(cliArgs)-1]...), "--native-config", configFile, "--native-config-sha256", digest.Hex(configRaw), "--storage-reserve-bytes", "1048576", "retention")
	deniedNativeOut, _, deniedNativeErr := invoke(nativeArgs)
	if deniedNativeErr == nil || !bytes.Contains(deniedNativeOut, []byte("RETENTION_INSPECTION_REFUSED")) {
		t.Fatal("domain CLI gained native private-reference inventory")
	}
	nativeArgs[1] = "/secrets/operator_dsn"
	nativeOut, nativeErr, e := invoke(nativeArgs)
	var physical struct {
		NativeConfigSHA256 string `json:"native_config_sha256"`
		NativeFiles        struct {
			Files []struct {
				Path       string `json:"path"`
				SHA256     string `json:"sha256"`
				Bytes      int64  `json:"bytes"`
				References []struct {
					Bundle string `json:"bundle"`
					Role   string `json:"role"`
				} `json:"references"`
			} `json:"files"`
			Bytes              int64 `json:"bytes"`
			DeletionAuthorized bool  `json:"deletion_authorized"`
			Storage            []struct {
				Available uint64 `json:"available_bytes"`
				Reserve   uint64 `json:"required_reserve_bytes"`
				Satisfied bool   `json:"reserve_satisfied"`
			} `json:"storage"`
		} `json:"native_files"`
	}
	if e != nil || len(nativeErr) != 0 || json.Unmarshal(nativeOut, &physical) != nil || physical.NativeConfigSHA256 != digest.Hex(configRaw) || len(physical.NativeFiles.Files) != 5 || physical.NativeFiles.Bytes != expectedBytes || physical.NativeFiles.DeletionAuthorized || len(physical.NativeFiles.Storage) != 1 || !physical.NativeFiles.Storage[0].Satisfied || physical.NativeFiles.Storage[0].Reserve != 1<<20 {
		t.Fatal("operator native file inventory", e, string(nativeErr))
	}
	for _, file := range physical.NativeFiles.Files {
		raw, ok := files[filepath.Base(file.Path)]
		expectedReferences := 12
		if filepath.Base(file.Path) == "corpus.json" {
			expectedReferences = 14
		}
		if !ok || file.Path != filepath.Join(nativeRoot, filepath.Base(file.Path)) || file.SHA256 != digest.Hex([]byte(raw)) || file.Bytes != int64(len(raw)) || len(file.References) != expectedReferences {
			t.Fatal("independent native file/reference oracle", file)
		}
	}
	if e = os.WriteFile("/proof/retention-native-files.json", nativeOut, 0600); e != nil {
		t.Fatal(e)
	}
	for _, flag := range []string{"--native-config-sha256", "--storage-reserve-bytes"} {
		args := append([]string{}, nativeArgs...)
		for i := range args {
			if args[i] == flag {
				if flag == "--native-config-sha256" {
					args[i+1] = digest.Hex([]byte("wrong config"))
				} else {
					args[i+1] = "4611686018427387904"
				}
				break
			}
		}
		refused, diagnostic, err := invoke(args)
		if err == nil || !bytes.Contains(refused, []byte("RETENTION_INSPECTION_REFUSED")) || bytes.Contains(diagnostic, []byte(nativeDir)) || bytes.Contains(diagnostic, []byte("authored graph")) {
			t.Fatal("native input/capacity refusal", flag, err)
		}
		if flag == "--storage-reserve-bytes" && !bytes.Contains(diagnostic, []byte(`"error_kind":"capacity_gate"`)) {
			t.Fatal("missing measured capacity classification")
		}
	}
	for name, raw := range files {
		current, e := os.ReadFile(filepath.Join(nativeRoot, name))
		if e != nil || string(current) != raw {
			t.Fatal("read-only inventory changed file", name, e)
		}
	}
	if counts() != before {
		t.Fatal("native file inventory changed persisted rows")
	}
	for _, invalid := range []string{"policy_hash", "missing_acknowledgement"} {
		args := append([]string{}, cliArgs...)
		if invalid == "policy_hash" {
			args[len(args)-2] = digest.Hex([]byte("wrong policy"))
		} else {
			args = append(args[:3], args[4:]...)
		}
		out, logs, err := invoke(args)
		if err == nil || string(out) != "{\"status\":\"rejected\",\"code\":\"RETENTION_INSPECTION_REFUSED\"}\n" {
			t.Fatal("operator policy/acknowledgement refusal", invalid)
		}
		var log map[string]any
		if json.Unmarshal(logs, &log) != nil || log["operation"] != "release_retention_inspection" || log["stage"] != "policy" || log["error_kind"] != "inspection_refused" || len(log["run_id"].(string)) != 32 || log["duration_seconds"] == nil {
			t.Fatal("operator safe correlation diagnostics")
		}
		if counts() != before {
			t.Fatal("operator inventory/refusal changed persisted state")
		}
	}

	var expectedComponents int
	if e = admin.QueryRow(ctx, `SELECT count(DISTINCT component.value->>'sha256') FROM platform.release_sets r CROSS JOIN LATERAL jsonb_each(convert_from(r.document,'UTF8')::jsonb->'components') component`).Scan(&expectedComponents); e != nil {
		t.Fatal(e)
	}
	if remaining, e := s.Retention(ctx, oldest.SHA256, 24*time.Hour); e != nil || remaining != 0 {
		t.Fatal("aged old-session eligibility", remaining, e)
	}
	if remaining, e := s.Retention(ctx, previous.SHA256, 24*time.Hour); e != nil || remaining != 0 {
		t.Fatal("rollback minimum must not renew an old session", remaining, e)
	}
	if remaining, e := s.Retention(ctx, active.SHA256, 24*time.Hour); e != nil || remaining != 24*time.Hour {
		t.Fatal("active session eligibility", remaining, e)
	}
	closed := false
	if e := s.WhileRetirable(ctx, active.SHA256, 24*time.Hour, func() error { closed = true; return nil }); !errors.Is(e, ErrGate) || closed {
		t.Fatal("active retire guard", e)
	}
	if e := s.WhileRetirable(ctx, oldest.SHA256, 24*time.Hour, func() error { closed = true; return nil }); e != nil || !closed {
		t.Fatal("expired callback guard", e)
	}
	retirementGuardFixture(t, ctx, admin, s, p, next, oldest, active)
	if len(aged.Components) != expectedComponents {
		t.Fatal("complete component reference families", len(aged.Components), expectedComponents)
	}
	shared := map[string]bool{}
	for _, ref := range original.Manifest.Components {
		shared[ref.SHA256] = false
	}
	for _, c := range aged.Components {
		if _, ok := shared[c.DescriptorSHA256]; !ok {
			continue
		}
		if shared[c.DescriptorSHA256] {
			t.Fatal("duplicate shared component")
		}
		shared[c.DescriptorSHA256] = true
		if len(c.AllSets) < 5 || len(c.ProtectedSets) < 3 || !hashPattern.MatchString(c.PayloadSHA256) {
			t.Fatal("incomplete shared references", c)
		}
		for _, hash := range []string{oldest.SHA256, previous.SHA256, active.SHA256, candidate.SHA256} {
			found := false
			for _, actual := range c.AllSets {
				if hash == actual {
					found = true
				}
			}
			if !found {
				t.Fatal("shared set omitted", hash)
			}
		}
	}
	for hash, found := range shared {
		if !found {
			t.Fatal("shared descriptor omitted", hash)
		}
	}

	if counts() != before {
		t.Fatal("inventory mutated registry/audit/outbox")
	}
	// A current generation that differs from the published one is conservative.
	exec(`UPDATE platform.release_sets SET revision=revision+1 WHERE sha256=$1`, oldest.SHA256)
	if !reason(inspect(), oldest.SHA256, "review_generation_changed") {
		t.Fatal("readmitted generation lost")
	}
	exec(`UPDATE platform.release_sets SET revision=revision-1 WHERE sha256=$1`, oldest.SHA256)
	// Actual corruption must fail before invoking the host callback.
	var raw []byte
	if e = admin.QueryRow(ctx, `SELECT receipt FROM platform.release_events WHERE id=$1`, active.EventID).Scan(&raw); e != nil {
		t.Fatal(e)
	}
	exec(`UPDATE platform.release_events SET receipt=convert_to('{}','UTF8') WHERE id=$1`, active.EventID)
	called := false
	err := s.InspectRetention(ctx, rules, func(context.Context, RetentionInventory) error { called = true; return nil })
	exec(`UPDATE platform.release_events SET receipt=$2 WHERE id=$1`, active.EventID, raw)
	if _, e := s.Retention(ctx, active.SHA256, 24*time.Hour); e != nil {
		t.Fatal("restored journal session parser", e)
	}
	if err == nil || called {
		t.Fatal("corrupt journal reached callback")
	}
	stopped, cancel := context.WithCancel(ctx)
	cancel()
	if e = s.InspectRetention(stopped, rules, func(context.Context, RetentionInventory) error { t.Fatal("cancelled callback"); return nil }); e == nil {
		t.Fatal("cancelled inventory")
	}
	if e = (Store{DB: s.DB}).InspectRetention(ctx, rules, func(context.Context, RetentionInventory) error { return nil }); !errors.Is(e, ErrInput) {
		t.Fatal("production inventory enabled", e)
	}
	// Keep the publication fence through the actual host inventory callback.
	entered, release, done := make(chan struct{}), make(chan struct{}), make(chan error, 1)
	go func() {
		done <- s.InspectRetention(ctx, rules, func(context.Context, RetentionInventory) error { close(entered); <-release; return nil })
	}()
	<-entered
	short, cancel := context.WithTimeout(ctx, 120*time.Millisecond)
	_, blocked := s.Switch(short, p, next(), original.SHA256, active.ActiveRevision, true)
	cancel()
	close(release)
	if e = <-done; e != nil {
		t.Fatal(e)
	}
	if !errors.Is(blocked, access.ErrUnavailable) || current().SHA256 != active.SHA256 {
		t.Fatal("publisher raced inventory callback", blocked)
	}
	restore()
	if remaining, e := s.Retention(ctx, oldest.SHA256, 24*time.Hour); e != nil || remaining <= 0 || remaining > 24*time.Hour {
		t.Fatal("restored durable expiry", remaining, e)
	}
	after := inspect()
	if !reason(after, oldest.SHA256, "rollback_window") {
		t.Fatal("restored journal window", after)
	}
	evidence, _ := json.MarshalIndent(map[string]any{"policy": map[string]any{"rollback_seconds": 86400, "minimum_previous": 1}, "recent": initial, "aged": aged, "after_restore": after, "read_only_counts_unchanged": counts() == before, "publisher_fence_refused": blocked != nil}, "", "  ")
	if e = os.WriteFile("/proof/retention-inventory.json", evidence, 0600); e != nil {
		t.Fatal(e)
	}
	if _, e = s.Switch(ctx, p, next(), original.SHA256, current().Revision, true); e != nil {
		t.Fatal("restore original publication", e)
	}
	if _, e = s.Retention(ctx, original.SHA256, 24*time.Hour); e != nil {
		t.Fatal("shared session parser regression", e)
	}
	if !reflect.DeepEqual(current().Manifest.Components, original.Manifest.Components) {
		t.Fatal("reference inventory changed original components")
	}
}
