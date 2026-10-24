package savedroutes

import (
	"bytes"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/routinggraph"
)

func TestSelectionSnapshotsBoundsAndExpiry(t *testing.T) {
	d, o, c := fixtureDirection(0, 2)
	other, _, _ := fixtureDirection(.002, 2)
	s := NewSelections()
	now := time.Date(2026, 10, 23, 0, 0, 0, 0, time.UTC)
	s.now = func() time.Time { return now }
	token, err := s.Publish([]routinggraph.Direction{d, other}, o, c)
	if err != nil || len(token) != 64 {
		t.Fatal(token, err)
	}
	ref := SelectionReference{token, c.SetID, other.ID, 1, other.ComputedAt}
	p, err := s.resolve(ref)
	c.Alternative = 1
	want, _ := Select(other, o, c)
	if err != nil || !bytes.Equal(p.JSON(), want.JSON()) {
		t.Fatal("alternative changed", err)
	}
	inspected, err := s.Inspect(token, 1)
	if err != nil || !bytes.Equal(inspected.JSON(), want.JSON()) {
		t.Fatal("inspection changed selection", err)
	}
	native, _ := inspected.Native()
	native.Legs[0].Geometry[0][0] = 90
	inspected, _ = s.Inspect(token, 1)
	untouched, _ := inspected.Native()
	if untouched.Legs[0].Geometry[0][0] == 90 {
		t.Fatal("inspection mutated staged native data")
	}
	for _, alternative := range []int{-1, 2, 3} {
		if _, err := s.Inspect(token, alternative); err != ErrInput {
			t.Fatal("invalid inspected alternative", alternative, err)
		}
	}
	if _, err := s.Inspect("forged", 0); err != ErrInput {
		t.Fatal("invalid inspection token", err)
	}
	if _, err := s.Inspect(strings.Repeat("a", 64), 0); err != ErrSelection {
		t.Fatal("unknown inspection token", err)
	}
	wrongTime := ref
	wrongTime.ComputedAt = "2026-10-21T00:00:01Z"
	if _, err = s.resolve(wrongTime); err != ErrInput {
		t.Fatal("different calculation time accepted", err)
	}
	other.Legs[0].Geometry[1][1] = 10
	got, _ := s.resolve(ref)
	if !bytes.Equal(got.JSON(), want.JSON()) {
		t.Fatal("caller mutated snapshot")
	}
	for _, bad := range []SelectionReference{{token, c.SetID, d.ID, 1, d.ComputedAt}, {token, "other-set", other.ID, 1, other.ComputedAt}, {token, c.SetID, d.ID, 2, d.ComputedAt}, {"no-token", c.SetID, d.ID, 0, d.ComputedAt}} {
		if _, err = s.resolve(bad); err != ErrInput {
			t.Fatal("untrusted selection accepted", err)
		}
	}
	if _, err = s.resolve(SelectionReference{strings.Repeat("a", 64), c.SetID, d.ID, 0, d.ComputedAt}); err != ErrSelection {
		t.Fatal("forged token", err)
	}
	for i := 1; i < 32; i++ {
		now = now.Add(time.Second)
		if _, err = s.Publish([]routinggraph.Direction{d}, o, c); err != nil {
			t.Fatal(i, err)
		}
	}
	if _, err = s.Publish([]routinggraph.Direction{d}, o, c); err != nil || len(s.entries) != 32 {
		t.Fatal("bounded oldest eviction", err)
	}
	if _, err = s.resolve(ref); err != ErrSelection {
		t.Fatal("evicted reference remained valid", err)
	}
	now = now.Add(30 * time.Minute)
	if _, err := s.Inspect(token, 0); err != ErrSelection {
		t.Fatal("expired inspection", err)
	}
	if _, err = s.resolve(ref); err != ErrSelection || s.bytes != 0 || len(s.entries) != 0 {
		t.Fatal("expiry boundary", err)
	}
	// Isolate the byte budget independently from set count and path limits.
	s.bytes = 8 << 20
	if _, err = s.Publish([]routinggraph.Direction{d}, o, c); err != ErrSelection {
		t.Fatal("byte budget", err)
	}
	if _, err = s.Publish([]routinggraph.Direction{other}, o, c); err != ErrInput {
		t.Fatal("altered native response", err)
	}
}
