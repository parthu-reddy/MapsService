package suggest

import (
	"bytes"
	"cmp"
	"context"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"fmt"
	"io"
	"mapsservice.local/maps/internal/platform/strictjson"
	"math"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
)

const (
	headerBytes = 112
	rowBytes    = 24
	blockBytes  = 16
	cellDegrees = 0.5
	originLon   = 67.0
	originLat   = 5.0
	lonCells    = 64
	latCells    = 66 // 5° to 38°
)

const (
	exact uint8 = iota
	start
	suffix
)

var qualities = [...]float64{exact: QualityExact, start: QualityStart, suffix: QualitySuffix}

const (
	kinds    = "NWRO" // in rank order
	overture = 3
)

var prefixes = [...]string{"osm:node:", "osm:way:", "osm:relation:", "overture:"}

// ident is a public place id. An OSM number is in lo.
type ident struct {
	hi, lo uint64
	kind   uint8
}

func parseID(id string) (ident, bool) {
	for kind, prefix := range prefixes {
		rest, ok := strings.CutPrefix(id, prefix)
		if !ok {
			continue
		}
		out := ident{kind: uint8(kind)}
		if kind == overture {
			raw, e := hex.DecodeString(strings.ReplaceAll(rest, "-", ""))
			if e != nil || len(raw) != 16 {
				return ident{}, false
			}
			out.hi, out.lo = binary.BigEndian.Uint64(raw), binary.BigEndian.Uint64(raw[8:])
		} else {
			n, e := strconv.ParseInt(rest, 10, 64)
			if e != nil || n < 1 {
				return ident{}, false
			}
			out.lo = uint64(n)
		}
		// Only the one spelling is an id.
		return out, out.String() == id
	}
	return ident{}, false
}

func (a ident) String() string {
	if a.kind != overture {
		return prefixes[a.kind] + strconv.FormatUint(a.lo, 10)
	}
	return fmt.Sprintf("%s%08x-%04x-%04x-%04x-%012x", prefixes[overture], a.hi>>32, a.hi>>16&0xffff, a.hi&0xffff, a.lo>>48, a.lo&(1<<48-1))
}

func (a ident) compare(b ident) int {
	return cmp.Or(cmp.Compare(a.kind, b.kind), cmp.Compare(a.hi, b.hi), cmp.Compare(a.lo, b.lo))
}

func (a ident) append(b []byte) []byte {
	b = append(b, kinds[a.kind])
	if a.kind != overture {
		return binary.AppendUvarint(b, a.lo)
	}
	return binary.BigEndian.AppendUint64(binary.BigEndian.AppendUint64(b, a.hi), a.lo)
}

// ident reads what append wrote.
func (c *cursor) ident() ident {
	kind := c.take(1)
	if c.bad {
		return ident{}
	}
	out := ident{kind: uint8(strings.IndexByte(kinds, kind[0]))}
	switch {
	case int(out.kind) >= len(kinds):
		c.fail()
	case out.kind == overture:
		if raw := c.take(16); !c.bad {
			out.hi, out.lo = binary.BigEndian.Uint64(raw), binary.BigEndian.Uint64(raw[8:])
		}
	default:
		if out.lo = c.number(); out.lo > math.MaxInt64 {
			c.fail()
		}
	}
	return out
}

func score(quality uint8, importance float32) float64 {
	return qualities[quality] * (WeightFloor + float64(importance))
}

// rank is what orders two matches of equal score, apart from the row itself.
type rank struct {
	id    ident
	runes int // characters in the default label
}

func (a rank) compare(b rank) int {
	return cmp.Or(cmp.Compare(a.runes, b.runes), a.id.compare(b.id))
}

// gridIndex is the unclamped cell index along one axis, with the upper edge of
// the covered area belonging to the last cell.
func gridIndex(v, origin float64, cells int) int {
	i := int(math.Floor((v - origin) / cellDegrees))
	if v <= origin+float64(cells)*cellDegrees {
		i = min(i, cells-1)
	}
	return i
}

func cellOf(lon, lat float64) uint32 {
	return uint32(max(gridIndex(lat, originLat, latCells), 0)*lonCells + max(gridIndex(lon, originLon, lonCells), 0))
}

// cursor reads a byte slice that may be damaged: after the first short or
// malformed read it is bad and yields zero values.
type cursor struct {
	b   []byte
	bad bool
}

func (c *cursor) fail() { c.b, c.bad = nil, true }

func (c *cursor) take(n uint64) []byte {
	if n > uint64(len(c.b)) {
		c.fail()
		return nil
	}
	out := c.b[:n]
	c.b = c.b[n:]
	return out
}

func (c *cursor) number() uint64 {
	v, n := binary.Uvarint(c.b)
	if n <= 0 {
		c.fail()
		return 0
	}
	c.b = c.b[n:]
	return v
}

func (c *cursor) text() []byte { return c.take(c.number()) }

func appendText[T string | []byte](b []byte, s T) []byte {
	return append(binary.AppendUvarint(b, uint64(len(s))), s...)
}

const (
	manifestLimit = 64 << 10
	indexLimit    = 1 << 36
)

type filePin struct {
	path string
	info os.FileInfo
}

func unchanged(a, b os.FileInfo) bool {
	return b.Mode().IsRegular() && os.SameFile(a, b) && a.Size() == b.Size() && a.ModTime().Equal(b.ModTime())
}

type contextReader struct {
	ctx context.Context
	r   io.Reader
}

func (c contextReader) Read(p []byte) (int, error) {
	if e := c.ctx.Err(); e != nil {
		return 0, e
	}
	return c.r.Read(p)
}

// pin opens a canonical regular file, streams its hash into keep as well, and
// returns it still open with what it looked like.
func pin(ctx context.Context, name, want string, limit int64, keep io.Writer) (*os.File, os.FileInfo, error) {
	resolved, e := filepath.EvalSymlinks(name)
	if e != nil || resolved != name || !digestPattern.MatchString(want) {
		return nil, nil, ErrUnavailable
	}
	f, e := os.OpenFile(name, os.O_RDONLY|syscall.O_NOFOLLOW|syscall.O_NONBLOCK, 0)
	if e != nil {
		return nil, nil, ErrUnavailable
	}
	ok := false
	defer func() {
		if !ok {
			f.Close()
		}
	}()
	before, e := f.Stat()
	if e != nil || !before.Mode().IsRegular() || before.Size() < 1 || before.Size() > limit {
		return nil, nil, ErrUnavailable
	}
	h := sha256.New()
	if _, e = io.Copy(io.MultiWriter(h, keep), contextReader{ctx, io.LimitReader(f, before.Size()+1)}); e != nil {
		if ctx.Err() != nil {
			return nil, nil, ctx.Err()
		}
		return nil, nil, ErrUnavailable
	}
	after, e := f.Stat()
	current, ce := os.Lstat(name)
	if e != nil || ce != nil || !unchanged(before, after) || !unchanged(before, current) || hex.EncodeToString(h.Sum(nil)) != want {
		return nil, nil, ErrUnavailable
	}
	ok = true
	return f, before, nil
}

// view is the index's sections, cut from the mapping.
type view struct {
	rows, keys, tables                                  int
	records, blocks, coded, postings, directory, tabled []byte
	row, overture, words, places                        []byte
}

func sections(data []byte) (view, error) {
	var v view
	if len(data) < headerBytes || string(data[:8]) != FormatMagic {
		return v, ErrUnavailable
	}
	le := binary.LittleEndian
	var count [4]uint64
	for i := range count {
		count[i] = uint64(le.Uint32(data[8+4*i:]))
	}
	var at [11]uint64
	for i := range at {
		at[i] = le.Uint64(data[24+8*i:])
		if at[i] > uint64(len(data)) || i > 0 && at[i] < at[i-1] {
			return v, ErrUnavailable
		}
	}
	section := func(i int) []byte { return data[at[i]:at[i+1]] }
	rows, keys, blocks, tables := count[0], count[1], count[2], count[3]
	// Counts are 32-bit, so none of these products can overflow.
	if at[0] != headerBytes || at[10] != uint64(len(data)) || rows >= 1<<31 || at[1]-at[0] != rowBytes*rows || at[3]-at[2] != blockBytes*blocks ||
		blocks != (keys+BlockKeys-1)/BlockKeys || (at[5]-at[4])%4 != 0 || at[6]-at[5] != 8*tables || (at[8]-at[7])%4 != 0 || at[9]-at[8] < 4*wordEnds || at[10]-at[9] < 4 ||
		(at[10]-at[9])%4 != 0 || entryBytes*uint64(le.Uint32(data[at[9]:])) > at[10]-at[9]-4 {
		return v, ErrUnavailable
	}
	return view{rows: int(rows), keys: int(keys), tables: int(tables), row: section(0), records: section(1), blocks: section(2),
		coded: section(3), postings: section(4), directory: section(5), tabled: section(6), overture: section(7), words: section(8), places: section(9)}, nil
}

// Open verifies the pinned manifest and the index it pins, then maps the index.
func Open(ctx context.Context, c Config) (*Index, error) {
	if !filepath.IsAbs(c.Directory) || filepath.Clean(c.Directory) != c.Directory {
		return nil, ErrUnavailable
	}
	if root, e := filepath.EvalSymlinks(c.Directory); e != nil || root != c.Directory {
		return nil, ErrUnavailable
	}
	x := &Index{}
	var raw bytes.Buffer
	manifest := filepath.Join(c.Directory, ManifestFile)
	f, info, e := pin(ctx, manifest, c.ManifestSHA, manifestLimit, &raw)
	if e != nil {
		return nil, e
	}
	f.Close()
	x.pins = append(x.pins, filePin{manifest, info})
	if strictjson.Decode(raw.Bytes(), &x.manifest, strictjson.Rules{Bytes: manifestLimit, Depth: 8}) != nil {
		return nil, ErrUnavailable
	}
	m := x.manifest
	if m.IndexRecipe != Recipe() || m.Bytes < headerBytes || m.Bytes > indexLimit {
		return nil, ErrUnavailable
	}
	index := filepath.Join(c.Directory, IndexFile)
	f, info, e = pin(ctx, index, m.IndexSHA, m.Bytes, io.Discard)
	if e != nil {
		return nil, e
	}
	defer f.Close()
	if info.Size() != m.Bytes {
		return nil, ErrUnavailable
	}
	x.pins = append(x.pins, filePin{index, info})
	data, e := syscall.Mmap(int(f.Fd()), 0, int(m.Bytes), syscall.PROT_READ, syscall.MAP_SHARED)
	if e != nil {
		return nil, ErrUnavailable
	}
	x.data = data
	if x.view, e = sections(data); e != nil {
		x.Close()
		return nil, e
	}
	return x, nil
}

func (x *Index) Manifest() Manifest { return x.manifest }

// files must be called with the lock held.
func (x *Index) files() error {
	if x.data == nil {
		return ErrUnavailable
	}
	for _, p := range x.pins {
		now, e := os.Lstat(p.path)
		if e != nil || !unchanged(p.info, now) {
			return ErrUnavailable
		}
	}
	return nil
}

// Check reports whether the opened files are still the ones on disk.
func (x *Index) Check() error {
	if x == nil {
		return ErrUnavailable
	}
	x.lock.RLock()
	defer x.lock.RUnlock()
	return x.files()
}

func (x *Index) Close() {
	if x == nil {
		return
	}
	x.lock.Lock()
	defer x.lock.Unlock()
	if x.data != nil {
		syscall.Munmap(x.data)
		x.data, x.view = nil, view{}
	}
}
