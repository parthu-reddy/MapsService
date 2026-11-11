package terrain

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"io"
	"math"
	"os"
	"regexp"
	"unicode/utf8"
)

// RasterManifest describes an explicitly converted north-first point grid.
// It conveys no source admission, interpolation accuracy or publication grant.
type RasterManifest struct {
	Version   string   `json:"version"`
	SourceSHA string   `json:"original_source_sha256"`
	DataSHA   string   `json:"data_sha256"`
	Rows      int      `json:"rows"`
	Columns   int      `json:"columns"`
	West      float64  `json:"west_sample_longitude"`
	North     float64  `json:"north_sample_latitude"`
	Step      float64  `json:"sample_step_degrees"`
	Metadata  Metadata `json:"metadata"`
}

type Raster struct {
	root *os.Root
	file *os.File
	info os.FileInfo
	m    RasterManifest
	meta Metadata
	data []byte
}

var hashPattern = regexp.MustCompile(`^[a-f0-9]{64}$`)

func unique(raw []byte) bool {
	d := json.NewDecoder(bytes.NewReader(raw))
	d.UseNumber()
	var walk func(int) bool
	walk = func(depth int) bool {
		if depth > 4 {
			return false
		}
		t, e := d.Token()
		if e != nil || t == nil {
			return false
		}
		if delim, ok := t.(json.Delim); ok {
			if delim != '{' {
				return false
			}
			seen := map[string]bool{}
			for d.More() {
				k, e := d.Token()
				s, ok := k.(string)
				if e != nil || !ok || seen[s] || !walk(depth+1) {
					return false
				}
				seen[s] = true
			}
			_, e = d.Token()
			return e == nil
		}
		return true
	}
	if !walk(0) {
		return false
	}
	_, e := d.Token()
	return e == io.EOF
}

// OpenRaster verifies the complete explicit grid bytes once, without loading
// them into memory. The serving owner must keep this source immutable while in
// use. Native COG conversion belongs to source engineering, not the HTTP path.
func OpenRaster(ctx context.Context, root *os.Root, raw []byte, expected string) (*Raster, error) {
	if root == nil || ctx == nil || len(raw) < 1 || len(raw) > 65536 || !utf8.Valid(raw) || !hashPattern.MatchString(expected) || !unique(raw) {
		return nil, ErrInput
	}
	h := sha256.Sum256(raw)
	if hex.EncodeToString(h[:]) != expected {
		return nil, ErrInput
	}
	var m RasterManifest
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(&m) != nil || m.Version != "wgs84-north-first-f32le-v1" || !hashPattern.MatchString(m.SourceSHA) || !hashPattern.MatchString(m.DataSHA) || m.Rows < 2 || m.Columns < 2 || m.Rows > 4096 || m.Columns > 4096 || int64(m.Rows)*int64(m.Columns)*4 > 64<<20 || !finite(m.West) || !finite(m.North) || !finite(m.Step) || m.Step <= 0 || m.Step > 1 || m.West < -180 || m.West+float64(m.Columns-1)*m.Step > 180 || m.North > 90 || m.North-float64(m.Rows-1)*m.Step < -90 || m.Metadata.Release != "" {
		return nil, ErrInput
	}
	m.Metadata.Release = "sha256:" + expected
	if !valid(m.Metadata) {
		return nil, ErrInput
	}
	info, e := root.Lstat("raster.f32")
	if e != nil || !info.Mode().IsRegular() || info.Size() != int64(m.Rows)*int64(m.Columns)*4 {
		return nil, ErrUnavailable
	}
	f, e := root.Open("raster.f32")
	if e != nil {
		return nil, ErrUnavailable
	}
	hash := sha256.New()
	// Small immutable grids avoid four file syscalls for every rendered pixel.
	// The same streaming hash verifies these bytes before they become readable.
	var cache bytes.Buffer
	var target io.Writer = hash
	if info.Size() <= 4<<20 {
		cache.Grow(int(info.Size()))
		target = io.MultiWriter(hash, &cache)
	}
	_, e = io.CopyBuffer(target, contextReader{ctx, f}, make([]byte, 65536))
	after, statErr := f.Stat()
	if e != nil || statErr != nil || !os.SameFile(info, after) || !info.ModTime().Equal(after.ModTime()) || hex.EncodeToString(hash.Sum(nil)) != m.DataSHA {
		f.Close()
		if ctx.Err() != nil {
			return nil, ErrCancelled
		}
		return nil, ErrUnavailable
	}
	return &Raster{root: root, file: f, info: info, m: m, meta: m.Metadata, data: cache.Bytes()}, nil
}

type contextReader struct {
	ctx context.Context
	r   io.Reader
}

func (r contextReader) Read(b []byte) (int, error) {
	if r.ctx.Err() != nil {
		return 0, ErrCancelled
	}
	return r.r.Read(b)
}

func (r *Raster) Close() error { return r.file.Close() }

func (r *Raster) Metadata() Metadata {
	current, e := r.file.Stat()
	path, pe := r.root.Lstat("raster.f32")
	if e != nil || pe != nil || !os.SameFile(r.info, current) || !os.SameFile(r.info, path) || !current.ModTime().Equal(r.info.ModTime()) || current.Size() != r.info.Size() || !path.Mode().IsRegular() {
		return Metadata{}
	}
	return r.meta
}

// CoveredTileBounds advertises only complete tiles whose one-pixel shading halo
// is inside this raster at the coarsest served zoom. The raw sample footprint
// is returned separately; clipping that halo to display bounds would lose data.
func (r *Raster) CoveredTileBounds(z int) (display, samples [4]float64, err error) {
	if r == nil || r.Metadata().Release == "" || z < 0 || z > r.meta.MaxZoom {
		return display, samples, ErrInput
	}
	samples = [4]float64{r.m.West, r.m.North - float64(r.m.Rows-1)*r.m.Step, r.m.West + float64(r.m.Columns-1)*r.m.Step, r.m.North}
	const limit = 85.0511287798066
	if samples[1] < -limit || samples[3] > limit {
		return display, samples, ErrInput
	}
	n := math.Exp2(float64(z))
	merc := func(lat float64) float64 { return (1 - math.Asinh(math.Tan(lat*math.Pi/180))/math.Pi) / 2 }
	x0 := math.Ceil((samples[0]+180)/360*n + .5/Size)
	x1 := math.Floor((samples[2]+180)/360*n - 1 - .5/Size)
	y0 := math.Ceil(merc(samples[3])*n + .5/Size)
	y1 := math.Floor(merc(samples[1])*n - 1 - .5/Size)
	if x0 > x1 || y0 > y1 {
		return display, samples, ErrUnavailable
	}
	latitude := func(y float64) float64 { return math.Atan(math.Sinh(math.Pi*(1-2*y/n))) * 180 / math.Pi }
	// Inset a submillimetre-scale angular margin to avoid requesting an adjacent
	// unsupported tile through floating-point floor rounding at exact edges.
	const epsilon = 1e-9
	display = [4]float64{x0/n*360 - 180 + epsilon, latitude(y1+1) + epsilon, (x1+1)/n*360 - 180 - epsilon, latitude(y0) - epsilon}
	return display, samples, nil
}

// SampleNearest reads one original grid cell for a surface profile. The two
// booleans distinguish a known value from a covered void and from no coverage.
// It never interpolates, fills a void, or grants source-use permission.
func (r *Raster) SampleNearest(ctx context.Context, lon, lat float64) (height float64, known, inside bool, err error) {
	if ctx.Err() != nil {
		return 0, false, false, ctx.Err()
	}
	if !finite(lon) || !finite(lat) {
		return 0, false, false, ErrInput
	}
	if r == nil || r.Metadata().Release == "" {
		return 0, false, false, ErrUnavailable
	}
	x, y := (lon-r.m.West)/r.m.Step, (r.m.North-lat)/r.m.Step
	if x < -1e-9 || y < -1e-9 || x > float64(r.m.Columns-1)+1e-9 || y > float64(r.m.Rows-1)+1e-9 {
		return 0, false, false, nil
	}
	x = math.Max(0, math.Min(float64(r.m.Columns-1), x))
	y = math.Max(0, math.Min(float64(r.m.Rows-1), y))
	var b [4]byte
	if _, err = r.readAt(b[:], int64(int(math.Round(y))*r.m.Columns+int(math.Round(x)))*4); err != nil {
		return 0, false, true, ErrUnavailable
	}
	height = float64(math.Float32frombits(binary.LittleEndian.Uint32(b[:])))
	if !finite(height) || height < -10000 || height > 10000 {
		return 0, false, true, nil
	}
	return height, true, true, nil
}

// Bilinear sampling never fills a void from adjacent heights. Exactly aligned
// samples use only nonzero-weight neighbours, including grid-edge samples.
func (r *Raster) Sample(ctx context.Context, lon, lat float64) (float64, bool, error) {
	if ctx.Err() != nil {
		return 0, false, ErrCancelled
	}
	if !finite(lon) || !finite(lat) {
		return 0, false, ErrInput
	}
	x, y := (lon-r.m.West)/r.m.Step, (r.m.North-lat)/r.m.Step
	if x < -1e-9 || y < -1e-9 || x > float64(r.m.Columns-1)+1e-9 || y > float64(r.m.Rows-1)+1e-9 {
		return 0, false, nil
	}
	x = math.Max(0, math.Min(float64(r.m.Columns-1), x))
	y = math.Max(0, math.Min(float64(r.m.Rows-1), y))
	x0, y0 := int(math.Floor(x)), int(math.Floor(y))
	x1, y1 := min(x0+1, r.m.Columns-1), min(y0+1, r.m.Rows-1)
	fx, fy := x-float64(x0), y-float64(y0)
	var result float64
	for _, s := range []struct {
		x, y   int
		weight float64
	}{{x0, y0, (1 - fx) * (1 - fy)}, {x1, y0, fx * (1 - fy)}, {x0, y1, (1 - fx) * fy}, {x1, y1, fx * fy}} {
		if s.weight == 0 {
			continue
		}
		var b [4]byte
		if _, e := r.readAt(b[:], int64(s.y*r.m.Columns+s.x)*4); e != nil {
			return 0, false, ErrUnavailable
		}
		v := float64(math.Float32frombits(binary.LittleEndian.Uint32(b[:])))
		if !finite(v) || v < -10000 || v > 10000 {
			return 0, false, nil
		}
		result += v * s.weight
	}
	return result, true, nil
}

// readAt preserves the exact verified f32 bytes; source readiness remains the
// descriptor/inode/mtime check in Metadata, also fenced by the HTTP renderer.
func (r *Raster) readAt(target []byte, offset int64) (int, error) {
	if len(r.data) > 0 {
		if offset < 0 || offset+int64(len(target)) > int64(len(r.data)) {
			return 0, io.EOF
		}
		return copy(target, r.data[int(offset):int(offset)+len(target)]), nil
	}
	return r.file.ReadAt(target, offset)
}
