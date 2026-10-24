package metadata

import (
	"encoding/json"
	"strings"
	"testing"
	"time"
)

func TestEnrichmentIndependentBudgets(t *testing.T) {
	for _, n := range []int{19, 20, 21} {
		e := NewEnrichment(time.Now())
		ok := true
		for i := 0; i < n; i++ {
			ok = e.Append(Projection{ID: "record", Revision: 1, DocumentJSON: `{"closed":true}`, Matches: []Match{}})
		}
		if len(e.Items) != min(n, 20) || ok != (n <= 20) {
			t.Fatal(n, e)
		}
	}
	for _, n := range []int{255, 256, 257} {
		e := NewEnrichment(time.Now())
		if e.Append(Projection{Matches: make([]Match, n)}) != (n <= 256) {
			t.Fatal(n)
		}
	}
	// Calculate the wire boundary with every other bound held valid.
	e := NewEnrichment(time.Date(2026, 10, 21, 0, 0, 0, 0, time.UTC))
	p := Projection{ID: "r", Revision: 1, Matches: []Match{}, DocumentJSON: ""}
	sample := e
	sample.Items = []Projection{p}
	raw, _ := json.Marshal(sample)
	room := EnrichmentBytes - 512 - len(raw)
	for _, delta := range []int{-1, 0, 1} {
		v := e
		q := p
		q.DocumentJSON = strings.Repeat("x", room+delta)
		if v.Append(q) != (delta <= 0) {
			t.Fatal("bytes", delta)
		}
	}
}
