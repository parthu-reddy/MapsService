// Package suggest builds and reads the type-ahead index: one immutable,
// SHA-256-pinned file of normalised name prefixes, made offline from the
// restored Nominatim database. It publishes nothing and serves no HTTP.
//
// # File format (suggest.idx, little-endian)
//
//	0   magic   8 bytes "MAPSUG01"
//	8   u32     rows, keys, blocks, tables
//	24  u64×8   absolute offsets, contiguous and in this order: rows, records,
//	            blocks, keys, postings, table directory, tables, end of file
//	88          first section
//
//	rows        24 bytes each: i32 lon×1e7, i32 lat×1e7, f32 importance, u32 zero,
//	            u64 offset into records. Row order is importance descending, then
//	            node < way < relation, then OSM id ascending.
//	records     type byte 'N' 'W' 'R'; uvarint OSM id; string category; string secondary;
//	            uvarint label count; per label: string language ("" for name), string
//	            text; languages ascending. A string is uvarint byte length + UTF-8.
//	blocks      16 bytes each, one per BlockKeys keys: u64 offset into keys,
//	            u64 index of the block's first posting
//	keys        distinct, byte-ascending, front-coded: uvarint bytes shared with the
//	            previous key (0 for the first of a block), string rest, uvarint postings
//	postings    u32 each, in key order, ascending in a key: row<<1 | 1 for a token suffix
//	directory   u64 offset into tables, one per table, prefixes byte-ascending
//	tables      string prefix; uvarint national count; uvarint cell count;
//	            u32 posting × national; (u32 cell, u32 cumulative end) × cells, cells
//	            ascending; u32 posting × last end
//
// A table exists for exactly the prefixes (cut at character boundaries) that
// match more than ScanLimit postings; any other prefix is scanned. It holds the
// best TopK distinct rows, by quality × weight without distance, nationally and
// per 0.5° cell: cell = floor((lat-5)/0.5)*64 + floor((lon-67)/0.5), each index
// capped to the last cell. A biased query reads the national list plus the 3×3 cells
// around the bias, because a national top list alone would hide local places.
package suggest

import (
	"context"
	"errors"
)

const (
	FormatMagic   = "MAPSUG01"
	IndexFile     = "suggest.idx"
	ManifestFile  = "manifest.json"
	MaxQueryBytes = 64  // after normalisation
	MaxRawBytes   = 256 // as typed, before normalisation; also the longest indexed name
	MaxLimit      = 10
	TopK          = 16
	BlockKeys     = 16
	ScanLimit     = 32768

	// score = quality × (WeightFloor + importance) × 1/(1 + km/DecayKM).
	// Nominatim gives an ordinary POI an importance of 0.00001, so without the
	// floor a street 1,000 km away would outrank the POI beside the user.
	QualityExact  = 1.0
	QualityStart  = 0.5
	QualitySuffix = 0.25
	WeightFloor   = 0.05
	DecayKM       = 25.0
)

var (
	ErrUnavailable = errors.New("SUGGEST_UNAVAILABLE")
	ErrQuery       = errors.New("INVALID_SUGGEST_QUERY")
	ErrInvalid     = errors.New("INVALID_SUGGEST_BUILD")
)

// Row is one named place. Names holds raw OSM tags; only name, name:<language>,
// alt_name, old_name and short_name are searchable. Context is the short admin
// context, nearest first (locality, city, state).
type Row struct {
	OSMType    string // node, way, relation
	OSMID      int64
	Category   string // class:type
	Importance float64
	Lon, Lat   float64
	Names      map[string]string
	Context    []string
}

// Identity names the database the rows were read from.
type Identity struct {
	Source string `json:"source_sha256"`
	Recipe string `json:"recipe_sha256"`
	System string `json:"database_system_id"`
}

type Manifest struct {
	Identity
	IndexRecipe  string  `json:"index_recipe_sha256"` // Recipe(); a reader refuses another one
	IndexSHA     string  `json:"index_sha256"`
	Bytes        int64   `json:"index_bytes"`
	RowsRead     int64   `json:"rows_read"`
	RowsSkipped  int64   `json:"rows_skipped"` // unnamed or outside India's bounds
	Rows         int64   `json:"rows"`         // after collapsing duplicates
	Keys         int64   `json:"keys"`
	Postings     int64   `json:"postings"`
	Tables       int64   `json:"tables"`
	BuildSeconds float64 `json:"build_seconds"`
	PeakRSSBytes int64   `json:"peak_rss_bytes"`
}

// Options is for tests; zero values mean the package constants.
type Options struct{ ScanLimit int }

// Config pins the manifest; the manifest pins the index file.
type Config struct {
	Directory   string `json:"directory"`
	ManifestSHA string `json:"manifest_sha256"`
}

type Query struct {
	Text      string
	Bias      *[2]float64 // lon, lat
	Limit     int         // 1..MaxLimit
	Languages []string    // label preference, already validated (discovery.Languages)
}

type Item struct {
	Kind      string     `json:"kind"` // place, pin_code, coordinate
	ID        string     `json:"id"`
	Label     string     `json:"label"`
	Secondary string     `json:"secondary"`
	Category  string     `json:"category"`
	Point     [2]float64 `json:"point"`
}

// PINLookup answers from the postal directory, which this package does not own.
type PINLookup func(code string) (lon, lat float64, secondary string, ok bool)

// Index is safe for concurrent use.
type Index struct{}

// Normalize returns the searchable form of a name or query.
func Normalize(string) string { return "" }

// Recipe identifies everything that decides which key matches which query:
// format, normalisation (with its Unicode version), ranking constants.
func Recipe() string { return "" }

// Build reads every row once and writes IndexFile, then ManifestFile, into the
// existing directory out. It never overwrites, and a failed build leaves no manifest.
func Build(ctx context.Context, out string, id Identity, rows func(yield func(Row) error) error, o Options) (Manifest, error) {
	return Manifest{}, ErrInvalid
}

func Open(ctx context.Context, c Config) (*Index, error) { return nil, ErrUnavailable }

func (x *Index) Manifest() Manifest { return Manifest{} }

// Check reports whether the opened files are still the ones on disk.
func (x *Index) Check() error { return ErrUnavailable }

func (x *Index) Close() {}

func (x *Index) Suggest(ctx context.Context, q Query, pins PINLookup) ([]Item, error) {
	return nil, ErrUnavailable
}
