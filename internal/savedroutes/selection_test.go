package savedroutes

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/routinggraph"
)

func TestSharedSelectionEnvelopeAndContextBoundary(t *testing.T) {
	d, o, c := fixtureDirection(0, 2)
	other, _, _ := fixtureDirection(.002, 2)
	raw, err := encodeSelections([]routinggraph.Direction{d, other}, o, c)
	if err != nil {
		t.Fatal("encode accepted native set")
	}
	got, err := decodeSelections(raw, digest.Hex(raw), 1)
	c.Alternative = 1
	want, _ := Select(other, o, c)
	if err != nil || !bytes.Equal(got.JSON(), want.JSON()) {
		t.Fatal("shared alternative changed")
	}
	if _, err = decodeSelections(raw, strings.Repeat("0", 64), 1); !errors.Is(err, access.ErrUnavailable) {
		t.Fatal("staging corruption accepted")
	}
	var paths []json.RawMessage
	_ = json.Unmarshal(raw, &paths)
	paths[0], paths[1] = paths[1], paths[0]
	wrong, _ := json.Marshal(paths)
	if _, err = decodeSelections(wrong, digest.Hex(wrong), 0); !errors.Is(err, access.ErrUnavailable) {
		t.Fatal("staged alternative position changed")
	}
	for _, bad := range [][]byte{[]byte(`[]`), []byte(`[{}]`), bytes.Repeat([]byte(" "), stagedSetLimit+1)} {
		if _, err = decodeSelections(bad, digest.Hex(bad), 0); !errors.Is(err, access.ErrUnavailable) {
			t.Fatal("invalid staged envelope accepted")
		}
	}
	shared := NewSharedSelections(nil)
	if _, err = shared.Publish([]routinggraph.Direction{d}, o, c); err == nil {
		t.Fatal("contextless shared publication accepted")
	}
	if _, err = shared.Inspect(strings.Repeat("a", 64), 0); err == nil {
		t.Fatal("contextless shared lookup accepted")
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, err = shared.PublishContext(ctx, []routinggraph.Direction{d}, o, c); !errors.Is(err, context.Canceled) {
		t.Fatal("publisher cancellation lost")
	}
	if _, err = shared.InspectContext(ctx, strings.Repeat("a", 64), 0); !errors.Is(err, context.Canceled) {
		t.Fatal("reader cancellation lost")
	}
}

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

func TestRestoreNativeRoadBindingOnlyForTheExactDirectedWalk(t *testing.T) {
	direction, options, selection := fixtureDirection(0, 2)
	base, err := Select(direction, options, selection)
	if err != nil {
		t.Fatal(err)
	}
	edge := direction.EdgeWalks[0][0]
	from, to := 0, FractionScale
	if !edge.Forward {
		from, to = to, from
	}
	binding := fmt.Sprintf(`,"road_binding":{"catalog_sha256":"%s","spans":[{"edge_id":"%s","from_ppm":%d,"to_ppm":%d}]}}`, strings.Repeat("a", 64), edge.ID, from, to)
	withBinding := append(base.JSON()[:len(base.JSON())-1], binding...)
	if got, err := restore(withBinding); err != nil || !bytes.Equal(got.JSON(), withBinding) {
		t.Fatal("valid exact road binding was lost from canonical path")
	}
	for _, bad := range []string{
		strings.Replace(binding, edge.ID, "42", 1),
		strings.Replace(binding, strings.Repeat("a", 64), "bad-catalog", 1),
		strings.Replace(binding, fmt.Sprintf(`"from_ppm":%d,"to_ppm":%d`, from, to), fmt.Sprintf(`"from_ppm":%d,"to_ppm":%d`, to, from), 1),
	} {
		altered := append(base.JSON()[:len(base.JSON())-1], bad...)
		if _, err := restore(altered); err == nil {
			t.Error("incorrect catalog or directed walk restored")
		}
	}
}
