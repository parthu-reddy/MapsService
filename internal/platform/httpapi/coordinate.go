package httpapi

import "math"

type Coordinate struct {
	Longitude *float64 `json:"lon"`
	Latitude  *float64 `json:"lat"`
}

func (p Coordinate) Valid() bool {
	return p.Longitude != nil && p.Latitude != nil && !math.IsNaN(*p.Longitude) && !math.IsNaN(*p.Latitude) && !math.IsInf(*p.Longitude, 0) && !math.IsInf(*p.Latitude, 0) && *p.Longitude >= -180 && *p.Longitude <= 180 && *p.Latitude >= -90 && *p.Latitude <= 90
}
