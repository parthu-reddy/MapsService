package routinganalysis

import (
	"context"
	"errors"
	"math"
	"math/rand"
	"reflect"
	"runtime"
	"testing"
	"time"
)

func ref(v float64) *float64 { return &v }

// The independent oracle enumerates every occurrence permutation. It does not
// use the implementation's subset states, recurrence or predecessor choices.
func brute(costs [][]*float64, round bool) float64 {
	n := len(costs)
	remaining := []int{}
	end := n - 1
	if round {
		end = 0
	}
	for i := 1; i < n; i++ {
		if round || i != end {
			remaining = append(remaining, i)
		}
	}
	best := math.Inf(1)
	var visit func(int, []int, float64)
	visit = func(last int, left []int, value float64) {
		if len(left) == 0 {
			if costs[last][end] != nil {
				best = math.Min(best, value+*costs[last][end])
			}
			return
		}
		for i, j := range left {
			if costs[last][j] != nil {
				next := append([]int(nil), left[:i]...)
				next = append(next, left[i+1:]...)
				visit(j, next, value+*costs[last][j])
			}
		}
	}
	visit(0, remaining, 0)
	return best
}
func TestStopOrderIndependentPermutationOracle(t *testing.T) {
	rng := rand.New(rand.NewSource(903))
	for n := 2; n <= 8; n++ {
		for trial := 0; trial < 8; trial++ {
			costs := make([][]*float64, n)
			for i := range costs {
				costs[i] = make([]*float64, n)
				for j := range costs[i] {
					if i == j {
						costs[i][j] = ref(0)
					} else if rng.Intn(7) != 0 {
						costs[i][j] = ref(float64(1 + rng.Intn(40)))
					}
				}
			}
			for _, policy := range []string{"fixed_start_fixed_end", "fixed_start_roundtrip"} {
				round := policy == "fixed_start_roundtrip"
				want := brute(costs, round)
				order, e := Order(context.Background(), costs, policy)
				if math.IsInf(want, 1) {
					if !errors.Is(e, ErrNoOrder) {
						t.Fatal("unreachable", order, e)
					}
					continue
				}
				if e != nil {
					t.Fatal(e)
				}
				seen := map[int]int{}
				value := 0.0
				for i, j := range order {
					seen[j]++
					if i > 0 {
						if costs[order[i-1]][j] == nil {
							t.Fatal("null traversal")
						}
						value += *costs[order[i-1]][j]
					}
				}
				if order[0] != 0 || value != want || !round && order[len(order)-1] != n-1 || round && order[len(order)-1] != 0 {
					t.Fatal("oracle", policy, order, value, want)
				}
				for i := 0; i < n; i++ {
					count := 1
					if round && i == 0 {
						count = 2
					}
					if seen[i] != count {
						t.Fatal("lost stop occurrence")
					}
				}
			}
		}
	}
}
func TestStopOrderZeroCostDuplicateOccurrenceOracle(t *testing.T) {
	// Occurrences 0 and 2 have the same location but remain separate stops.
	values := [][]float64{{0, 3, 0, 5}, {2, 0, 2, 4}, {0, 3, 0, 5}, {6, 4, 6, 0}}
	costs := make([][]*float64, len(values))
	for i, row := range values {
		for _, value := range row {
			costs[i] = append(costs[i], ref(value))
		}
	}
	for _, policy := range []string{"fixed_start_fixed_end", "fixed_start_roundtrip"} {
		round := policy == "fixed_start_roundtrip"
		order, err := Order(context.Background(), costs, policy)
		if err != nil {
			t.Fatal(err)
		}
		seen := map[int]int{}
		total := 0.0
		for i, stop := range order {
			seen[stop]++
			if i > 0 {
				total += *costs[order[i-1]][stop]
			}
		}
		if total != brute(costs, round) || order[0] != 0 || (!round && order[len(order)-1] != 3) || (round && order[len(order)-1] != 0) {
			t.Fatal("duplicate-stop optimum/endpoints", policy, order, total)
		}
		for i := range values {
			want := 1
			if round && i == 0 {
				want = 2
			}
			if seen[i] != want {
				t.Fatal("duplicate occurrence lost", policy, order)
			}
		}
	}
}

func TestStopOrderLimitsAndCancellation(t *testing.T) {
	for _, n := range []int{0, 1, 10, 11} {
		costs := make([][]*float64, n)
		for i := range costs {
			costs[i] = make([]*float64, n)
			for j := range costs[i] {
				costs[i][j] = ref(float64((i - j) * (i - j)))
			}
		}
		order, e := Order(context.Background(), costs, "fixed_start_fixed_end")
		if n == 10 {
			if e != nil || len(order) != 10 {
				t.Fatal(order, e)
			}
		} else if !errors.Is(e, ErrInput) {
			t.Fatal("limit", n, e)
		}
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, e := Order(ctx, [][]*float64{{ref(0), ref(1)}, {ref(1), ref(0)}}, "fixed_start_fixed_end"); !errors.Is(e, context.Canceled) {
		t.Fatal(e)
	}
}
func testGrid(t *testing.T, void bool) *Grid {
	t.Helper()
	values := []*float64{ref(10), ref(20), ref(30), ref(40), ref(50), ref(60)}
	if void {
		values[1] = nil
	}
	g, e := NewSyntheticGrid(DEMMetadata{Source: "owned-reference-raster", Date: "2026-10-22", Resolution: 10, Datum: "synthetic_known_vertical_reference", Synthetic: true}, 0, 0, .001, 2, 3, values)
	if e != nil {
		t.Fatal(e)
	}
	*values[0] = 999
	return g
}
func TestElevationReferenceAlignmentUnitsDirectionReleaseAndVoids(t *testing.T) {
	q := ElevationRequest{Geometry: []Position{{0, 0}, {.002, 0}}, Spacing: 111.1950802335329, Unit: "m", Interpolation: "none", Graph: "retained-graph"}
	g := testGrid(t, false)
	p, e := g.Profile(context.Background(), q)
	if e != nil {
		t.Fatal(e)
	}
	if len(p.Samples) != 3 || math.Abs(p.Length-222.3901604670658) > 1e-8 || *p.Samples[0].Elevation != 10 || *p.Samples[1].Elevation != 20 || *p.Samples[2].Elevation != 30 || *p.Ascent != 20 || *p.Descent != 0 || p.Samples[0].Chainage != 0 || p.Samples[2].Position != q.Geometry[1] {
		t.Fatal(p)
	}
	q.Unit = "ft"
	feet, e := g.Profile(context.Background(), q)
	if e != nil || math.Abs(*feet.Samples[0].Elevation-32.8083989501312) > 1e-10 || feet.ID == p.ID {
		t.Fatal(feet, e)
	}
	q.Unit = "m"
	q.Geometry = []Position{{.002, 0}, {0, 0}}
	reverse, e := g.Profile(context.Background(), q)
	if e != nil || *reverse.Ascent != 0 || *reverse.Descent != 20 || reverse.ID == p.ID {
		t.Fatal(reverse, e)
	}
	for i, s := range p.Samples {
		if !reflect.DeepEqual(s.Elevation, reverse.Samples[2-i].Elevation) {
			t.Fatal("reverse", p, reverse)
		}
	}
	void, e := testGrid(t, true).Profile(context.Background(), q)
	if e != nil || void.Samples[1].Elevation != nil || void.Samples[1].Status != "no_data" || void.Ascent != nil || void.Descent != nil || void.DEM.Release == p.DEM.Release {
		t.Fatal(void, e)
	}
	q.Geometry = []Position{{-.001, 0}, {.001, 0}}
	outside, e := g.Profile(context.Background(), q)
	if e != nil || outside.Samples[0].Status != "outside_dem" || outside.Samples[0].Elevation != nil {
		t.Fatal(outside, e)
	}
	q.Interpolation = "linear"
	if _, e = g.Profile(context.Background(), q); !errors.Is(e, ErrInput) {
		t.Fatal("unsupported interpolation")
	}
	if _, e = (*Grid)(nil).Profile(context.Background(), ElevationRequest{Geometry: []Position{{0, 0}, {.001, 0}}, Spacing: 10, Unit: "m", Interpolation: "none"}); !errors.Is(e, ErrDEM) {
		t.Fatal(e)
	}
}

type elevationCancelProgress struct {
	context.Context
	calls  int
	cancel context.CancelFunc
}

func (c *elevationCancelProgress) Err() error {
	c.calls++
	if c.calls >= 16 {
		c.cancel()
	}
	return c.Context.Err()
}

func TestElevationBoundsCancellationAndImmutableInputs(t *testing.T) {
	g := testGrid(t, false)
	q := ElevationRequest{Geometry: []Position{{0, 0}, {49989.9 / 111195.0802335329, 0}}, Spacing: 10, Unit: "m", Interpolation: "none"}
	var before, after runtime.MemStats
	runtime.ReadMemStats(&before)
	started := time.Now()
	if p, e := g.Profile(context.Background(), q); e != nil || len(p.Samples) != 5000 {
		t.Fatal(len(p.Samples), e)
	}
	runtime.ReadMemStats(&after)
	if after.TotalAlloc-before.TotalAlloc > 8<<20 || time.Since(started) > 2*time.Second {
		t.Fatal("elevation request budget", after.TotalAlloc-before.TotalAlloc, time.Since(started))
	}
	progressContext, stopProgress := context.WithCancel(context.Background())
	defer stopProgress()
	progress := &elevationCancelProgress{Context: progressContext, cancel: stopProgress}
	if partial, e := g.Profile(progress, q); !errors.Is(e, context.Canceled) || partial.ID != "" || len(partial.Samples) != 0 || progress.calls != 16 {
		t.Fatal("cancelled partial profile escaped", e, len(partial.Samples), progress.calls)
	}
	t.Logf("5000sample model allocation=%d elapsed=%s; adopted8MiB/2s; controlledcontextcancelafter15samples returnszero partialprofile", after.TotalAlloc-before.TotalAlloc, time.Since(started))
	q.Geometry[1][0] = 50000.1 / 111195.0802335329
	if _, e := g.Profile(context.Background(), q); !errors.Is(e, ErrInput) {
		t.Fatal("sample overflow", e)
	}
	q.Geometry[1][0] = .001
	for _, spacing := range []float64{0, -1, 9.99, 10001, math.NaN(), math.Inf(1)} {
		bad := q
		bad.Spacing = spacing
		if _, e := g.Profile(context.Background(), bad); !errors.Is(e, ErrInput) {
			t.Fatal(spacing, e)
		}
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, e := g.Profile(ctx, q); !errors.Is(e, context.Canceled) {
		t.Fatal(e)
	}
	q.Geometry = make([]Position, 1001)
	if e := q.Validate(); !errors.Is(e, ErrInput) {
		t.Fatal("vertices")
	}
	q.Geometry = make([]Position, 1000)
	for i := range q.Geometry {
		q.Geometry[i] = Position{float64(i) / 1000000, 0}
	}
	if _, e := g.Profile(context.Background(), q); e != nil {
		t.Fatal("exactvertexlimit", e)
	}
	q.Spacing = 1000
	q.Geometry = []Position{{0, 0}, {99999.9 / 111195.0802335329, 0}}
	if _, e := g.Profile(context.Background(), q); e != nil {
		t.Fatal("nearinclusive100kmlimit", e)
	}
	q.Geometry[1][0] = 100000.1 / 111195.0802335329
	if _, e := g.Profile(context.Background(), q); !errors.Is(e, ErrInput) {
		t.Fatal("over100kmlimit", e)
	}
}
