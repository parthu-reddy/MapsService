package securityjournal

import (
	"bytes"
	"context"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
	"time"

	"mapsservice.local/maps/internal/access"
)

var key = bytes.Repeat([]byte{7}, 32)

func entry(id string) access.Journaled {
	return access.Journaled{ActorIssuer: "urn:issuer", ActorSubject: "owner", Command: access.Mutation{Key: "k-" + id + "-0123456789", Action: "revoke", ID: id, Expected: 1, GranteeIssuer: "urn:issuer", GranteeSubject: "viewer"}, Receipt: access.Receipt{EventID: "e-" + id, ResourceID: id, Revision: 1, Epoch: 2}}
}

func write(t *testing.T, dir, instance string, ids ...string) {
	t.Helper()
	w, err := Open(dir, instance, key)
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
	h, err := Load(dir, key)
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
		if _, err := Load(dir, key); !errors.Is(err, ErrIntegrity) {
			t.Error(name, err)
		}
	}
	dir := t.TempDir()
	write(t, dir, "edge-1", "a")
	if _, err := Load(dir, bytes.Repeat([]byte{8}, 32)); !errors.Is(err, ErrIntegrity) {
		t.Fatal("wrong key accepted", err)
	}
	// A line moved into another file names the wrong one.
	write(t, dir, "edge-2", "b")
	os.WriteFile(fileOf(t, dir, "edge-2"), all(fileOf(t, dir, "edge-1")), 0o600)
	if _, err := Load(dir, key); !errors.Is(err, ErrIntegrity) {
		t.Fatal("copied file accepted under another name", err)
	}
}

func TestAbsentHistoryIsNotEmptyHistory(t *testing.T) {
	if _, err := Load(t.TempDir(), key); !errors.Is(err, ErrUnavailable) {
		t.Fatal("an empty directory proved there was nothing to replay", err)
	}
	if _, err := Load(filepath.Join(t.TempDir(), "missing"), key); !errors.Is(err, ErrUnavailable) {
		t.Fatal(err)
	}
}

func TestConfigurationBounds(t *testing.T) {
	dir := t.TempDir()
	for _, instance := range []string{"", "../x", "Edge", "a/b"} {
		if _, err := Open(dir, instance, key); !errors.Is(err, ErrConfiguration) {
			t.Fatal(instance, err)
		}
	}
	if _, err := Open(dir, "edge-1", key[:16]); !errors.Is(err, ErrConfiguration) {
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
	w, _ := Open(dir, "edge-9", key)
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
	h, err := Load(dir, key)
	if err != nil {
		t.Fatal(err)
	}
	return Approved{SHA256: name, Journal: h.State, Ledgers: map[string]Ledger{"spatial": {7, name}}}
}

func unproven(t *testing.T, dir, scope string) bool {
	t.Helper()
	h, err := Load(dir, key)
	if err != nil {
		t.Fatal(err)
	}
	return h.Unproven(scope)
}

func opened(t *testing.T, dir, instance string) *Writer {
	t.Helper()
	w, err := Open(dir, instance, key)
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
	if w.Reapproved("first", "areas", at) == nil {
		t.Fatal("a scope reapproved without a gap")
	}
	if w.Gap(first) != nil || w.Record(context.Background(), entry("a")) != nil || !unproven(t, dir, "areas") || w.Reapproved("first", "areas", at) != nil {
		t.Fatal("not recorded")
	}
	if unproven(t, dir, "areas") || !unproven(t, dir, "roads") {
		t.Fatal("only the reapproved scope is proven")
	}
	// Another edge applies the same approval: nothing changes, the first times stand.
	other := opened(t, dir, "edge-2")
	if other.Gap(first) != nil || other.Reapproved("first", "areas", at.Add(time.Hour)) != nil {
		t.Fatal("a second edge")
	}
	h, err := Load(dir, key)
	if err != nil || len(h.Entries) != 1 || len(h.Files) != 1 || h.Approval != "first" || h.Ledgers["spatial"].SHA256 != "first" || !h.Opened("first", "areas").Equal(at) {
		t.Fatal("the reopening is not the first edge's", err, h.Approval, h.Opened("first", "areas"))
	}
	// A second approval stands in for the whole history before it, also for scopes
	// the first one never opened. The first does not come back.
	if other.Gap(approval(t, dir, "second")) != nil || !unproven(t, dir, "areas") {
		t.Fatal("an earlier approval covers a later loss")
	}
	if h, _ := Load(dir, key); !h.Opened("first", "areas").IsZero() {
		t.Fatal("an earlier approval still vouches for work done under it")
	}
	if err := w.Gap(first); !errors.Is(err, ErrSpent) {
		t.Fatal("an approval used again after another one", err)
	}
	if err := w.Reapproved("first", "areas", at); !errors.Is(err, ErrSpent) {
		t.Fatal("a scope reapproved under an earlier approval", err)
	}
	for _, scope := range []string{"areas", "roads"} {
		if other.Reapproved("second", scope, at) != nil || unproven(t, dir, scope) {
			t.Fatal("reapproved scope still unproven", scope)
		}
	}
	if h, _ := Load(dir, key); !h.Opened("first", "areas").IsZero() || h.Opened("second", "areas").IsZero() {
		t.Fatal("one approval vouches with another one's reopening")
	}
	if err := registering(dir, key, 0, func(b *book) error { _, err := b.append(Line{Kind: "gap"}); return err }); err != nil {
		t.Fatal(err)
	}
	if _, err := Load(dir, key); !errors.Is(err, ErrIntegrity) {
		t.Fatal("a gap without its approval loads", err)
	}
}

func TestAnApprovalEndsWithTheNextLoss(t *testing.T) {
	dir := t.TempDir()
	w := opened(t, dir, "edge-1")
	write(t, dir, "edge-2", "a")
	before := approval(t, dir, "before")
	os.Remove(fileOf(t, dir, "edge-2"))
	// An approval made before that loss did not know of it; one made after stands in.
	if err := w.Gap(before); !errors.Is(err, ErrSpent) {
		t.Fatal("an approval from before the loss", err)
	}
	after := approval(t, dir, "after")
	if w.Gap(after) != nil || w.Reapproved("after", "areas", time.Now()) != nil || unproven(t, dir, "areas") {
		t.Fatal("the approval made after the loss")
	}
	write(t, dir, "edge-3", "b")
	if unproven(t, dir, "areas") {
		t.Fatal("work after an approval")
	}
	os.Remove(fileOf(t, dir, "edge-3"))
	if err := w.Reapproved("after", "roads", time.Now()); !errors.Is(err, ErrSpent) {
		t.Fatal("a scope opened over a loss", err)
	}
	if err := w.Gap(after); !errors.Is(err, ErrSpent) || !unproven(t, dir, "areas") {
		t.Fatal("an approval used again after a loss", err)
	}
	// A journal begun again does not take an approval made for the one before.
	next := approval(t, dir, "next")
	os.Remove(filepath.Join(dir, register+".jsonl"))
	if _, err := Load(dir, key); !errors.Is(err, ErrUnavailable) {
		t.Fatal("a journal without its register", err)
	}
	if err := opened(t, dir, "edge-4").Gap(next); !errors.Is(err, ErrSpent) {
		t.Fatal("an approval made for another journal", err)
	}
}

// A running edge keeps every change it acknowledges, whatever happens to its file
// or the register, and goes on in a file that the register follows.
func TestARunningEdgeGoesOnInAFileTheRegisterFollows(t *testing.T) {
	for name, change := range map[string]func(dir, file string){
		"its file is lost":     func(_, file string) { os.Remove(file) },
		"the register is lost": func(dir, _ string) { os.Remove(filepath.Join(dir, register+".jsonl")) },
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
		if err := w.Gap(approval(t, dir, "x")); err != nil {
			t.Fatal(name, err)
		}
		if err := w.Record(context.Background(), entry("c")); err != nil {
			t.Fatal(name, err)
		}
		h, err := Load(dir, key)
		if err != nil || len(h.Lost) > 0 || h.Entries[len(h.Entries)-1].Entry.Command.ID != "c" {
			t.Fatal(name, "the next change is not covered", err, h.Lost)
		}
	}
}

// A crash between a change and its position leaves the file one line ahead. That
// change was never acknowledged, so it is not a loss.
func TestACrashBetweenAChangeAndItsPositionIsNoLoss(t *testing.T) {
	for lines := range 2 {
		dir := t.TempDir()
		w := opened(t, dir, "edge-1")
		if lines > 0 {
			if err := w.Record(context.Background(), entry("a")); err != nil {
				t.Fatal(err)
			}
		} else if err := registering(dir, key, 0, func(b *book) error {
			return w.begin(&book{registered: b.registered})
		}); err == nil {
			t.Fatal("no crash")
		}
		if lines > 0 {
			if _, err := w.own.append(Line{Kind: "mutation", Entry: new(entry("b"))}); err != nil {
				t.Fatal(err)
			}
		}
		if unproven(t, dir, "areas") {
			t.Fatal("a loss after", lines)
		}
		if err := w.Record(context.Background(), entry("c")); err != nil || unproven(t, dir, "areas") {
			t.Fatal("the next change", err)
		}
	}
}

func TestEdgesThatStartTogetherAreAllCovered(t *testing.T) {
	dir := t.TempDir()
	var all sync.WaitGroup
	for i := range 8 {
		all.Go(func() {
			w, err := Open(dir, "edge", key) // the same name, too
			if err != nil {
				t.Error(err)
				return
			}
			defer w.Close()
			for _, id := range []string{"a", "b"} {
				if err := w.Record(context.Background(), entry(fmt.Sprint(id, i))); err != nil {
					t.Error(err)
				}
				if h, err := Load(dir, key); err != nil || h.Unproven("areas") {
					t.Error("a check beside running edges", err, h.Lost)
				}
			}
		})
	}
	all.Wait()
	h, err := Load(dir, key)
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
		if _, err := c.append(line); err != nil {
			t.Fatal(err)
		}
	}
	if !unproven(t, dir, "areas") {
		t.Fatal("another file of the same name and length")
	}
	if _, err := c.append(Line{Kind: "gap", Approval: "x", Ledgers: map[string]Ledger{"spatial": {}}}); err != nil {
		t.Fatal(err)
	}
	if _, err := Load(dir, key); !errors.Is(err, ErrIntegrity) {
		t.Fatal("a register line in an edge's file", err)
	}
}
