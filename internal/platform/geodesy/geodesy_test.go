package geodesy

import (
	"math"
	"testing"
)

func TestMetres(t *testing.T) {
	quarter := math.Pi / 2 * EarthRadius
	for name, c := range map[string]struct {
		a, b [2]float64
		want float64
	}{
		"same point":                {[2]float64{77.59, 12.97}, [2]float64{77.59, 12.97}, 0},
		"equator to pole":           {[2]float64{10, 0}, [2]float64{10, 90}, quarter},
		"across the date line":      {[2]float64{179, 0}, [2]float64{-179, 0}, quarter / 45},
		"opposite side of earth":    {[2]float64{0, 0}, [2]float64{180, 0}, 2 * quarter},
		"over the pole at 60 north": {[2]float64{0, 60}, [2]float64{180, 60}, quarter * 2 / 3},
		"one degree of latitude":    {[2]float64{77, 12}, [2]float64{77, 13}, quarter / 90},
	} {
		if got, back := Metres(c.a, c.b), Metres(c.b, c.a); math.Abs(got-c.want) > 1e-3 || got != back {
			t.Errorf("%s: %f and back %f, want %f", name, got, back, c.want)
		}
	}
	if !math.IsNaN(Metres([2]float64{math.NaN(), 0}, [2]float64{})) {
		t.Error("a missing number became a distance")
	}
}

func TestValid(t *testing.T) {
	for _, p := range [][2]float64{{0, 0}, {180, 90}, {-180, -90}} {
		if !Valid(p) {
			t.Error(p)
		}
	}
	for _, p := range [][2]float64{{180.1, 0}, {0, 90.1}, {math.NaN(), 0}, {0, math.NaN()}, {math.Inf(1), 0}, {0, math.Inf(-1)}} {
		if Valid(p) {
			t.Error(p)
		}
	}
}
