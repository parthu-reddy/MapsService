package routinganalysis

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"math"

	"mapsservice.local/maps/internal/terrain"
)

var ErrDEM = errors.New("DEM_UNAVAILABLE")

type Position [2]float64
type DEMMetadata struct {
	Source     string  `json:"source"`
	Date       string  `json:"date"`
	Resolution float64 `json:"resolution_m"`
	Datum      string  `json:"vertical_datum"`
	Release    string  `json:"dem_release"`
	Synthetic  bool    `json:"synthetic"`
}

// Grid is immutable after construction. Actual rasters reuse OG16's loader and
// require a current source-use guard; constructing a grid grants no admission.
type Grid struct {
	meta              DEMMetadata
	west, south, step float64
	rows, cols        int
	values            []*float64
	raster            *terrain.Raster
	guard             func(context.Context) error
}

// NewRasterGrid binds a verified raster to its caller-owned source-use fence.
// The fence is checked before sampling and again before any result escapes.
func NewRasterGrid(raster *terrain.Raster, guard func(context.Context) error) (*Grid, error) {
	if raster == nil || guard == nil {
		return nil, ErrDEM
	}
	m := raster.Metadata()
	if m.Release == "" || m.Synthetic {
		return nil, ErrDEM
	}
	return &Grid{meta: DEMMetadata{Source: m.Source, Date: m.Date, Resolution: m.ResolutionMetres, Datum: m.VerticalDatum, Release: m.Release, Synthetic: false}, raster: raster, guard: guard}, nil
}

func NewSyntheticGrid(meta DEMMetadata, west, south, step float64, rows, cols int, values []*float64) (*Grid, error) {
	if !meta.Synthetic || meta.Source == "" || len(meta.Source) > 200 || meta.Date == "" || len(meta.Date) > 32 || meta.Datum == "" || len(meta.Datum) > 100 || !finite(meta.Resolution) || meta.Resolution < 1 || !valid(Position{west, south}) || !finite(step) || step <= 0 || step > 1 || rows < 2 || cols < 2 || rows > 256 || cols > 256 || len(values) != rows*cols || !valid(Position{west + step*float64(cols-1), south + step*float64(rows-1)}) {
		return nil, ErrInput
	}
	copyValues := make([]*float64, len(values))
	for i, v := range values {
		if v != nil {
			if !finite(*v) || *v < -12000 || *v > 10000 {
				return nil, ErrInput
			}
			x := *v
			copyValues[i] = &x
		}
	}
	meta.Release = ""
	raw, _ := json.Marshal([]any{"synthetic-dem-grid-v1", meta, west, south, step, rows, cols, copyValues})
	sum := sha256.Sum256(raw)
	meta.Release = "sha256:" + hex.EncodeToString(sum[:])
	return &Grid{meta: meta, west: west, south: south, step: step, rows: rows, cols: cols, values: copyValues}, nil
}
func (g *Grid) Metadata() DEMMetadata {
	if g == nil {
		return DEMMetadata{}
	}
	if g.raster != nil && g.raster.Metadata().Release != g.meta.Release {
		return DEMMetadata{}
	}
	return g.meta
}

type ElevationRequest struct {
	Geometry      []Position `json:"geometry"`
	Spacing       float64    `json:"spacing_m"`
	Unit          string     `json:"elevation_unit"`
	Interpolation string     `json:"interpolation"`
	Graph         string     `json:"graph_release"`
	DEMRelease    string     `json:"dem_release,omitempty"`
}
type ElevationSample struct {
	Position  Position `json:"position"`
	Chainage  float64  `json:"chainage_m"`
	Elevation *float64 `json:"elevation"`
	Status    string   `json:"status"`
}
type ElevationProfile struct {
	ID            string            `json:"id"`
	DEM           DEMMetadata       `json:"dem"`
	Graph         string            `json:"graph_release"`
	Samples       []ElevationSample `json:"samples"`
	Unit          string            `json:"elevation_unit"`
	Sampling      string            `json:"sampling"`
	Interpolation string            `json:"interpolation"`
	Length        float64           `json:"length_m"`
	Ascent        *float64          `json:"ascent"`
	Descent       *float64          `json:"descent"`
	Accuracy      string            `json:"accuracy"`
}

func finite(x float64) bool { return !math.IsNaN(x) && !math.IsInf(x, 0) }
func valid(p Position) bool {
	return finite(p[0]) && finite(p[1]) && math.Abs(p[0]) <= 180 && math.Abs(p[1]) <= 90
}
func distance(a, b Position) float64 {
	const rad = math.Pi / 180
	x, y := (b[1]-a[1])*rad, (b[0]-a[0])*rad
	h := math.Sin(x/2)*math.Sin(x/2) + math.Cos(a[1]*rad)*math.Cos(b[1]*rad)*math.Sin(y/2)*math.Sin(y/2)
	return 2 * 6371008.8 * math.Asin(math.Sqrt(math.Min(1, math.Max(0, h))))
}

// Great-circle interpolation handles longitude wrap without inventing a long
// chord across the world. Precision describes sampling, not surveyed road grade.
func interpolate(a, b Position, t float64) Position {
	if t <= 0 {
		return a
	}
	if t >= 1 {
		return b
	}
	const rad = math.Pi / 180
	d := distance(a, b) / 6371008.8
	x, y := math.Sin((1-t)*d)/math.Sin(d), math.Sin(t*d)/math.Sin(d)
	ax, ay, az := math.Cos(a[1]*rad)*math.Cos(a[0]*rad), math.Cos(a[1]*rad)*math.Sin(a[0]*rad), math.Sin(a[1]*rad)
	bx, by, bz := math.Cos(b[1]*rad)*math.Cos(b[0]*rad), math.Cos(b[1]*rad)*math.Sin(b[0]*rad), math.Sin(b[1]*rad)
	u, v, w := x*ax+y*bx, x*ay+y*by, x*az+y*bz
	return Position{math.Atan2(v, u) / rad, math.Atan2(w, math.Hypot(u, v)) / rad}
}

// Coalesce an endpoint within one micrometre of the preceding spacing tick.
// Floating point roundoff must not add a duplicate endpoint or a phantom limit
// violation. This numeric tolerance asserts no DEM measurement precision.
func sampleIntervals(length, spacing float64) int {
	return max(1, int(math.Ceil((length-1e-6)/spacing)))
}
func (q ElevationRequest) lengths() ([]float64, error) {
	if len(q.Geometry) < 2 || len(q.Geometry) > ElevationVertexLimit || !finite(q.Spacing) || q.Spacing < 10 || q.Spacing > 10000 || q.Unit != "m" && q.Unit != "ft" || q.Interpolation != "none" {
		return nil, ErrInput
	}
	lengths := make([]float64, len(q.Geometry))
	for i, p := range q.Geometry {
		if !valid(p) {
			return nil, ErrInput
		}
		if i > 0 {
			lengths[i] = lengths[i-1] + distance(q.Geometry[i-1], p)
		}
		if lengths[i] > ElevationLengthLimit {
			return nil, ErrInput
		}
	}
	end := lengths[len(lengths)-1]
	if end <= 0 || sampleIntervals(end, q.Spacing)+1 > ElevationSampleLimit {
		return nil, ErrInput
	}
	return lengths, nil
}
func (q ElevationRequest) Validate() error { _, e := q.lengths(); return e }
func (g *Grid) Profile(ctx context.Context, q ElevationRequest) (ElevationProfile, error) {
	lengths, e := q.lengths()
	if e != nil {
		return ElevationProfile{}, e
	}
	if g == nil {
		return ElevationProfile{}, ErrDEM
	}
	if g.raster != nil {
		if ctx.Err() != nil {
			return ElevationProfile{}, ctx.Err()
		}
		if g.Metadata().Release == "" || g.guard(ctx) != nil {
			return ElevationProfile{}, ErrDEM
		}
	}
	if q.DEMRelease != "" && q.DEMRelease != g.meta.Release || q.Spacing < g.meta.Resolution {
		return ElevationProfile{}, ErrInput
	}
	end := lengths[len(lengths)-1]
	out := ElevationProfile{DEM: g.meta, Graph: q.Graph, Unit: q.Unit, Sampling: "great_circle_chainage_endpoints_nearest_grid_cell", Interpolation: "none", Length: end, Accuracy: "DEM surface samples; no survey accuracy or bridge/tunnel road grade"}
	seg := 1
	missing := false
	ascent, descent := 0.0, 0.0
	intervals := sampleIntervals(end, q.Spacing)
	for i := 0; i <= intervals; i++ {
		if e = ctx.Err(); e != nil {
			return ElevationProfile{}, e
		}
		d := math.Min(float64(i)*q.Spacing, end)
		if i == intervals {
			d = end
		}
		for seg < len(lengths)-1 && lengths[seg] < d {
			seg++
		}
		for seg < len(lengths)-1 && lengths[seg] == lengths[seg-1] {
			seg++
		}
		p := q.Geometry[0]
		if lengths[seg] > lengths[seg-1] {
			p = interpolate(q.Geometry[seg-1], q.Geometry[seg], (d-lengths[seg-1])/(lengths[seg]-lengths[seg-1]))
		}
		if d == end {
			p = q.Geometry[len(q.Geometry)-1]
		}
		s := ElevationSample{Position: p, Chainage: d, Status: "outside_dem"}
		if g.raster != nil {
			v, known, inside, err := g.raster.SampleNearest(ctx, p[0], p[1])
			if err != nil {
				if ctx.Err() != nil {
					return ElevationProfile{}, ctx.Err()
				}
				return ElevationProfile{}, ErrDEM
			}
			if inside {
				s.Status = "no_data"
			}
			if known {
				if q.Unit == "ft" {
					v /= 0.3048
				}
				s.Elevation = &v
				s.Status = "sampled_nearest"
			}
		} else if x, y := (p[0]-g.west)/g.step, (p[1]-g.south)/g.step; x >= 0 && y >= 0 && x <= float64(g.cols-1) && y <= float64(g.rows-1) {
			s.Status = "no_data"
			v := g.values[int(math.Round(y))*g.cols+int(math.Round(x))]
			if v != nil {
				a := *v
				if q.Unit == "ft" {
					a /= 0.3048
				}
				s.Elevation = &a
				s.Status = "sampled_nearest"
			}
		}
		if s.Elevation == nil {
			missing = true
		} else if len(out.Samples) > 0 && out.Samples[len(out.Samples)-1].Elevation != nil {
			delta := *s.Elevation - *out.Samples[len(out.Samples)-1].Elevation
			if delta > 0 {
				ascent += delta
			} else {
				descent -= delta
			}
		}
		out.Samples = append(out.Samples, s)
	}
	if !missing {
		out.Ascent = &ascent
		out.Descent = &descent
	}
	if ctx.Err() != nil {
		return ElevationProfile{}, ctx.Err()
	}
	if g.raster != nil && (g.guard(ctx) != nil || g.Metadata().Release != g.meta.Release) {
		return ElevationProfile{}, ErrDEM
	}
	raw, _ := json.Marshal([]any{"elevation-profile-v1", q, out})
	sum := sha256.Sum256(raw)
	out.ID = "sha256:" + hex.EncodeToString(sum[:])
	return out, nil
}
