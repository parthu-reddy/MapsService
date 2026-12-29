package releases

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"log/slog"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"mapsservice.local/maps/internal/nativelease"
	"mapsservice.local/maps/internal/platform/digest"
)

var collectNow = time.Date(2026, 12, 29, 12, 0, 0, 0, time.UTC)

// registry answers the statements of the collectors from memory and remembers what they did.
type registry struct {
	pgx.Tx
	active     string
	sets       [][]any // sha256, document, revision, state, retired
	events     [][]any // release, receipt, time
	artifacts  [][]any // sha256, document, payload
	bindings   map[string][2]string
	retired    [][]any
	references [][]any
	forbidden  bool
	failAt     int // the statement that fails, counted from 1
	calls      []string
	committed  bool
}

func (r *registry) Begin(context.Context) (pgx.Tx, error) { return r, r.step("begin") }
func (r *registry) Rollback(context.Context) error        { return nil }
func (r *registry) Commit(context.Context) error {
	err := r.step("commit")
	r.committed = err == nil
	return err
}
func (r *registry) step(call string) error {
	r.calls = append(r.calls, call)
	if len(r.calls) == r.failAt {
		return errors.New("lost")
	}
	return nil
}
func (r *registry) Exec(_ context.Context, sql string, args ...any) (pgconn.CommandTag, error) {
	call := strings.Fields(sql)[0]
	if call == "INSERT" {
		call += " " + args[0].(string)[:4]
	}
	return pgconn.CommandTag{}, r.step(call)
}
func (r *registry) QueryRow(_ context.Context, sql string, _ ...any) pgx.Row {
	row := []any{collectNow}
	switch {
	case strings.Contains(sql, "has_table_privilege"):
		row = []any{!r.forbidden}
	case strings.Contains(sql, "release_sha256,revision FROM platform.release_active"):
		row = []any{&r.active, int64(4)}
	case strings.Contains(sql, "release_active"):
		row = []any{int64(4)}
	}
	return &memoryRows{rows: [][]any{row}, next: 1, err: r.step("row")}
}
func (r *registry) Query(_ context.Context, sql string, args ...any) (pgx.Rows, error) {
	var rows [][]any
	switch {
	case strings.Contains(sql, "release_events"):
		rows = r.events
	case strings.Contains(sql, "JOIN platform.release_artifacts"):
		for _, id := range slices.Sorted(slices.Values(args[0].([]string))) {
			if b, ok := r.bindings[id]; ok {
				rows = append(rows, []any{id, []byte(b[0]), []byte(b[1])})
			}
		}
	case strings.Contains(sql, "release_artifacts"):
		rows = r.artifacts
	case strings.Contains(sql, "FROM platform.release_native_retirements WHERE"):
		rows = r.retired
	case strings.Contains(sql, "platform.release_sets"):
		rows = r.sets
	default:
		rows = r.references
	}
	return &memoryRows{rows: rows}, r.step("query")
}

type memoryRows struct {
	pgx.Rows
	rows [][]any
	next int
	err  error
}

func (m *memoryRows) Next() bool { m.next++; return m.next <= len(m.rows) }
func (m *memoryRows) Close()     {}
func (m *memoryRows) Err() error { return m.err }
func (m *memoryRows) Scan(targets ...any) error {
	if m.err != nil {
		return m.err
	}
	for i, value := range m.rows[m.next-1] {
		switch t := targets[i].(type) {
		case *string:
			*t = value.(string)
		case **string:
			*t = value.(*string)
		case *[]byte:
			*t = value.([]byte)
		case *int64:
			*t = value.(int64)
		case *bool:
			*t = value.(bool)
		case *time.Time:
			*t = value.(time.Time)
		default:
			return fmt.Errorf("no such column type %T", t)
		}
	}
	return nil
}

func identity(letter string) string { return "sha256:" + strings.Repeat(letter, 64) }

// threeReleases is a registry with an active set, the one before it, and one from three hours earlier.
func threeReleases() (r *registry, active, previous, old string) {
	r = &registry{bindings: map[string][2]string{}}
	ids := []string{}
	for i, name := range []string{"old", "previous", "active"} {
		m, artifacts, _ := fixture(name, 86400)
		raw, _ := json.Marshal(m)
		id := digest.Hex(raw)
		ids = append(ids, id)
		r.sets = append(r.sets, []any{id, raw, int64(1), "admitted", false})
		for _, a := range artifacts {
			doc, _ := json.Marshal(a)
			r.artifacts = append(r.artifacts, []any{digest.Hex(doc), doc, a.PayloadSHA256})
		}
		receipt, _ := json.Marshal(Receipt{EventID: strings.Repeat(fmt.Sprint(i), 64), SHA256: id, CandidateRevision: 1, ActiveRevision: int64(i + 2)})
		r.events = append(r.events, []any{id, receipt, collectNow.Add(time.Duration(i-3) * time.Hour)})
		letter := fmt.Sprint(i + 1)
		body := fmt.Sprintf(`{"graph_release":%q,"profile_release":%q}`, identity(letter), identity("a"))
		r.bindings[id] = [2]string{body, body}
	}
	slices.SortFunc(r.artifacts, func(a, b []any) int { return strings.Compare(a[0].(string), b[0].(string)) })
	r.active = ids[2]
	return r, ids[2], ids[1], ids[0]
}

// nativeCache is a marked cache with one graph file of the old set and one file that no graph explains.
type nativeCache struct {
	dir    string
	owned  NativeOwnership
	policy NativeGCPolicy
	leases *nativelease.Store
}

func newNativeCache(t *testing.T, old string) *nativeCache {
	t.Helper()
	base := t.TempDir()
	base, err := filepath.EvalSymlinks(base)
	if err != nil {
		t.Fatal(err)
	}
	n := &nativeCache{dir: filepath.Join(base, "cache")}
	leases := filepath.Join(base, "leases")
	for _, dir := range []string{leases, filepath.Join(n.dir, "g1", "tiles")} {
		if err := os.MkdirAll(dir, 0700); err != nil {
			t.Fatal(err)
		}
	}
	n.owned = NativeOwnership{Version: 1, Directory: n.dir, LeaseDirectory: leases, GraphDirectories: map[string]string{old: "g1"}, RuntimeFiles: []string{},
		Bindings: []NativeBinding{{old, identity("1"), identity("a")}}}
	for name, body := range map[string]string{"g1/manifest.json": "one", "g1/tiles/a.gph": "tile", "notes.txt": "kept"} {
		if err := os.WriteFile(filepath.Join(n.dir, name), []byte(body), 0600); err != nil {
			t.Fatal(err)
		}
		n.owned.Files = append(n.owned.Files, NativeOwnedFile{Name: name, SHA256: digest.Hex([]byte(body)), Bytes: int64(len(body)), Sets: []string{old}})
	}
	slices.SortFunc(n.owned.Files, func(a, b NativeOwnedFile) int { return strings.Compare(a.Name, b.Name) })
	if err := os.WriteFile(filepath.Join(n.dir, NativeCacheMarkerName), []byte(NativeCacheMarker), 0600); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(leases, nativelease.MarkerName), []byte(nativelease.Marker), 0600); err != nil {
		t.Fatal(err)
	}
	if n.leases, err = nativelease.Open(leases); err != nil {
		t.Fatal(err)
	}
	document := []byte(`{"schema_version":1,"policy_id":"synthetic","authority":"test","selected_at_utc":"2026-10-30T00:00:00Z","rollback_retention_seconds":60,"minimum_previous_release_sets":1,"active_and_in_use_always_protected":true,"source_uploads_evidence_and_user_records_preserved":true,"production_deletion_authorized":false,"scope":"test"}`)
	_, rules, err := DecodeRetentionPolicy(document)
	if err != nil {
		t.Fatal(err)
	}
	n.policy = NativeGCPolicy{Document: document, Rules: rules, SHA256: digest.Hex(document),
		Capacity: NativeCapacity{MeasuredAt: collectNow, HostAvailableBytes: 1 << 40, ContainerAvailableBytes: 1 << 20, ReserveBytes: 1 << 20}}
	return n
}

// pin binds the policy to the ownership document as it now is.
func (n *nativeCache) pin() []byte {
	raw, _ := json.Marshal(n.owned)
	n.policy.OwnershipSHA256 = digest.Hex(raw)
	return raw
}

// retire is what an interrupted run leaves: the reservation has committed, the files are still there.
func (n *nativeCache) retire(r *registry, id string) {
	n.pin()
	b := n.owned.Bindings[0]
	r.retired = [][]any{{id, b.GraphRelease, b.ProfileRelease, n.policy.OwnershipSHA256, n.policy.SHA256}}
	r.sets[0][4] = true
}

// collected runs one collection and gives all that the operator can see of it.
func collected(run func(*slog.Logger) (any, error)) string {
	var log bytes.Buffer
	result, err := run(slog.New(slog.NewJSONHandler(&log, nil)))
	raw, _ := json.Marshal(result)
	line := fmt.Sprintf("%s %v", raw, err)
	var entry map[string]any
	if json.Unmarshal(log.Bytes(), &entry) == nil {
		line += fmt.Sprintf(" %v/%v/%v %v", entry["msg"], entry["stage"], entry["error_kind"], entry["deleted_files"])
	}
	return line
}

func (n *nativeCache) collect(r *registry) string {
	raw := n.pin()
	return collected(func(log *slog.Logger) (any, error) {
		return Store{DB: r, Engineering: true}.CollectNative(context.Background(), raw, n.policy, n.leases, log)
	})
}

func TestNativeCollectionFinishesARetirementAndKeepsTheRest(t *testing.T) {
	r, _, _, old := threeReleases()
	n := newNativeCache(t, old)
	n.retire(r, old)
	n.policy.DryRun = true
	if got := n.collect(r); !strings.Contains(got, `"eligible":["g1/manifest.json","g1/tiles/a.gph"],"deleted":[]`) || !strings.HasSuffix(got, "<nil>") {
		t.Fatal(got)
	}
	n.policy.DryRun = false
	if got := n.collect(r); !strings.Contains(got, `"retained":["notes.txt"]`) || !strings.Contains(got, `"deleted":["g1/manifest.json","g1/tiles/a.gph"],"previously_collected":[],"retired_sets":["`+old) || !strings.Contains(got, `"deleted_bytes":7,`) || !r.committed {
		t.Fatal(got)
	}
	// A second run finds the files gone behind their durable fence.
	if got := n.collect(r); !strings.Contains(got, `"previously_collected":["g1/manifest.json","g1/tiles/a.gph"]`) || !strings.HasSuffix(got, "<nil>") {
		t.Fatal(got)
	}
	if _, err := os.Stat(filepath.Join(n.dir, "notes.txt")); err != nil {
		t.Fatal("a file that no graph explains was removed", err)
	}
}

func TestNativeCollectionDeletesNothingWhenItRefuses(t *testing.T) {
	write := func(name, body string) func(*nativeCache, *registry) {
		return func(n *nativeCache, _ *registry) { _ = os.WriteFile(filepath.Join(n.dir, name), []byte(body), 0600) }
	}
	for name, c := range map[string]struct {
		change func(*nativeCache, *registry)
		want   string
	}{
		"rules":     {func(n *nativeCache, _ *registry) { n.policy.Rules.MinimumPrevious = 2 }, "policy/input_integrity"},
		"leases":    {func(n *nativeCache, _ *registry) { n.owned.LeaseDirectory = "/elsewhere" }, "policy/input_integrity"},
		"mode":      {func(n *nativeCache, _ *registry) { _ = os.Chmod(n.dir, 0755) }, "policy/input_integrity"},
		"marker":    {write(NativeCacheMarkerName, "maps-generated-native-cache-v2\n"), "policy/input_integrity"},
		"foreign":   {write("g1/upload.pbf", "mine"), "closed_inventory/input_integrity"},
		"link":      {func(n *nativeCache, _ *registry) { _ = os.Symlink("/", filepath.Join(n.dir, "l")) }, "closed_inventory/input_integrity"},
		"forbidden": {func(_ *nativeCache, r *registry) { r.forbidden = true }, "reference_fence/collection_not_permitted"},
		"lost":      {func(_ *nativeCache, r *registry) { r.failAt = 6 }, "reference_fence/registry_unavailable"},
		"clock": {func(n *nativeCache, _ *registry) {
			n.policy.AsOf = collectNow.Add(-2 * time.Minute)
			n.policy.Capacity.ReserveBytes = 1
		}, "capacity/input_integrity"},
		"space":   {func(n *nativeCache, _ *registry) { n.policy.Capacity.ReserveBytes = 1<<20 + 1 }, "capacity/capacity_gate"},
		"changed": {write("g1/tiles/a.gph", "tilf"), "physical_integrity/input_integrity"},
		"commit":  {func(_ *nativeCache, r *registry) { r.failAt = 14 }, "durable_retirement/registry_unavailable"},
	} {
		t.Run(name, func(t *testing.T) {
			r, _, _, old := threeReleases()
			n := newNativeCache(t, old)
			c.change(n, r)
			n.retire(r, old)
			got := n.collect(r)
			if !strings.Contains(got, "native_collection_failed/"+c.want+" 0") {
				t.Fatal(got, r.calls)
			}
			for _, file := range n.owned.Files {
				if _, err := os.Stat(filepath.Join(n.dir, file.Name)); err != nil {
					t.Fatal("removed", err)
				}
			}
		})
	}
}

func TestRetirementReservesOnlyWhatNothingNeeds(t *testing.T) {
	ownership, policy := strings.Repeat("e", 64), strings.Repeat("f", 64)
	rules := RetentionRules{time.Minute, 1}
	run := func(r *registry, wanted []NativeBinding, fn func(NativeCollectionView, func([]string) error) error) error {
		return Store{DB: r, Engineering: true}.withNativeCollection(context.Background(), rules, wanted, ownership, policy, time.Time{},
			func(_ context.Context, view NativeCollectionView, commit func([]string) error) error {
				return fn(view, commit)
			})
	}
	r, active, previous, old := threeReleases()
	wanted := []NativeBinding{{old, identity("1"), identity("a")}, {previous, identity("2"), identity("a")}}
	err := run(r, wanted, func(view NativeCollectionView, commit func([]string) error) error {
		if len(view.Bindings) != 3 || view.Bindings[active].GraphRelease != identity("3") {
			t.Fatal(view.Bindings)
		}
		for _, refused := range [][]string{{previous}, {active}, {old, old}} {
			if err := commit(refused); !errors.Is(err, ErrGate) {
				t.Fatal(refused, err)
			}
		}
		if err := commit(nil); !errors.Is(err, ErrInput) || r.committed {
			t.Fatal(err)
		}
		if err := commit([]string{old}); err != nil {
			t.Fatal(err)
		}
		return commit([]string{old})
	})
	if !errors.Is(err, ErrInput) || !r.committed || r.calls[len(r.calls)-2] != "INSERT "+old[:4] {
		t.Fatal(err, r.calls)
	}
	for name, change := range map[string]func(*registry){
		"another graph": func(r *registry) { r.bindings[old] = r.bindings[active] },
		"no such set":   func(r *registry) { delete(r.bindings, old) },
		"half a set":    func(r *registry) { r.bindings[old] = [2]string{r.bindings[old][0], r.bindings[active][1]} },
	} {
		r, _, _, _ := threeReleases()
		change(r)
		if err := run(r, wanted[:1], func(NativeCollectionView, func([]string) error) error { t.Fatal(name); return nil }); !errors.Is(err, ErrCompatibility) {
			t.Fatal(name, err)
		}
	}
	// A saved route on the graph protects it, though the set itself has left the policy.
	r, _, _, _ = threeReleases()
	r.references = [][]any{{identity("1"), identity("a"), int64(1), int64(1), int64(0)}}
	err = run(r, wanted[:1], func(_ NativeCollectionView, commit func([]string) error) error { return commit([]string{old}) })
	if !errors.Is(err, ErrGate) || r.committed {
		t.Fatal(err)
	}
}

// payloadCache holds one copy that the registry names, one that it does not, and one that is too new.
func payloadCache(t *testing.T, r *registry) (dir string, root *os.Root, names map[string]string) {
	t.Helper()
	dir, names = t.TempDir(), map[string]string{}
	r.artifacts = r.artifacts[:2]
	protected := []byte("owned payload")
	a := Artifact{Version: 1, Kind: "glyphs", Release: "x", PayloadSHA256: digest.Hex(protected), Requires: map[string]Ref{}}
	doc, _ := json.Marshal(a)
	r.artifacts = append(r.artifacts, []any{digest.Hex(doc), doc, a.PayloadSHA256})
	for name, body := range map[string]string{"protected": string(protected), "orphan": "orphan", "recent": "recent"} {
		names[name] = digest.Hex([]byte(body))
		at := collectNow.Add(-2 * time.Hour)
		if name == "recent" {
			at = collectNow.Add(-time.Hour)
		}
		path := filepath.Join(dir, names[name]+".blob")
		if err := errors.Join(os.WriteFile(path, []byte(body), 0600), os.Chtimes(path, at, at)); err != nil {
			t.Fatal(err)
		}
	}
	if err := os.WriteFile(filepath.Join(dir, ".maps-generated-payloads"), []byte(GeneratedCacheMarker), 0600); err != nil {
		t.Fatal(err)
	}
	root, err := os.OpenRoot(dir)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { root.Close() })
	return dir, root, names
}

func TestGeneratedCollectionRemovesOnlyOldUnnamedCopies(t *testing.T) {
	for name, c := range map[string]struct {
		change func(dir string, names map[string]string, r *registry, p *GCPolicy)
		want   string // of the log line; empty for a run that succeeds
	}{
		"dry":    {func(_ string, _ map[string]string, _ *registry, p *GCPolicy) { p.DryRun = true }, ""},
		"real":   {func(string, map[string]string, *registry, *GCPolicy) {}, ""},
		"budget": {func(_ string, _ map[string]string, _ *registry, p *GCPolicy) { p.MaxBytes = 5 }, "inventory/byte_limit"},
		"future": {func(_ string, _ map[string]string, _ *registry, p *GCPolicy) { p.Before = collectNow.Add(1) }, "policy/future_cutoff"},
		"unset":  {func(_ string, _ map[string]string, _ *registry, p *GCPolicy) { p.Before = time.Time{} }, "policy/invalid_policy"},
		"lost":   {func(_ string, _ map[string]string, r *registry, _ *GCPolicy) { r.failAt = 4 }, "registry/registry_unavailable"},
		"damaged": {func(dir string, names map[string]string, _ *registry, _ *GCPolicy) {
			_ = os.WriteFile(filepath.Join(dir, names["recent"]+".blob"), []byte("x"), 0600)
		}, "inventory/payload_integrity"},
		"foreign": {func(dir string, _ map[string]string, _ *registry, _ *GCPolicy) {
			_ = os.WriteFile(filepath.Join(dir, "mine.txt"), []byte("x"), 0600)
		}, "inventory/invalid_cache"},
		"marker": {func(dir string, _ map[string]string, _ *registry, _ *GCPolicy) {
			_ = os.Remove(filepath.Join(dir, ".maps-generated-payloads"))
		}, "inventory/invalid_cache"},
		"registry": {func(_ string, _ map[string]string, r *registry, _ *GCPolicy) {
			r.artifacts[0][2] = strings.Repeat("0", 64)
		}, "registry/reference_integrity"},
	} {
		t.Run(name, func(t *testing.T) {
			r, _, _, _ := threeReleases()
			dir, root, names := payloadCache(t, r)
			p := GCPolicy{Before: collectNow.Add(-time.Hour), MaxBytes: 6}
			c.change(dir, names, r, &p)
			got := collected(func(log *slog.Logger) (any, error) {
				return Store{DB: r, Engineering: true}.CollectGenerated(context.Background(), root, p, log)
			})
			_, err := os.Stat(filepath.Join(dir, names["orphan"]+".blob"))
			if removed := err != nil; removed != (name == "real") {
				t.Fatal("orphan removed:", removed, got)
			}
			for _, kept := range []string{"protected", "recent"} {
				if _, err := os.Stat(filepath.Join(dir, names[kept]+".blob")); err != nil {
					t.Fatal(kept, err)
				}
			}
			if c.want == "" && (!strings.HasSuffix(got, "<nil>") || !strings.Contains(got, `"eligible":["`+names["orphan"]+`"]`)) || c.want != "" && !strings.Contains(got, "release_gc_failed/"+c.want+" 0") {
				t.Fatal(got, r.calls)
			}
		})
	}
}
