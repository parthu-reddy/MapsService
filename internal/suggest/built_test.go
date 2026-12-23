package suggest

import (
	"encoding/json"
	"os"
	"slices"
	"testing"
	"time"
)

// TestCorpusOnBuiltIndex scores the corpus on an index made by maps-suggest-build:
//
//	SUGGEST_INDEX=<index folder> go test -count=1 -v -run TestCorpusOnBuiltIndex ./internal/suggest
func TestCorpusOnBuiltIndex(t *testing.T) {
	dir := os.Getenv("SUGGEST_INDEX")
	if dir == "" {
		t.Skip("SUGGEST_INDEX names no built index")
	}
	var corpus struct {
		Threshold *float64
		Entries   []struct {
			Q        string
			Bias     [2]float64
			Expected []string `json:"expected_ids_in_top_k"`
			K        int
		}
	}
	raw, e := os.ReadFile("../../tests/fixtures/suggest/queries.json")
	if e != nil || json.Unmarshal(raw, &corpus) != nil || len(corpus.Entries) == 0 {
		t.Fatal("corpus", e)
	}
	x, e := Open(ctx, pinned(t, dir))
	if e != nil {
		t.Fatal(e)
	}
	defer x.Close()
	pins := func(code string) (float64, float64, string, bool) { return 77.6, 12.97, "", code == "560001" }
	passed, slowest := 0, time.Duration(0)
	for _, c := range corpus.Entries {
		began := time.Now()
		items, e := x.Suggest(ctx, Query{Text: c.Q, Bias: &c.Bias, Limit: MaxLimit, Languages: []string{"en"}}, pins)
		slowest = max(slowest, time.Since(began))
		at := slices.IndexFunc(items, func(i Item) bool { return slices.Contains(c.Expected, i.ID) })
		if e == nil && at >= 0 && at < c.K {
			passed++
			continue
		}
		t.Logf("missed %q: wanted in the first %d, found at %d (%v)", c.Q, c.K, at+1, e)
		for _, i := range items {
			t.Logf("    %s %s | %s | %s", i.ID, i.Label, i.Secondary, i.Category)
		}
	}
	rate := float64(passed) / float64(len(corpus.Entries))
	t.Logf("passed %d of %d (%.4f), slowest query %v, %+v", passed, len(corpus.Entries), rate, slowest, x.Manifest())
	if corpus.Threshold == nil {
		t.Error("the corpus has no threshold")
	} else if rate < *corpus.Threshold {
		t.Errorf("below the recorded threshold %.4f", *corpus.Threshold)
	}
}
