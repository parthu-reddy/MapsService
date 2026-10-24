package routinggraph

import "math"

// canaryShape checks the full native polyline6, including the actual first and
// last coordinates. Similar distance on a distant snapped road is insufficient.
func canaryShape(s string, locations [2]Point) bool {
	if len(s) == 0 || len(s) > MetadataLimit {
		return false
	}
	offset := 0
	lat, lon := int64(0), int64(0)
	count := 0
	var first, last Point
	next := func() (int64, bool) {
		var n uint64
		var shift uint
		for {
			if offset >= len(s) || shift > 30 {
				return 0, false
			}
			ch := s[offset]
			offset++
			if ch < 63 || ch > 126 {
				return 0, false
			}
			v := uint64(ch - 63)
			n |= (v & 31) << shift
			if v < 32 {
				break
			}
			shift += 5
		}
		if n&1 != 0 {
			return ^int64(n >> 1), true
		}
		return int64(n >> 1), true
	}
	for offset < len(s) {
		a, ok := next()
		if !ok {
			return false
		}
		b, ok := next()
		if !ok {
			return false
		}
		lat += a
		lon += b
		last = Point{Lon: float64(lon) / 1e6, Lat: float64(lat) / 1e6}
		if math.Abs(last.Lat) > 90 || math.Abs(last.Lon) > 180 {
			return false
		}
		if count == 0 {
			first = last
		}
		count++
		if count > 1000 {
			return false
		}
	}
	near := func(a, b Point) bool { return math.Abs(a.Lat-b.Lat) <= 0.00005 && math.Abs(a.Lon-b.Lon) <= 0.00005 }
	return count >= 2 && near(first, locations[0]) && near(last, locations[1])
}
