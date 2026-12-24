package securityjournal

import (
	"bytes"
	"context"
	"errors"
	"fmt"
	"os"
	"path/filepath"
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
	write(t, dir, "edge-1", "d") // reopen continues the verified chain
	h, err := Load(dir, key)
	if err != nil {
		t.Fatal(err)
	}
	got := []string{}
	for _, l := range h.Entries {
		got = append(got, l.Entry.Command.ID)
	}
	if len(got) != 4 || len(h.Files) != 2 || h.Since.IsZero() {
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
	for _, tc := range []struct {
		name  string
		alter func(dir string, raw []byte) []byte
		want  error
	}{
		{"flipped byte", func(_ string, raw []byte) []byte {
			i := bytes.Index(raw, []byte(`"viewer"`))
			raw[i+1] = 'V'
			return raw
		}, ErrIntegrity},
		{"swapped lines", func(_ string, raw []byte) []byte {
			l := bytes.SplitAfter(raw, []byte("\n"))
			return bytes.Join([][]byte{l[0], l[2], l[1]}, nil)
		}, ErrIntegrity},
		{"genesis removed", func(_ string, raw []byte) []byte { return raw[bytes.IndexByte(raw, '\n')+1:] }, ErrIntegrity},
		{"torn tail", func(_ string, raw []byte) []byte { return raw[:len(raw)-5] }, ErrIntegrity},
		{"foreign file", func(dir string, raw []byte) []byte {
			os.WriteFile(filepath.Join(dir, "notes.txt"), []byte("x"), 0o600)
			return raw
		}, ErrIntegrity},
		{"emptied", func(_ string, raw []byte) []byte { return nil }, ErrIntegrity},
	} {
		t.Run(tc.name, func(t *testing.T) {
			dir := t.TempDir()
			write(t, dir, "edge-1", "a", "b")
			path := filepath.Join(dir, "edge-1.jsonl")
			raw, _ := os.ReadFile(path)
			if err := os.WriteFile(path, tc.alter(dir, raw), 0o600); err != nil {
				t.Fatal(err)
			}
			if _, err := Load(dir, key); !errors.Is(err, tc.want) {
				t.Fatal(err)
			}
			if _, err := Open(dir, "edge-1", key); tc.name != "foreign file" && err == nil {
				t.Fatal("writer continued an unverifiable chain")
			}
		})
	}
	dir := t.TempDir()
	write(t, dir, "edge-1", "a")
	if _, err := Load(dir, bytes.Repeat([]byte{8}, 32)); !errors.Is(err, ErrIntegrity) {
		t.Fatal("wrong key accepted", err)
	}
	// A line moved into another instance's file names the wrong instance.
	write(t, dir, "edge-2", "b")
	one, _ := os.ReadFile(filepath.Join(dir, "edge-1.jsonl"))
	os.WriteFile(filepath.Join(dir, "edge-2.jsonl"), one, 0o600)
	if _, err := Load(dir, key); !errors.Is(err, ErrIntegrity) {
		t.Fatal("copied file accepted under another instance", err)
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
	return Approved{SHA256: name, Register: h.Register, Missing: h.Missing, Ledgers: map[string]Ledger{"spatial": {7, name}}}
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
	if err != nil || len(h.Entries) != 1 || len(h.Files) != 2 || h.Approval != "first" || h.Ledgers["spatial"].SHA256 != "first" || !h.Opened("first", "areas").Equal(at) {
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
	if w.Gap(Approved{Register: h.Register}) != nil {
		t.Fatal("append")
	}
	if _, err := Load(dir, key); !errors.Is(err, ErrIntegrity) {
		t.Fatal("a gap without its approval loads", err)
	}
}

func TestEveryInstancesFileIsNamed(t *testing.T) {
	remove := func(dir, instance string) {
		if err := os.Remove(filepath.Join(dir, instance+".jsonl")); err != nil {
			t.Fatal(err)
		}
	}
	dir := t.TempDir()
	w := opened(t, dir, "edge-1")
	write(t, dir, "edge-2", "a")
	if unproven(t, dir, "areas") {
		t.Fatal("two whole files")
	}
	before := approval(t, dir, "before")
	remove(dir, "edge-2")
	h, err := Load(dir, key)
	if err != nil || len(h.Missing) != 1 || h.Missing[0] != "edge-2" || !h.Unproven("areas") {
		t.Fatal("a missing file is not a loss", err, h.Missing)
	}
	// An approval made before that loss did not know of it; one made after stands in.
	if err := w.Gap(before); !errors.Is(err, ErrSpent) {
		t.Fatal("an approval from before the loss", err)
	}
	after := approval(t, dir, "after")
	if w.Gap(after) != nil || w.Reapproved("after", "areas", time.Now()) != nil || unproven(t, dir, "areas") {
		t.Fatal("the approval made after the loss")
	}
	// And only until the next loss.
	write(t, dir, "edge-3", "b")
	remove(dir, "edge-3")
	if !unproven(t, dir, "areas") {
		t.Fatal("a file lost after an approval is not a loss")
	}
	if err := w.Gap(after); !errors.Is(err, ErrSpent) {
		t.Fatal("an approval used again after a loss", err)
	}
	if err := w.Reapproved("after", "roads", time.Now()); !errors.Is(err, ErrSpent) {
		t.Fatal("a scope opened over a missing file", err)
	}
	// Without the register nothing says which files there were.
	remove(dir, register)
	if _, err := Load(dir, key); !errors.Is(err, ErrUnavailable) {
		t.Fatal("files without a register", err)
	}
	// An edge that still runs is named again before its next change is acknowledged,
	// in a journal that starts now and that earlier approvals do not fit.
	since := time.Now()
	if err := w.Record(context.Background(), entry("c")); err != nil {
		t.Fatal(err)
	}
	h, err = Load(dir, key)
	if err != nil || h.Since.Before(since) || !h.members["edge-1"] {
		t.Fatal("the new register", err, h.Since, h.members)
	}
	if err := w.Gap(approvalFor(after, "again")); !errors.Is(err, ErrSpent) {
		t.Fatal("an approval made for another journal", err)
	}
}

func approvalFor(a Approved, name string) Approved { a.SHA256 = name; return a }

func TestTheRegisterIsVerifiedLikeEveryFile(t *testing.T) {
	path := func(dir string) string { return filepath.Join(dir, register+".jsonl") }
	dir := t.TempDir()
	write(t, dir, "edge-1", "a")
	whole, _ := os.ReadFile(path(dir))
	for name, raw := range map[string][]byte{
		"flipped byte":    bytes.Replace(whole, []byte(`"edge-1"`), []byte(`"edge-9"`), 1),
		"genesis removed": whole[bytes.IndexByte(whole, '\n')+1:],
	} {
		os.WriteFile(path(dir), raw, 0o600)
		if _, err := Load(dir, key); !errors.Is(err, ErrIntegrity) {
			t.Error(name, err)
		}
		if _, err := Open(dir, "edge-1", key); !errors.Is(err, ErrIntegrity) {
			t.Error("an edge starts on it:", name, err)
		}
	}
	// A crash can cut the last line before anything relied on it. The next start
	// drops it and names its own file.
	os.WriteFile(path(dir), whole[:len(whole)-5], 0o600)
	if _, err := Load(dir, key); !errors.Is(err, ErrIntegrity) {
		t.Fatal("cut line", err)
	}
	write(t, dir, "edge-1")
	if h, err := Load(dir, key); err != nil || !h.members["edge-1"] {
		t.Fatal("not repaired", err)
	}
	// No edge can take its name, and no edge's file can hold its lines.
	if _, err := Open(dir, register, key); !errors.Is(err, ErrConfiguration) {
		t.Fatal(err)
	}
	w := opened(t, dir, "edge-2")
	if w.append(Line{Kind: "member", Members: []string{"edge-1"}}) != nil {
		t.Fatal("append")
	}
	if _, err := Load(dir, key); !errors.Is(err, ErrIntegrity) {
		t.Fatal("a register line in an edge's file", err)
	}
}

func TestEdgesThatStartTogetherAreAllNamed(t *testing.T) {
	dir := t.TempDir()
	var all sync.WaitGroup
	for i := range 8 {
		all.Go(func() {
			w, err := Open(dir, fmt.Sprintf("edge-%d", i), key)
			if err != nil {
				t.Error(err)
				return
			}
			defer w.Close()
			if err := w.Record(context.Background(), entry(fmt.Sprint(i))); err != nil {
				t.Error(err)
			}
			if _, err := Load(dir, key); errors.Is(err, ErrUnavailable) {
				t.Error(err)
			}
		})
	}
	all.Wait()
	h, err := Load(dir, key)
	if err != nil || len(h.members) != 8 || len(h.Entries) != 8 || len(h.Missing) != 0 {
		t.Fatal(err, h.members, len(h.Entries))
	}
}
