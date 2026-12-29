package securityjournal

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"syscall"
	"testing"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
)

var key = bytes.Repeat([]byte{7}, 32)

func entry(id string) access.Journaled {
	return access.Journaled{ActorIssuer: "urn:issuer", ActorSubject: "owner", Command: access.Mutation{Key: "k-" + id + "-0123456789", Action: "revoke", ID: id, Expected: 1, GranteeIssuer: "urn:issuer", GranteeSubject: "viewer"}, Receipt: access.Receipt{EventID: "e-" + id, ResourceID: id, Revision: 1, Epoch: 2}}
}

func write(t *testing.T, dir, instance string, ids ...string) {
	t.Helper()
	w, err := Open(context.Background(), dir, instance, key)
	if err != nil {
		t.Fatal(err)
	}
	defer w.Close()
	for _, id := range ids {
		if err := w.Record(context.Background(), entry(id)); err != nil {
			t.Fatal(err)
		}
	}
}

func TestRoundTripAcrossInstancesAndReopen(t *testing.T) {
	dir := t.TempDir()
	write(t, dir, "edge-1", "a", "b")
	write(t, dir, "edge-2", "c")
	write(t, dir, "edge-1", "d") // a later start of the same edge has its own file
	h, err := Load(context.Background(), dir, key)
	if err != nil {
		t.Fatal(err)
	}
	got := []string{}
	for _, l := range h.Entries {
		got = append(got, l.Entry.Command.ID)
	}
	if len(got) != 4 || len(h.Files) != 3 || h.Since.IsZero() {
		t.Fatal(got, h.Files)
	}
	seen := map[string]bool{}
	for _, id := range got {
		seen[id] = true
	}
	for _, id := range []string{"a", "b", "c", "d"} {
		if !seen[id] {
			t.Fatal("missing", id)
		}
	}
	if h.Entries[0].Entry.Command.Key == "" || h.Entries[0].Entry.Receipt.EventID == "" {
		t.Fatal("replay key or receipt not retained")
	}
}

func TestEveryAlterationFailsTheWholeLoad(t *testing.T) {
	for name, alter := range map[string]func(dir string, raw []byte) []byte{
		"flipped byte": func(_ string, raw []byte) []byte {
			return bytes.Replace(raw, []byte(`"viewer"`), []byte(`"Viewer"`), 1)
		},
		"flipped byte in the last line": func(_ string, raw []byte) []byte {
			at := bytes.LastIndex(raw, []byte(`"viewer"`))
			return append(append(raw[:at:at], `"Viewer"`...), raw[at+len(`"viewer"`):]...)
		},
		"changed register": func(dir string, raw []byte) []byte {
			path := filepath.Join(dir, registerFile)
			os.WriteFile(path, bytes.Replace(all(path), []byte(`"changes":2`), []byte(`"changes":0`), 1), 0o600)
			return raw
		},
		"swapped lines": func(_ string, raw []byte) []byte {
			l := bytes.SplitAfter(raw, []byte("\n"))
			return bytes.Join([][]byte{l[0], l[2], l[1]}, nil)
		},
		"genesis removed": func(_ string, raw []byte) []byte { return raw[bytes.IndexByte(raw, '\n')+1:] },
		"foreign file": func(dir string, raw []byte) []byte {
			os.WriteFile(filepath.Join(dir, "notes.txt"), []byte("x"), 0o600)
			return raw
		},
	} {
		dir := t.TempDir()
		write(t, dir, "edge-1", "a", "b")
		path := fileOf(t, dir, "edge-1")
		if err := os.WriteFile(path, alter(dir, all(path)), 0o600); err != nil {
			t.Fatal(err)
		}
		if _, err := Load(context.Background(), dir, key); !errors.Is(err, ErrIntegrity) {
			t.Error(name, err)
		}
	}
	dir := t.TempDir()
	write(t, dir, "edge-1", "a")
	if _, err := Load(context.Background(), dir, bytes.Repeat([]byte{8}, 32)); !errors.Is(err, ErrIntegrity) {
		t.Fatal("wrong key accepted", err)
	}
	// A line moved into another file names the wrong one.
	write(t, dir, "edge-2", "b")
	os.WriteFile(fileOf(t, dir, "edge-2"), all(fileOf(t, dir, "edge-1")), 0o600)
	if _, err := Load(context.Background(), dir, key); !errors.Is(err, ErrIntegrity) {
		t.Fatal("copied file accepted under another name", err)
	}
}

// Where nothing is, a journal begins: it covers nothing before this moment.
func TestAbsentHistoryIsNotEmptyHistory(t *testing.T) {
	before := time.Now()
	if h, err := Load(context.Background(), t.TempDir(), key); err != nil || h.Since.Before(before) {
		t.Fatal("an empty directory proved there was nothing to replay", err)
	}
	if _, err := Load(context.Background(), filepath.Join(t.TempDir(), "missing"), key); !errors.Is(err, ErrUnavailable) {
		t.Fatal(err)
	}
}

func TestConfigurationBounds(t *testing.T) {
	dir := t.TempDir()
	for _, instance := range []string{"", "../x", "Edge", "a/b"} {
		if _, err := Open(context.Background(), dir, instance, key); !errors.Is(err, ErrConfiguration) {
			t.Fatal(instance, err)
		}
	}
	if _, err := Open(context.Background(), dir, "edge-1", key[:16]); !errors.Is(err, ErrConfiguration) {
		t.Fatal("short key")
	}
	path := filepath.Join(dir, "key")
	os.WriteFile(path, key, 0o644)
	if _, err := ReadKey(path); !errors.Is(err, ErrConfiguration) {
		t.Fatal("group-readable key accepted")
	}
	os.Chmod(path, 0o600)
	if k, err := ReadKey(path); err != nil || !bytes.Equal(k, key) {
		t.Fatal(err)
	}
	w, _ := Open(context.Background(), dir, "edge-9", key)
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if err := w.Record(ctx, entry("x")); err == nil {
		t.Fatal("cancelled record")
	}
	w.Close()
	if err := w.Record(context.Background(), entry("x")); !errors.Is(err, ErrUnavailable) {
		t.Fatal("closed writer recorded")
	}
}

// approval is one made for the journal as it is now.
func approval(t *testing.T, dir, name string) Approved {
	t.Helper()
	h, err := Load(context.Background(), dir, key)
	if err != nil {
		t.Fatal(err)
	}
	return Approved{SHA256: name, Journal: h.State, Ledgers: map[string]Ledger{"spatial": {7, name}}}
}

func unproven(t *testing.T, dir, scope string) bool {
	t.Helper()
	h, err := Load(context.Background(), dir, key)
	if err != nil {
		t.Fatal(err)
	}
	return h.Unproven(scope)
}

func opened(t *testing.T, dir, instance string) *Writer {
	t.Helper()
	w, err := Open(context.Background(), dir, instance, key)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { w.Close() })
	return w
}

func TestLostHistoryStaysUnprovenUntilEachScopeIsReapproved(t *testing.T) {
	dir, at := t.TempDir(), time.Now()
	w := opened(t, dir, "edge-1")
	if unproven(t, dir, "areas") {
		t.Fatal("a whole journal reads as lost")
	}
	first := approval(t, dir, "first")
	if w.Reapproved(context.Background(), "first", "areas", at) == nil {
		t.Fatal("a scope reapproved without a gap")
	}
	if w.Gap(context.Background(), first) != nil || w.Record(context.Background(), entry("a")) != nil || !unproven(t, dir, "areas") || w.Reapproved(context.Background(), "first", "areas", at) != nil {
		t.Fatal("not recorded")
	}
	if unproven(t, dir, "areas") || !unproven(t, dir, "roads") {
		t.Fatal("only the reapproved scope is proven")
	}
	// Another edge applies the same approval: nothing changes, the first times stand.
	other := opened(t, dir, "edge-2")
	if other.Gap(context.Background(), first) != nil || other.Reapproved(context.Background(), "first", "areas", at.Add(time.Hour)) != nil {
		t.Fatal("a second edge")
	}
	h, err := Load(context.Background(), dir, key)
	if err != nil || len(h.Entries) != 1 || len(h.Files) != 1 || h.Approval != "first" || h.Ledgers["spatial"].SHA256 != "first" || !h.Opened("first", "areas").Equal(at) {
		t.Fatal("the reopening is not the first edge's", err, h.Approval, h.Opened("first", "areas"))
	}
	// A second approval stands in for the whole history before it, also for scopes
	// the first one never opened. The first does not come back.
	if other.Gap(context.Background(), approval(t, dir, "second")) != nil || !unproven(t, dir, "areas") {
		t.Fatal("an earlier approval covers a later loss")
	}
	if h, _ := Load(context.Background(), dir, key); !h.Opened("first", "areas").IsZero() {
		t.Fatal("an earlier approval still vouches for work done under it")
	}
	if err := w.Gap(context.Background(), first); !errors.Is(err, ErrSpent) {
		t.Fatal("an approval used again after another one", err)
	}
	if err := w.Reapproved(context.Background(), "first", "areas", at); !errors.Is(err, ErrSpent) {
		t.Fatal("a scope reapproved under an earlier approval", err)
	}
	for _, scope := range []string{"areas", "roads"} {
		if other.Reapproved(context.Background(), "second", scope, at) != nil || unproven(t, dir, scope) {
			t.Fatal("reapproved scope still unproven", scope)
		}
	}
	if h, _ := Load(context.Background(), dir, key); !h.Opened("first", "areas").IsZero() || h.Opened("second", "areas").IsZero() {
		t.Fatal("one approval vouches with another one's reopening")
	}
	if err := w.Gap(context.Background(), Approved{Journal: approval(t, dir, "x").Journal}); !errors.Is(err, ErrSpent) {
		t.Fatal("a gap without its approval", err)
	}
}

func TestAnApprovalEndsWithTheNextLoss(t *testing.T) {
	dir := t.TempDir()
	w := opened(t, dir, "edge-1")
	write(t, dir, "edge-2", "a")
	before := approval(t, dir, "before")
	os.Remove(fileOf(t, dir, "edge-2"))
	// An approval made before that loss did not know of it; one made after stands in.
	if err := w.Gap(context.Background(), before); !errors.Is(err, ErrSpent) {
		t.Fatal("an approval from before the loss", err)
	}
	after := approval(t, dir, "after")
	if w.Gap(context.Background(), after) != nil || w.Reapproved(context.Background(), "after", "areas", time.Now()) != nil || unproven(t, dir, "areas") {
		t.Fatal("the approval made after the loss")
	}
	write(t, dir, "edge-3", "b")
	if unproven(t, dir, "areas") {
		t.Fatal("work after an approval")
	}
	os.Remove(fileOf(t, dir, "edge-3"))
	if err := w.Reapproved(context.Background(), "after", "roads", time.Now()); !errors.Is(err, ErrSpent) {
		t.Fatal("a scope opened over a loss", err)
	}
	if err := w.Gap(context.Background(), after); !errors.Is(err, ErrSpent) || !unproven(t, dir, "areas") {
		t.Fatal("an approval used again after a loss", err)
	}
	// A journal begun again does not take an approval made for the one before.
	next := approval(t, dir, "next")
	os.Remove(filepath.Join(dir, registerFile))
	if err := opened(t, dir, "edge-4").Gap(context.Background(), next); !errors.Is(err, ErrSpent) {
		t.Fatal("an approval made for another journal", err)
	}
}

// A running edge keeps every change it acknowledges, whatever happens to its file
// or the register, and goes on in a file that the register follows.
func TestARunningEdgeGoesOnInAFileTheRegisterFollows(t *testing.T) {
	for name, change := range map[string]func(dir, file string){
		"its file is lost":     func(_, file string) { os.Remove(file) },
		"the register is lost": func(dir, _ string) { os.Remove(filepath.Join(dir, registerFile)) },
	} {
		dir := t.TempDir()
		w := opened(t, dir, "edge-1")
		if err := w.Record(context.Background(), entry("a")); err != nil {
			t.Fatal(err)
		}
		change(dir, fileOf(t, dir, "edge-1"))
		if err := opened(t, dir, "edge-2").Record(context.Background(), entry("b")); err != nil {
			t.Fatal(err)
		}
		if !unproven(t, dir, "areas") {
			t.Fatal(name, "is not a loss")
		}
		if err := w.Gap(context.Background(), approval(t, dir, "x")); err != nil {
			t.Fatal(name, err)
		}
		if err := w.Record(context.Background(), entry("c")); err != nil {
			t.Fatal(name, err)
		}
		h, err := Load(context.Background(), dir, key)
		if err != nil || len(h.Lost) > 0 || h.Entries[len(h.Entries)-1].Entry.Command.ID != "c" {
			t.Fatal(name, "the next change is not covered", err, h.Lost)
		}
	}
}

// A crash between a change and its position leaves the file one change ahead, also
// when it is a new file. That change was never acknowledged, so it is not a loss.
func TestACrashBetweenAChangeAndItsPositionIsNoLoss(t *testing.T) {
	for before := range 3 {
		dir := t.TempDir()
		w := opened(t, dir, "edge-1")
		for i := range before {
			if err := w.Record(context.Background(), entry(fmt.Sprint("a", i))); err != nil {
				t.Fatal(err)
			}
		}
		kept := all(filepath.Join(dir, registerFile))
		if err := w.Record(context.Background(), entry("b")); err != nil {
			t.Fatal(err)
		}
		os.WriteFile(filepath.Join(dir, registerFile), kept, 0o600)
		if unproven(t, dir, "areas") {
			t.Fatal("a loss after", before)
		}
		if err := w.Record(context.Background(), entry("c")); err != nil || unproven(t, dir, "areas") {
			t.Fatal("the next change", err)
		}
	}
}

// A change waits for the lock until its own deadline, and is then not acknowledged.
func TestAChangeGivesUpOnTheLockAtItsDeadline(t *testing.T) {
	dir := t.TempDir()
	w := opened(t, dir, "edge-1")
	held, free, freed := make(chan struct{}), make(chan struct{}), make(chan struct{})
	go func() {
		defer close(freed)
		_ = locked(context.Background(), dir, key, func(*book) error { close(held); <-free; return nil })
	}()
	<-held
	ctx, cancel := context.WithTimeout(context.Background(), 50*time.Millisecond)
	defer cancel()
	done := make(chan error, 2)
	for range 2 { // the second also waits for the first of the same process
		go func() { done <- w.Record(ctx, entry("a")) }()
	}
	for range 2 {
		select {
		case err := <-done:
			if !errors.Is(err, ErrUnavailable) {
				t.Error("acknowledged without the lock", err)
			}
		case <-time.After(5 * time.Second):
			t.Error("still waiting after its deadline")
		}
	}
	close(free)
	<-freed
	if err := w.Record(context.Background(), entry("a")); err != nil || unproven(t, dir, "areas") {
		t.Fatal("the same change afterwards", err)
	}
}

// grown is a journal with one file of this many changes, as if edge-1 had recorded
// them, and the writer that goes on with it.
func grown(t *testing.T, changes int) (string, *Writer) {
	t.Helper()
	dir := t.TempDir()
	w := opened(t, dir, "edge-1")
	if err := w.Record(context.Background(), entry("a")); err != nil {
		t.Fatal(err)
	}
	lines := bytes.Buffer{}
	for n := 1; n < changes; n++ {
		line := Line{Schema: 1, Instance: w.own.name, Sequence: w.own.at.Sequence + 1, Previous: w.own.previous, Kind: "mutation", RecordedAt: time.Now().UTC(), Entry: new(entry("a"))}
		body := line.body()
		line.MAC = mac(key, body)
		// The line as it is written, without encoding it a second time.
		lines.Write(bytes.Replace(body, []byte(`"mac":""`), []byte(`"mac":"`+line.MAC+`"`), 1))
		lines.WriteByte('\n')
		w.own.at, w.own.previous = Position{line.Sequence, line.MAC}, digest.Hex(body)
	}
	if _, err := w.own.file.Write(lines.Bytes()); err != nil {
		t.Fatal(err)
	}
	if err := locked(context.Background(), dir, key, func(b *book) error {
		b.Positions[w.own.name], b.Changes = w.own.at, int64(changes)
		return b.save()
	}); err != nil {
		t.Fatal(err)
	}
	return dir, w
}

// spent is the processor time of this process. The wall clock would also hold the disk, which
// may still be writing the many changes this test has just made.
func spent(t *testing.T) time.Duration {
	t.Helper()
	var use syscall.Rusage
	if err := syscall.Getrusage(syscall.RUSAGE_SELF, &use); err != nil {
		t.Fatal(err)
	}
	return time.Duration(use.Utime.Nano() + use.Stime.Nano())
}

// The cost of a change follows the number of files, not of changes, and there is no
// number of changes at which it stops.
func TestAChangeCostsTheSameAfterManyChanges(t *testing.T) {
	cost := func(w *Writer) time.Duration {
		best := time.Hour
		for i := range 5 {
			began := spent(t)
			if err := w.Record(context.Background(), entry(fmt.Sprint("n", i))); err != nil {
				t.Fatal(err)
			}
			best = min(best, spent(t)-began)
		}
		return best
	}
	small, few := grown(t, 2)
	large, many := grown(t, 120000)
	first, last := cost(few), cost(many)
	if last > 5*first+20*time.Millisecond {
		t.Fatal("a change after 120000 others takes", last, "and after 2", first)
	}
	if a, b := len(all(filepath.Join(small, registerFile))), len(all(filepath.Join(large, registerFile))); b > a+16 {
		t.Fatal("the register grew with the changes", a, b)
	}
	// A new start, a check and a loss still work.
	if err := opened(t, large, "edge-2").Record(context.Background(), entry("z")); err != nil {
		t.Fatal(err)
	}
	h, err := Load(context.Background(), large, key)
	if err != nil || h.Unproven("areas") || len(h.Entries) != 120006 || h.Changes != 120006 {
		t.Fatal(err, h.Lost, len(h.Entries), h.Changes)
	}
}

// Months of starts leave one file, and one position, for each start that changed
// something.
func TestManyStartsKeepAChangeAffordable(t *testing.T) {
	dir := t.TempDir()
	w := opened(t, dir, "edge-1")
	if err := locked(context.Background(), dir, key, func(b *book) error {
		for n := range 2000 {
			name := fmt.Sprintf("edge-%064x", n)
			f, err := os.Create(filepath.Join(dir, name+".jsonl"))
			if err != nil {
				return err
			}
			c := chain{name: name, key: key}
			line := Line{Schema: 1, Instance: name, Sequence: 1, Kind: "genesis", RecordedAt: time.Now().UTC(), Register: b.Register}
			line.MAC = mac(key, line.body())
			raw, _ := json.Marshal(line)
			_, err = f.Write(append(raw, '\n'))
			if err = errors.Join(err, f.Close()); err != nil {
				return err
			}
			b.Positions[c.name] = Position{1, line.MAC}
		}
		return b.save()
	}); err != nil {
		t.Fatal(err)
	}
	began := time.Now()
	if err := w.Record(context.Background(), entry("a")); err != nil {
		t.Fatal(err)
	}
	if took := time.Since(began); took > time.Second {
		t.Fatal("a change beside 2000 files takes", took)
	}
	if unproven(t, dir, "areas") {
		t.Fatal("many files")
	}
}

func TestEdgesThatStartTogetherAreAllCovered(t *testing.T) {
	dir := t.TempDir()
	var all sync.WaitGroup
	for i := range 8 {
		all.Go(func() {
			w, err := Open(context.Background(), dir, "edge", key) // the same name, too
			if err != nil {
				t.Error(err)
				return
			}
			defer w.Close()
			for _, id := range []string{"a", "b"} {
				if err := w.Record(context.Background(), entry(fmt.Sprint(id, i))); err != nil {
					t.Error(err)
				}
				if h, err := Load(context.Background(), dir, key); err != nil || h.Unproven("areas") {
					t.Error("a check beside running edges", err, h.Lost)
				}
			}
		})
	}
	all.Wait()
	h, err := Load(context.Background(), dir, key)
	if err != nil || len(h.Files) != 8 || len(h.Entries) != 16 || len(h.Lost) != 0 {
		t.Fatal(err, h.Lost, len(h.Entries))
	}
}

// A file must hold the very line the register names, and only an edge's lines.
func TestAFileIsTheOneTheRegisterFollows(t *testing.T) {
	dir := t.TempDir()
	write(t, dir, "edge-1", "a")
	file := fileOf(t, dir, "edge-1")
	os.Remove(file)
	// As long as the lost one, valid, under the same name, but with another change.
	f, err := os.Create(file)
	if err != nil {
		t.Fatal(err)
	}
	defer f.Close()
	c := chain{file: f, name: strings.TrimSuffix(filepath.Base(file), ".jsonl"), key: key}
	for _, line := range []Line{{Kind: "genesis", Register: "x"}, {Kind: "mutation", Entry: new(entry("b"))}} {
		if err := c.append(line); err != nil {
			t.Fatal(err)
		}
	}
	if !unproven(t, dir, "areas") {
		t.Fatal("another file of the same name and length")
	}
	if err := c.append(Line{Kind: "genesis", Register: "x"}); err != nil {
		t.Fatal(err)
	}
	if _, err := Load(context.Background(), dir, key); !errors.Is(err, ErrIntegrity) {
		t.Fatal("a second beginning in a file", err)
	}
}

// `journal back` reads these two facts from the register without the journal's key.
func TestTheRegisterSaysWhetherAnythingWasRecorded(t *testing.T) {
	dir := t.TempDir()
	w := opened(t, dir, "edge-1")
	if !bytes.Contains(all(filepath.Join(dir, registerFile)), []byte(`"changes":0,`)) {
		t.Fatal("a new register")
	}
	if err := w.Record(context.Background(), entry("a")); err != nil {
		t.Fatal(err)
	}
	os.Remove(fileOf(t, dir, "edge-1"))
	if !unproven(t, dir, "areas") || bytes.Contains(all(filepath.Join(dir, registerFile)), []byte(`"changes":0,`)) {
		t.Fatal("a change whose file is lost is still counted")
	}
}
