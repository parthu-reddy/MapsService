// Package suggest builds and reads the type-ahead index: one immutable,
// SHA-256-pinned file of normalised name prefixes, made offline from an OSM
// extract and the Overture places (cmd/maps-suggest-build). It publishes nothing
// and serves no HTTP.
//
// # File format (suggest.idx, little-endian)
//
//	0   magic   8 bytes "MAPSUG04"
//	8   u32     rows, keys, blocks, tables
//	24  u64×11  absolute offsets, contiguous and in this order: rows, records,
//	            blocks, keys, postings, table directory, tables, Overture rows,
//	            words, places, end of file
//	112         first section
//
//	rows        24 bytes each: i32 lon×1e7, i32 lat×1e7, f32 importance, u32 zero,
//	            u64 offset into records. Row order is importance descending, then
//	            node < way < relation < Overture, then id ascending.
//	records     type byte 'N' 'W' 'R' and uvarint OSM id, or 'O' and the 16 bytes of an
//	            Overture id; string category; string secondary; uvarint label count; per
//	            label: string language ("" for name), string text; languages ascending;
//	            for 'O' also the strings street, city, state, postcode, website.
//	            A string is uvarint byte length + UTF-8.
//	blocks      16 bytes each, one per BlockKeys keys: u64 offset into keys,
//	            u64 index of the block's first posting
//	keys        distinct, byte-ascending, front-coded: uvarint bytes shared with the
//	            previous key (0 for the first of a block), string rest, uvarint postings
//	postings    u32 each, in key order, ascending in a key: row<<1 | 1 for a token suffix
//	directory   u64 offset into tables, one per table, prefixes byte-ascending
//	tables      string prefix; uvarint national count; uvarint cell count;
//	            u32 posting × national; (u32 cell, u32 cumulative end) × cells, cells
//	            ascending; u32 posting × last end
//	overture    u32 row, one per 'O' row, Overture ids ascending
//	words       every word of 3 to 32 letters a to z in a name, by its sound (near.go): u32 end × 26×32, one per
//	            first letter and length of the sound, counted from the end of these numbers; then per word the
//	            sound, whose length the group gives, and string word, "" where it is spelled as it sounds
//	places      u32 count; (u32 key, u32 cumulative end) × count, keys ascending; u32 row × last end, ascending in a
//	            key. key = small cell × 16 + group number (groups.json, from 1); small cell =
//	            floor((lat-5)/0.01)*3200 + floor((lon-67)/0.01). A home mapped several times is there once (places.go)
//
// A table exists for exactly the prefixes (cut at character boundaries) that
// match more than ScanLimit postings; any other prefix is scanned. It holds the
// best TopK distinct rows, by quality × weight without distance, nationally and
// per 0.5° cell: cell = floor((lat-5)/0.5)*64 + floor((lon-67)/0.5), each index
// capped to the last cell. A biased query reads the national list plus the 3×3 cells
// around the bias, because a national top list alone would hide local places.
package suggest

import (
	"errors"
	"sync"
)

const (
	FormatMagic   = "MAPSUG04"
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
	ID         string // osm:<node|way|relation>:<number> or overture:<uuid>
	Category   string // class:type
	Importance float64
	Lon, Lat   float64
	Names      map[string]string
	Context    []string
	Details    Details // of an Overture row only
}

// Details is what the card of an Overture place shows. An OSM place has none
// here, because the search engine answers for it.
type Details struct{ Street, City, State, Postcode, Website string }

func (d *Details) fields() [5]*string {
	return [5]*string{&d.Street, &d.City, &d.State, &d.Postcode, &d.Website}
}

// Identity names the files the rows were read from. Overture is empty in an
// index without Overture rows.
type Identity struct {
	Source   string `json:"source_sha256"`
	Overture string `json:"overture_sha256"`
}

type Manifest struct {
	Identity
	IndexRecipe  string  `json:"index_recipe_sha256"` // Recipe(); a reader refuses another one
	IndexSHA     string  `json:"index_sha256"`
	Bytes        int64   `json:"index_bytes"`
	RowsRead     int64   `json:"rows_read"`
	RowsSkipped  int64   `json:"rows_skipped"` // unnamed or outside India's bounds
	Rows         int64   `json:"rows"`         // after collapsing duplicates
	OvertureRows int64   `json:"overture_rows"`
	Keys         int64   `json:"keys"`
	Postings     int64   `json:"postings"`
	Tables       int64   `json:"tables"`
	Words        int64   `json:"words"` // that a misspelt word can be compared with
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
	Group     string     `json:"group"` // "" when no filter of the map shows it
	Match     string     `json:"match"` // MatchExact, or MatchNear when a word was typed otherwise
}

const (
	MatchExact = "exact"
	MatchNear  = "near"
)

// Place is one Overture place with everything the index holds about it.
type Place struct {
	Item
	Details
}

// PINLookup answers from the postal directory, which this package does not own.
type PINLookup func(code string) (lon, lat float64, secondary string, ok bool)

// Index is safe for concurrent use.
type Index struct {
	lock     sync.RWMutex // held by readers while they touch the mapping
	data     []byte       // the mapped index; nil once closed
	view     view
	manifest Manifest
	pins     []filePin
}
