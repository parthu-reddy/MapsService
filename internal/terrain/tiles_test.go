package terrain

import (
	"bytes"
	"context"
	"errors"
	"image/color"
	"image/png"
	"math"
	"strings"
	"testing"
)

type source struct {
	meta  Metadata
	read  func(float64, float64) (float64, bool, error)
	calls int
	drift bool
}

func (s *source) Metadata() Metadata {
	m := s.meta
	if s.drift && s.calls > 0 {
		m.Release = "sha256:" + strings.Repeat("b", 64)
	}
	return m
}
func (s *source) Sample(_ context.Context, lon, lat float64) (float64, bool, error) {
	s.calls++
	return s.read(lon, lat)
}
func fixture(height float64) *source {
	return &source{meta: Metadata{Release: "sha256:" + strings.Repeat("a", 64), Source: "independently authored fixture", Date: "2026-10-28", VerticalDatum: "owned test reference", Attribution: "Owned synthetic heights", Model: "synthetic", ResolutionMetres: 30, MaxZoom: 14, Synthetic: true}, read: func(float64, float64) (float64, bool, error) { return height, true, nil }}
}

func TestIndependentRGBLiteralsAndNoDataRefusal(t *testing.T) {
	for _, c := range []struct {
		h float64
		c color.NRGBA
	}{{-10000, color.NRGBA{0, 0, 0, 255}}, {-1, color.NRGBA{1, 134, 150, 255}}, {0, color.NRGBA{1, 134, 160, 255}}, {100, color.NRGBA{1, 138, 136, 255}}, {10000, color.NRGBA{3, 13, 64, 255}}} {
		got, e := RGB(c.h)
		if e != nil || got != c.c {
			t.Fatal("independent literal", c.h, got, e)
		}
		decoded := -10000 + float64(int(got.R)*65536+int(got.G)*256+int(got.B))/10
		if math.Abs(decoded-c.h) > .05 {
			t.Fatal("decode", decoded)
		}
	}
	for _, value := range []float64{-10000.1, 10000.1, math.NaN(), math.Inf(1)} {
		if _, e := RGB(value); !errors.Is(e, ErrUnavailable) {
			t.Fatal("void/outside wrapped into an elevation", value)
		}
	}
}

func TestGlobalPixelCentresAndAdjacentHaloContinuity(t *testing.T) {
	for _, at := range [][3]int{{1, 0, 0}, {8, 150, 100}, {14, 10000, 7000}} {
		z, x, y := at[0], at[1], at[2]
		a, b, e := PixelPosition(z, x, y, 256, 100)
		c, d, f := PixelPosition(z, x+1, y, 0, 100)
		if e != nil || f != nil || a != c || b != d {
			t.Fatal("east tile seam disagrees")
		}
		a, b, e = PixelPosition(z, x, y, 100, 256)
		c, d, f = PixelPosition(z, x, y+1, 100, 0)
		if e != nil || f != nil || a != c || b != d {
			t.Fatal("south tile seam disagrees")
		}
	}
	lon, lat, e := PixelPosition(0, 0, 0, 127, 127)
	if e != nil || math.Abs(lon+.703125) > 1e-12 || math.Abs(lat-.7031073524364867) > 1e-10 {
		t.Fatal("independent Mercator centre", lon, lat, e)
	}
	a, b, _ := PixelPosition(1, 1, 0, 256, 100)
	c, d, _ := PixelPosition(1, 0, 0, 0, 100)
	if a != c || b != d {
		t.Fatal("dateline halo")
	}
	if _, _, e := PixelPosition(15, 0, 0, 0, 0); !errors.Is(e, ErrInput) {
		t.Fatal("overzoom invented precision")
	}
	if _, _, e := PixelPosition(0, 0, 0, 0, -1); !errors.Is(e, ErrUnavailable) {
		t.Fatal("latitude wrapped")
	}
}

func TestRealHeightPNGAndHillshadePreserveSourceMetadata(t *testing.T) {
	s := fixture(100)
	for _, kind := range []string{"dem", "hillshade"} {
		got, e := Render(context.Background(), s, s.meta.Release, kind, 12, 2928, 1899)
		if e != nil || len(got.PNG) == 0 || got.Metadata != s.meta {
			t.Fatal(got, e)
		}
		img, e := png.Decode(bytes.NewReader(got.PNG))
		if e != nil || img.Bounds().Dx() != 256 || img.Bounds().Dy() != 256 {
			t.Fatal("PNG", e)
		}
		pixel := color.NRGBAModel.Convert(img.At(127, 127)).(color.NRGBA)
		if kind == "dem" {
			if pixel != (color.NRGBA{1, 138, 136, 255}) || got.Encoding != "mapbox" || got.EncodingStepM != .1 || got.SourceSampleSize != 65536 {
				t.Fatal("height tile encoding", got, pixel)
			}
		} else if pixel != (color.NRGBA{180, 180, 180, 255}) || got.EncodingStepM != 0 || got.SourceSampleSize != 66564 {
			t.Fatal("flat terrain normal independent45degree lighting", pixel)
		}
	}
	// A slope toward the north-west light differs from a flat recolour. Equal
	// opposite gradients must brighten/darken the same source-derived normal.
	centre, _, _ := PixelPosition(12, 2928, 1899, 127, 127)
	greys := []uint8{}
	for _, sign := range []float64{1, -1} {
		plane := fixture(0)
		plane.read = func(lon, lat float64) (float64, bool, error) { return sign * (lon - centre) * 100000, true, nil }
		got, e := Render(context.Background(), plane, plane.meta.Release, "hillshade", 12, 2928, 1899)
		if e != nil {
			t.Fatal(e)
		}
		img, _ := png.Decode(bytes.NewReader(got.PNG))
		greys = append(greys, color.NRGBAModel.Convert(img.At(127, 127)).(color.NRGBA).R)
	}
	if greys[0] <= 180 || greys[1] >= 180 {
		t.Fatal("hillshade not derived from actual gradient", greys)
	}
}

func TestVoidCancellationReleaseChangeAndOverzoomReturnNoPartialTile(t *testing.T) {
	for _, variant := range []string{"void", "outside", "nan", "source_error", "release_drift", "overzoom", "cancel"} {
		t.Run(variant, func(t *testing.T) {
			s := fixture(0)
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			z := 12
			switch variant {
			case "void":
				s.read = func(float64, float64) (float64, bool, error) { return 0, false, nil }
			case "outside":
				s.read = func(float64, float64) (float64, bool, error) { return -32768, true, nil }
			case "nan":
				s.read = func(float64, float64) (float64, bool, error) { return math.NaN(), true, nil }
			case "source_error":
				s.read = func(float64, float64) (float64, bool, error) {
					return 0, false, errors.New("PRIVATE-sample-coordinates")
				}
			case "release_drift":
				s.drift = true
			case "overzoom":
				z = 15
			case "cancel":
				s.read = func(float64, float64) (float64, bool, error) { cancel(); return 0, true, nil }
			}
			got, e := Render(ctx, s, s.meta.Release, "dem", z, 2928, 1899)
			if e == nil || len(got.PNG) != 0 || strings.Contains(e.Error(), "PRIVATE") {
				t.Fatal("unsafe partial tile or raw source text", e)
			}
		})
	}
}
