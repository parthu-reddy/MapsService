package securityjournal

import (
	"bytes"
	"context"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
	"time"
)

// Every state of the register and the files, against every kind of start. The
// table in docs/development/RECOVERY-SECURITY-FENCE.md ("Which journal states
// open") is this one.
//
// The journal of each row: edge-1 recorded a; edge-2 recorded b, c and d; edge-3
// started and changed nothing.
var journalStates = []struct {
	name   string
	change func(t *testing.T, dir, file, reg string)
	proven bool
}{
	{"whole", func(*testing.T, string, string, string) {}, true},
	{"file missing", func(t *testing.T, _, file, _ string) { os.Remove(file) }, false},
	{"file empty", func(t *testing.T, _, file, _ string) { os.Truncate(file, 0) }, false},
	{"file recreated", func(t *testing.T, _, file, _ string) {
		os.WriteFile(file, first(file, 1), 0o600)
	}, false},
	{"file replaced by an older copy", func(t *testing.T, _, file, _ string) { os.WriteFile(file, first(file, 2), 0o600) }, false},
	{"file cut at a line", func(t *testing.T, _, file, _ string) { os.WriteFile(file, first(file, 3), 0o600) }, false},
	{"file cut inside a line", func(t *testing.T, _, file, _ string) {
		raw, _ := os.ReadFile(file)
		os.WriteFile(file, raw[:len(raw)-5], 0o600)
	}, false},
	{"file unreadable", func(t *testing.T, _, file, _ string) {
		raw, _ := os.ReadFile(file)
		os.WriteFile(file, bytes.Replace(raw, []byte(`"viewer"`), []byte(`"Viewer"`), 1), 0o600)
	}, false},
	{"file with an unfinished line after its last change", func(t *testing.T, _, file, _ string) {
		raw, _ := os.ReadFile(file)
		os.WriteFile(file, append(raw, `{"schema_version":1,"inst`...), 0o600)
	}, true},
	{"new file with an unfinished first line", func(t *testing.T, dir, _, _ string) {
		os.WriteFile(filepath.Join(dir, "edge-9-0123456789abcdef.jsonl"), []byte(`{"schema`), 0o600)
	}, true},
	{"register missing", func(t *testing.T, _, _, reg string) { os.Remove(reg) }, false},
	{"register empty", func(t *testing.T, _, _, reg string) { os.Truncate(reg, 0) }, false},
	{"register unreadable", func(t *testing.T, _, _, reg string) {
		raw, _ := os.ReadFile(reg)
		os.WriteFile(reg, bytes.Replace(raw, []byte(`"edge-`), []byte(`"edgy-`), 1), 0o600)
	}, false},
	{"register older than the files", func(t *testing.T, _, _, reg string) {
		os.WriteFile(reg, first(reg, bytes.Count(all(reg), []byte("\n"))-2), 0o600)
	}, false},
	{"register with only its first line", func(t *testing.T, _, _, reg string) { os.WriteFile(reg, first(reg, 1), 0o600) }, false},
	{"register with an unfinished last line", func(t *testing.T, _, _, reg string) {
		os.WriteFile(reg, append(all(reg), `{"schema_ver`...), 0o600)
	}, true},
}

func all(path string) []byte { raw, _ := os.ReadFile(path); return raw }

func first(path string, lines int) []byte {
	return bytes.Join(bytes.SplitAfter(all(path), []byte("\n"))[:lines], nil)
}

// fileOf is the file an edge recorded its changes in.
func fileOf(t *testing.T, dir, instance string) string {
	t.Helper()
	found, _ := filepath.Glob(filepath.Join(dir, instance+"*.jsonl"))
	if len(found) != 1 {
		t.Fatal(instance, found)
	}
	return found[0]
}

var starts = map[string][]string{
	"no start, the running edge checks": {},
	"the same name restarted":           {"edge-2"},
	"a recreated or new edge":           {"edge-4"},
	"the edge that changed nothing":     {"edge-3"},
	"two edges together":                {"edge-2", "edge-1"},
}

func TestEveryStateOfTheJournalForEveryStart(t *testing.T) {
	for _, state := range journalStates {
		for start, edges := range starts {
			t.Run(strings.ReplaceAll(state.name+"/"+start, " ", "_"), func(t *testing.T) {
				t.Parallel()
				dir := t.TempDir()
				write(t, dir, "edge-1", "a")
				write(t, dir, "edge-2", "b", "c", "d")
				write(t, dir, "edge-3")
				before := approval(t, dir, "before")
				state.change(t, dir, fileOf(t, dir, "edge-2"), filepath.Join(dir, "register.jsonl"))
				// Every start also makes a change: work after a loss does not hide it.
				var together sync.WaitGroup
				for _, edge := range edges {
					together.Go(func() {
						if w, err := Open(dir, edge, key); err == nil {
							_ = w.Record(context.Background(), entry("after-"+edge))
							w.Close()
						}
					})
				}
				together.Wait()
				for check := range 2 {
					h, err := Load(dir, key)
					if proven := err == nil && !h.Unproven("areas"); proven != state.proven {
						t.Fatalf("check %d: proven %v, want %v: %v", check, proven, state.proven, err)
					}
					if state.proven && len(h.Entries) != 4+len(edges) {
						t.Fatal("changes", len(h.Entries))
					}
				}
				// The start with an approval. One from before a loss does not fit it; one made
				// after it opens the scope. A journal that cannot be read opens nothing.
				w, err := Open(dir, "edge-5", key)
				if err != nil {
					return
				}
				defer w.Close()
				if fits := w.Gap(before) == nil; fits != state.proven {
					t.Fatal("an approval from before", fits)
				}
				h, err := Load(dir, key)
				if err != nil {
					return
				}
				if w.Gap(Approved{SHA256: "after", Journal: h.State, Ledgers: before.Ledgers}) != nil || w.Reapproved("after", "areas", time.Now()) != nil || unproven(t, dir, "areas") || !unproven(t, dir, "roads") {
					t.Fatal("an approval made after")
				}
			})
		}
	}
}

// The rows of the table that need no edge-2: an empty system, a journal from
// before the register, and what the files alone cannot show.
func TestAJournalCoversWhatHappenedSinceItsRegisterBegan(t *testing.T) {
	dir := t.TempDir()
	begun := time.Now()
	opened(t, dir, "edge-1")
	h, err := Load(dir, key)
	if err != nil || h.Unproven("areas") || len(h.Files) != 0 || h.Since.Before(begun) {
		t.Fatal("a first start", err, h.Files)
	}
	first := h.Register

	// All of it gone: a new journal, which covers nothing before it.
	os.Remove(filepath.Join(dir, register+".jsonl"))
	f, err := os.Create(filepath.Join(dir, "edge-0.jsonl")) // and one file from before registers
	if err != nil {
		t.Fatal(err)
	}
	defer f.Close()
	c := chain{file: f, name: "edge-0", key: key}
	for _, line := range []Line{{Kind: "genesis"}, {Kind: "mutation", Entry: new(entry("old"))}} {
		if _, err := c.append(line); err != nil {
			t.Fatal(err)
		}
	}
	opened(t, dir, "edge-1")
	h, err = Load(dir, key)
	if err != nil || h.Unproven("areas") || len(h.Entries) != 1 || h.Register == first || !h.Since.After(h.Entries[0].RecordedAt) {
		t.Fatal("a journal begun later", err, h.Lost, h.Since)
	}
}
