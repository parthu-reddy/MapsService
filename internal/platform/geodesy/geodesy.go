// Package geodesy measures on the earth's surface. A point is longitude, latitude in degrees.
package geodesy

import (
	"math"
)

// EarthRadius is the mean radius in metres (IUGG R1).
const EarthRadius = 6371008.8

const radians = math.Pi / 180

// Metres is the length of the great circle between a and b.
func Metres(a, b [2]float64) float64 {
	x, y := (b[1]-a[1])*radians, (b[0]-a[0])*radians
	h := math.Sin(x/2)*math.Sin(x/2) + math.Cos(a[1]*radians)*math.Cos(b[1]*radians)*math.Sin(y/2)*math.Sin(y/2)
	return 2 * EarthRadius * math.Asin(math.Sqrt(min(1, max(0, h))))
}

// Valid says whether p is a place on the earth.
func Valid(p [2]float64) bool {
	return math.Abs(p[0]) <= 180 && math.Abs(p[1]) <= 90 // false for a number that is none
}
