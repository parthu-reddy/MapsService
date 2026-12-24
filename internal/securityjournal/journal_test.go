package securityjournal

import (
	"bytes"
	"context"
	"errors"
	"os"
	"path/filepath"
	"testing"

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

func TestLostHistoryStaysUnprovenUntilEachScopeIsReapproved(t *testing.T) {
	dir := t.TempDir()
	w, err := Open(dir, "edge-1", key)
	if err != nil {
		t.Fatal(err)
	}
	defer w.Close()
	unproven := func(scope string) bool {
		h, err := Load(dir, key)
		if err != nil {
			t.Fatal(err)
		}
		return h.Unproven(scope)
	}
	if unproven("areas") {
		t.Fatal("a whole journal reads as lost")
	}
	if w.Gap("first") != nil || w.Record(context.Background(), entry("a")) != nil || w.Reapproved("first", "areas") != nil {
		t.Fatal("not recorded")
	}
	if unproven("areas") || !unproven("roads") {
		t.Fatal("only the reapproved scope is proven")
	}
	// A second loss needs its own approval, on whichever edge it was applied.
	write(t, dir, "edge-2")
	other, err := Open(dir, "edge-2", key)
	if err != nil {
		t.Fatal(err)
	}
	defer other.Close()
	if other.Gap("second") != nil || !unproven("areas") {
		t.Fatal("an earlier approval covers a later loss")
	}
	if other.Reapproved("second", "areas") != nil || unproven("areas") {
		t.Fatal("reapproved scope still unproven")
	}
	if h, err := Load(dir, key); err != nil || len(h.Entries) != 1 {
		t.Fatal("markers read as changes", err)
	}
	if w.Gap("") != nil {
		t.Fatal("append")
	}
	if _, err := Load(dir, key); !errors.Is(err, ErrIntegrity) {
		t.Fatal("a gap without its approval loads", err)
	}
}
