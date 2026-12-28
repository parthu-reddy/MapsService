package jobs

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"testing"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/digest"
)

func wantCode(t *testing.T, err error, want string) {
	t.Helper()
	var issue *ingestion.Issue
	if !errors.As(err, &issue) || issue.Code != want {
		t.Fatalf("want %s, got %v", want, err)
	}
}
func workspace(t *testing.T) string {
	t.Helper()
	path := filepath.Join(t.TempDir(), "jobs")
	if err := Init(path, "operator"); err != nil {
		t.Fatal(err)
	}
	return path
}
func TestWorkspaceOwnershipAndCleanup(t *testing.T) {
	w := workspace(t)
	if err := os.Remove(filepath.Join(w, "candidates")); err != nil {
		t.Fatal(err)
	}
	if err := Init(w, "operator"); err != nil {
		t.Fatal(err)
	}
	wantCode(t, Init(w, "foreign"), "OWNER_MISMATCH")
	foreign := t.TempDir()
	_ = os.WriteFile(filepath.Join(foreign, "original"), []byte("keep"), 0600)
	wantCode(t, Init(foreign, "operator"), "WORKSPACE_NOT_EMPTY")
	r, _ := openWorkspace(w, "operator")
	defer r.Close()
	c, l, err := openCandidate(r, "00000000-0000-4000-8000-000000000001", true)
	if err != nil {
		t.Fatal(err)
	}
	s := State{Version: 1, ID: "id", Owner: "operator", Release: "00000000-0000-4000-8000-000000000001", ScratchLimit: DefaultScratch}
	if err := persist(c, &s, "failed", "EXAMPLE"); err != nil {
		t.Fatal(err)
	}
	_ = c.WriteFile("parsed.json", []byte("scratch"), 0600)
	c.Close()
	unlock(l)
	got, err := Cleanup(w, "operator", s.Release)
	if err != nil || got.Status != "cleaned" {
		t.Fatalf("cleanup: %+v %v", got, err)
	}
	if _, err := os.Stat(filepath.Join(w, "candidates", s.Release, "parsed.json")); !errors.Is(err, os.ErrNotExist) {
		t.Fatal("scratch retained")
	}
	wantCode(t, func() error { _, e := Cleanup(w, "operator", s.Release); return e }(), "CLEANUP_INELIGIBLE")
}
func TestScratchBoundariesAndUnsafePaths(t *testing.T) {
	for _, delta := range []int{-1, 0, 1} {
		raw := make([]byte, 128+delta)
		r, _ := os.OpenRoot(t.TempDir())
		err := atomicWrite(r, "data", raw, 128)
		if delta > 0 {
			wantCode(t, err, "SCRATCH_QUOTA")
		} else if err != nil {
			t.Fatal(err)
		}
		r.Close()
	}
	r, _ := os.OpenRoot(t.TempDir())
	defer r.Close()
	_ = r.Symlink("elsewhere", "data")
	wantCode(t, atomicWrite(r, "new", []byte("x"), 128), "UNSAFE_WORKSPACE")
}
func TestCandidateWorkerAndHistoryBounds(t *testing.T) {
	w := workspace(t)
	r, _ := openWorkspace(w, "operator")
	defer r.Close()
	c, l, _ := openCandidate(r, "00000000-0000-4000-8000-000000000001", true)
	_, _, err := openCandidate(r, "00000000-0000-4000-8000-000000000001", true)
	wantCode(t, err, "JOB_BUSY")
	s := State{Version: 1, ID: "one", ScratchLimit: DefaultScratch}
	if err := persist(c, &s, "running", ""); err != nil {
		t.Fatal(err)
	}
	// An uncommitted temporary is ignored; a corrupt accepted event rejects.
	_ = c.WriteFile("write.tmp", []byte("partial"), 0600)
	got, err := readState(c)
	if err != nil || got.Event != 1 {
		t.Fatal("temporary became checkpoint")
	}
	s.Event = MaxEvents
	wantCode(t, persist(c, &s, "failed", ""), "HISTORY_QUOTA")
	_ = c.WriteFile("event-002.json", []byte("broken"), 0600)
	_, err = readState(c)
	wantCode(t, err, "CHECKPOINT_CORRUPT")
	c.Close()
	unlock(l)
}

func TestAdoptedCandidateAndEventBoundaries(t *testing.T) {
	w := workspace(t)
	r, _ := openWorkspace(w, "operator")
	defer r.Close()
	for n := 1; n <= MaxJobs; n++ {
		id := fmt.Sprintf("00000000-0000-4000-8000-%012d", n)
		c, l, err := openCandidate(r, id, true)
		if err != nil {
			t.Fatalf("candidate %d: %v", n, err)
		}
		if n == MaxJobs {
			s := State{Version: 1, ID: "bounded", ScratchLimit: DefaultScratch}
			for event := 1; event <= MaxEvents; event++ {
				if err := persist(c, &s, "running", ""); err != nil {
					t.Fatal(err)
				}
			}
			wantCode(t, persist(c, &s, "running", ""), "HISTORY_QUOTA")
			got, err := readState(c)
			if err != nil || got.Event != MaxEvents {
				t.Fatal("history boundary lost")
			}
		}
		c.Close()
		unlock(l)
	}
	_, _, err := openCandidate(r, "00000000-0000-4000-8000-000000000999", true)
	wantCode(t, err, "CANDIDATE_QUOTA")
}
func TestAcquisitionPauseResumeAndConfigConflict(t *testing.T) {
	w := workspace(t)
	source := t.TempDir()
	body := []byte(`{"type":"FeatureCollection","features":[{"type":"Feature","properties":{},"geometry":{"type":"Point","coordinates":[1,2]}}]}`)
	sha := digest.Hex(body)
	original := "data/originals/sha256/" + sha[:2] + "/" + sha + "/original"
	m := ingestion.Manifest{SchemaVersion: 1, SourceID: "job-fixture", RecordKind: "original", SHA256: sha, Bytes: int64(len(body)), OriginalURI: original, CRS: "EPSG:4326", Synthetic: true, Acquisition: "acquired", Availability: "passed"}
	// Use a complete P01-shaped record; its original lexical bytes are pinned.
	raw, _ := json.Marshal(m)
	_ = os.MkdirAll(filepath.Dir(filepath.Join(source, original)), 0700)
	_ = os.WriteFile(filepath.Join(source, original), body, 0400)
	_ = os.WriteFile(filepath.Join(source, "manifest.json"), raw, 0400)
	c := Config{Workspace: w, Owner: "operator", Release: "00000000-0000-4000-8000-000000000001", SourceRoot: source, Manifest: "manifest.json", Format: "geojson", Compression: "none", Steps: 1, Connect: func(context.Context) (*pgx.Conn, error) { t.Fatal("paused job connected"); return nil, nil }}
	s, err := Run(context.Background(), c)
	if err != nil || s.Checkpoint != "acquired" || s.Status != "paused" {
		t.Fatalf("acquisition %+v %v", s, err)
	}
	c.Compression = "gzip"
	_, err = Run(context.Background(), c)
	wantCode(t, err, "JOB_IDENTITY_CONFLICT")
	c.Compression = "none"
	cancelled, cancel := context.WithCancel(context.Background())
	cancel()
	s, err = Run(cancelled, c)
	if err == nil || s.Status != "cancelled" || s.Checkpoint != "acquired" {
		t.Fatal("cancel lost checkpoint")
	}
}
