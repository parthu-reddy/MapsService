// Package terrain encodes elevation-derived display tiles from a source sampler.
// Mounting this core requires separate source/admission and release authority.
package terrain

import (
	"bytes"
	"context"
	"errors"
	"image"
	"image/color"
	"image/png"
	"math"
	"time"
)

var ErrInput = errors.New("INVALID_TERRAIN_REQUEST")
var ErrUnavailable = errors.New("TERRAIN_COVERAGE_UNAVAILABLE")
var ErrCancelled = errors.New("TERRAIN_CANCELLED")

const Size = 256

type Metadata struct {
	Release          string  `json:"dem_release"`
	Source           string  `json:"source"`
	Date             string  `json:"source_date"`
	VerticalDatum    string  `json:"vertical_datum"`
	Attribution      string  `json:"attribution"`
	Model            string  `json:"height_model"`
	ResolutionMetres float64 `json:"resolution_m"`
	MaxZoom          int     `json:"native_maxzoom"`
	Synthetic        bool    `json:"synthetic"`
}

// Sample returns a height in metres at WGS84 longitude/latitude. A false result
// means unknown, not zero. Implementations must honor ctx and immutable release
// identity; raster/COG acquisition and admission are intentionally separate.
type Source interface {
	Metadata() Metadata
	Sample(ctx context.Context, lon, lat float64) (height float64, known bool, err error)
}

type Tile struct {
	PNG              []byte
	Metadata         Metadata
	Kind             string
	Encoding         string
	EncodingStepM    float64
	SourceAccuracy   string
	SourceSampleSize int
}

func finite(n float64) bool { return !math.IsNaN(n) && !math.IsInf(n, 0) }

// RGB implements the public Terrain-RGB encoding. The0.1m encoding increment
// describes byte quantization, never source accuracy or a surveyed road height.
func RGB(height float64) (color.NRGBA, error) {
	if !finite(height) || height < -10000 || height > 10000 {
		return color.NRGBA{}, ErrUnavailable
	}
	n := int(math.Round((height + 10000) * 10))
	return color.NRGBA{R: uint8(n >> 16), G: uint8(n >> 8), B: uint8(n), A: 255}, nil
}

// PixelPosition uses global pixel centers, including the one-pixel halo. Thus
// the right halo of a tile equals the left visible sample of its neighbour.
func PixelPosition(z, x, y, col, row int) (lon, lat float64, err error) {
	if z < 0 || z > 14 || x < 0 || y < 0 || x >= 1<<z || y >= 1<<z || col < -1 || col > Size || row < -1 || row > Size {
		return 0, 0, ErrInput
	}
	world := float64(Size * (int64(1) << z))
	px := float64(x*Size+col) + .5
	py := float64(y*Size+row) + .5
	// Longitude wraps continuously at the date line; latitude never wraps.
	px = math.Mod(px+world, world)
	if py < 0 || py > world {
		return 0, 0, ErrUnavailable
	}
	lon = px/world*360 - 180
	lat = math.Atan(math.Sinh(math.Pi*(1-2*py/world))) * 180 / math.Pi
	return lon, lat, nil
}

func valid(m Metadata) bool {
	if len(m.Release) != 71 || m.Release[:7] != "sha256:" || m.Source == "" || len(m.Source) > 200 || m.Date == "" || len(m.Date) > 40 || m.VerticalDatum == "" || len(m.VerticalDatum) > 120 || m.Attribution == "" || len(m.Attribution) > 2048 || !finite(m.ResolutionMetres) || m.ResolutionMetres < 1 || m.MaxZoom < 0 || m.MaxZoom > 14 || m.Model != "surface" && m.Model != "bare_earth" && m.Model != "synthetic" || m.Model == "synthetic" && !m.Synthetic {
		return false
	}
	for _, r := range m.Release[7:] {
		if !(r >= '0' && r <= '9' || r >= 'a' && r <= 'f') {
			return false
		}
	}
	return true
}

// Render returns no partial PNG if any sample is void/outside/invalid or the
// immutable source changes. It never interpolates across unknown heights.
// A source must be admitted by the serving host before this core is mounted.
func Render(ctx context.Context, source Source, release, kind string, z, x, y int) (Tile, error) {
	if source == nil || kind != "dem" && kind != "hillshade" {
		return Tile{}, ErrInput
	}
	m := source.Metadata()
	if !valid(m) || m.Release != release || z < 0 || z > m.MaxZoom || x < 0 || y < 0 || x >= 1<<z || y >= 1<<z {
		return Tile{}, ErrInput
	}
	if ctx.Err() != nil {
		return Tile{}, ErrCancelled
	}
	ctx, cancel := context.WithTimeout(ctx, 2*time.Second)
	defer cancel()
	halo := 0
	if kind == "hillshade" {
		halo = 1
	}
	width := Size + 2*halo
	heights := make([]float64, width*width)
	for row := -halo; row < Size+halo; row++ {
		if ctx.Err() != nil {
			return Tile{}, ErrCancelled
		}
		for col := -halo; col < Size+halo; col++ {
			lon, lat, e := PixelPosition(z, x, y, col, row)
			if e != nil {
				return Tile{}, ErrUnavailable
			}
			height, known, e := source.Sample(ctx, lon, lat)
			if e != nil || !known || !finite(height) || height < -10000 || height > 10000 {
				if ctx.Err() != nil {
					return Tile{}, ErrCancelled
				}
				return Tile{}, ErrUnavailable
			}
			heights[(row+halo)*width+col+halo] = height
		}
	}
	img := image.NewNRGBA(image.Rect(0, 0, Size, Size))
	// Fixed north-west light: azimuth315degrees, altitude45degrees.
	// Coordinates are east/north/up, with the north component opposite tile Y.
	const eastLight, northLight = -.5, .5
	upLight := math.Sqrt(.5)
	for row := 0; row < Size; row++ {
		if ctx.Err() != nil {
			return Tile{}, ErrCancelled
		}
		_, latitude, _ := PixelPosition(z, x, y, 0, row)
		metres := 2 * math.Pi * 6378137 * math.Cos(latitude*math.Pi/180) / float64(Size*(int64(1)<<z))
		for col := 0; col < Size; col++ {
			index := (row+halo)*width + col + halo
			var pixel color.NRGBA
			if kind == "dem" {
				pixel, _ = RGB(heights[index])
			} else {
				dx := (heights[index+1] - heights[index-1]) / (2 * metres)
				dy := (heights[index-width] - heights[index+width]) / (2 * metres)
				light := (-dx*eastLight - dy*northLight + upLight) / math.Sqrt(1+dx*dx+dy*dy)
				grey := uint8(math.Round(255 * math.Max(0, math.Min(1, light))))
				pixel = color.NRGBA{R: grey, G: grey, B: grey, A: 255}
			}
			img.SetNRGBA(col, row, pixel)
		}
	}
	if source.Metadata() != m {
		return Tile{}, ErrUnavailable
	}
	var b bytes.Buffer
	if e := png.Encode(&b, img); e != nil || b.Len() > 1<<20 {
		return Tile{}, ErrUnavailable
	}
	if ctx.Err() != nil {
		return Tile{}, ErrCancelled
	}
	step := 0.0
	if kind == "dem" {
		step = .1
	}
	return Tile{PNG: b.Bytes(), Metadata: m, Kind: kind, Encoding: map[string]string{"dem": "mapbox", "hillshade": "grayscale"}[kind], EncodingStepM: step, SourceAccuracy: "declared_source_resolution_and_datum_not_encoding_increment_or_road_deck_accuracy", SourceSampleSize: width * width}, nil
}
