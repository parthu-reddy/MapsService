package enginejobs

import (
	"context"
	"encoding/json"
	"io/fs"
	"mapsservice.local/maps/internal/ingestion"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"testing"
)

func completedFixture(t *testing.T) (Config, string) {
	t.Helper()
	r := root(t)
	p := policy()
	rawPolicy, _ := json.Marshal(p)
	guard, e := lock(r, "workspace.lock")
	if e != nil {
		t.Fatal(e)
	}
	guard.Close()
	release := "00000000-0000-4000-8000-000000000461"
	if e = r.Mkdir(release, 0700); e != nil {
		t.Fatal(e)
	}
	j, e := r.OpenRoot(release)
	if e != nil {
		t.Fatal(e)
	}
	defer j.Close()
	if e = j.Mkdir("attempt-001", 0700); e != nil {
		t.Fatal(e)
	}
	a, e := j.OpenRoot("attempt-001")
	if e != nil {
		t.Fatal(e)
	}
	defer a.Close()
	if e = a.Mkdir("tiles", 0700); e != nil {
		t.Fatal(e)
	}
	for name, raw := range map[string]string{"valhalla.json": "{}", "tiles/owned.gph": "independent sealed byte fixture"} {
		if e = a.WriteFile(name, []byte(raw), 0600); e != nil {
			t.Fatal(e)
		}
	}
	files, e := inventory(context.Background(), a, p, true)
	if e != nil {
		t.Fatal(e)
	}
	prepared, source := strings.Repeat("a", 64), strings.Repeat("b", 64)
	policySHA := ingestion.Digest(rawPolicy)
	s := State{Version: p.Version, Release: release, Prepared: prepared, Source: source, Policy: policySHA, Attempt: 1, Files: files}
	s.Key = ingestion.Digest([]byte(p.Version + "\n" + release + "\n" + prepared + "\n" + policySHA))
	if e = checkpoint(j, &s, "succeeded", "built", ""); e != nil {
		t.Fatal(e)
	}
	m := CompletedManifest{p.Version, release, prepared, source, policySHA, p.Image, p.Binaries, 1, files, false, false}
	body, _ := json.Marshal(m)
	if e = publish(j, "build.json", body); e != nil {
		t.Fatal(e)
	}
	resolved, e := filepath.EvalSymlinks(r.Name())
	if e != nil {
		t.Fatal(e)
	}
	return Config{Output: resolved, Release: release, Policy: rawPolicy, Prepared: "/unavailable-do-not-read-source"}, ingestion.Digest(body)
}

func TestCompletedInspectionExactManifestAndReadOnlyOutput(t *testing.T) {
	c, hash := completedFixture(t)
	ctx := context.Background()
	before := snapshotTree(t, c.Output)
	out, e := InspectCompleted(ctx, c, hash)
	if e != nil || out.Status != "inspected" || out.ManifestSHA256 != hash || out.DeletionAuthorized || len(out.Manifest.Files) != 2 || out.Manifest.Admitted || out.Manifest.Published {
		t.Fatal("completed output binding", out, e)
	}
	if !reflect.DeepEqual(before, snapshotTree(t, c.Output)) {
		t.Fatal("inspection changed native data/checkpoints")
	}
	bad := c
	bad.Resume = true
	_, e = InspectCompleted(ctx, bad, hash)
	requireCode(t, e, "INVALID_ENGINE_ARGUMENT")
	_, e = InspectCompleted(ctx, c, strings.Repeat("0", 64))
	requireCode(t, e, "ENGINE_OUTPUT_CORRUPT")
	p := policy()
	p.TimeoutSeconds++
	bad = c
	bad.Policy, _ = json.Marshal(p)
	_, e = InspectCompleted(ctx, bad, hash)
	requireCode(t, e, "ENGINE_JOB_IDENTITY_CONFLICT")
	r, e := os.OpenRoot(c.Output)
	if e != nil {
		t.Fatal(e)
	}
	defer r.Close()
	g, e := lock(r, "workspace.lock")
	if e != nil {
		t.Fatal(e)
	}
	_, e = InspectCompleted(ctx, c, hash)
	g.Close()
	requireCode(t, e, "ENGINE_WORKER_BUSY")
	stop, cancel := context.WithCancel(ctx)
	cancel()
	_, e = InspectCompleted(stop, c, hash)
	if e == nil {
		t.Fatal("cancellation ignored")
	}
}

func TestCompletedInspectionCorruptUnknownAndPartialOutputs(t *testing.T) {
	c, hash := completedFixture(t)
	root, e := os.OpenRoot(c.Output)
	if e != nil {
		t.Fatal(e)
	}
	defer root.Close()
	j, e := root.OpenRoot(c.Release)
	if e != nil {
		t.Fatal(e)
	}
	defer j.Close()
	a, e := j.OpenRoot("attempt-001")
	if e != nil {
		t.Fatal(e)
	}
	defer a.Close()
	original, e := a.ReadFile("tiles/owned.gph")
	if e != nil {
		t.Fatal(e)
	}
	_ = a.WriteFile("tiles/owned.gph", []byte("changed native bytes"), 0600)
	_, e = InspectCompleted(context.Background(), c, hash)
	requireCode(t, e, "ENGINE_OUTPUT_CORRUPT")
	_ = a.WriteFile("tiles/owned.gph", original, 0600)
	_ = a.WriteFile("unknown", []byte("unowned extra file"), 0600)
	_, e = InspectCompleted(context.Background(), c, hash)
	requireCode(t, e, "ENGINE_OUTPUT_CORRUPT")
	_ = a.Remove("unknown")
	if e = os.Symlink("owned.gph", filepath.Join(a.Name(), "tiles/link.gph")); e != nil {
		t.Fatal(e)
	}
	_, e = InspectCompleted(context.Background(), c, hash)
	requireCode(t, e, "UNSAFE_JOB_WORKSPACE")
	_ = a.Remove("tiles/link.gph")
	s, e := load(j)
	if e != nil {
		t.Fatal(e)
	}
	if e = checkpoint(j, &s, "paused", "built", ""); e != nil {
		t.Fatal(e)
	}
	_, e = InspectCompleted(context.Background(), c, hash)
	requireCode(t, e, "JOB_NOT_COMPLETE")
}

func snapshotTree(t *testing.T, name string) map[string]string {
	t.Helper()
	out := map[string]string{}
	e := filepath.WalkDir(name, func(p string, d fs.DirEntry, e error) error {
		if e != nil {
			return e
		}
		if !d.IsDir() {
			raw, e := os.ReadFile(p)
			if e != nil {
				return e
			}
			stat, e := os.Stat(p)
			if e != nil {
				return e
			}
			out[p] = ingestion.Digest(raw) + stat.ModTime().UTC().String()
		}
		return nil
	})
	if e != nil {
		t.Fatal(e)
	}
	return out
}
