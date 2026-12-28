package suggest

import "testing"

func suggestOne(t testing.TB) func() {
	x, asked := open(t, Options{ScanLimit: 20}, fixture(t)...), 0
	queries := []string{"i", "indir", "koramang", "mg road", "korramangla", "st"}
	return func() {
		if _, err := x.Suggest(ctx, Query{Text: queries[asked%len(queries)], Bias: &[2]float64{77.6, 12.975}, Limit: 8}, nil); err != nil {
			t.Fatal(err)
		}
		asked++
	}
}

func BenchmarkSuggest(b *testing.B) {
	for ask := suggestOne(b); b.Loop(); {
		ask()
	}
}

// Unlike time, the number of allocations does not depend on the machine. The limit is about 15 % above today's.
func TestSuggestKeepsItsAllocations(t *testing.T) {
	if n := testing.AllocsPerRun(120, suggestOne(t)); n > 360 {
		t.Fatalf("%.0f allocations", n)
	}
}
