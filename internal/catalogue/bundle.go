// Package catalogue owns the unmounted platform catalogue domain. Bundle
// descriptors contain no storage locators, credentials or arbitrary style JSON.
package catalogue

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"math"
	"regexp"
	"strings"
	"time"
	"unicode"
	"unicode/utf8"
)

const MaxBundleBytes = 32768
const MaxSources = 16
const MaxLayers = 32
const MaxJobs = 32
const MaxReviews = 128
const MaxAttempts = 8

var (
	ErrInput    = errors.New("invalid catalogue input")
	ErrGate     = errors.New("catalogue admission required")
	ErrQuota    = errors.New("catalogue quota exceeded")
	ErrState    = errors.New("catalogue state conflict")
	token       = regexp.MustCompile(`^[a-z][a-z0-9_-]{0,63}$`)
	hashPattern = regexp.MustCompile(`^[0-9a-f]{64}$`)
	keyPattern  = regexp.MustCompile(`^[A-Za-z0-9_-]{16,128}$`)
	uuidPattern = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)
)

func digest(b []byte) string { s := sha256.Sum256(b); return hex.EncodeToString(s[:]) }

// Text fields are deliberately plain labels. Public URLs and attribution links
// need a separately reviewed URL policy; raw provider diagnostics never fit here.
func label(s string, max int) bool {
	if !utf8.ValidString(s) || len(s) == 0 || len(s) > max || strings.TrimSpace(s) != s {
		return false
	}
	for _, r := range s {
		if !unicode.IsLetter(r) && !unicode.IsDigit(r) && !unicode.IsMark(r) && !strings.ContainsRune(" .,-()©", r) {
			return false
		}
	}
	return true
}

type Source struct {
	ID          string `json:"id"`
	Release     string `json:"release"`
	DataDate    string `json:"data_date"`
	Licence     string `json:"licence"`
	Attribution string `json:"attribution"`
	Visibility  string `json:"visibility"`
	Synthetic   bool   `json:"synthetic"`
}

// Bounds rejects surplus coordinates instead of encoding/json's array truncation.
type Bounds [4]float64

func (b *Bounds) UnmarshalJSON(raw []byte) error {
	var values []float64
	if json.Unmarshal(raw, &values) != nil || len(values) != 4 {
		return ErrInput
	}
	copy(b[:], values)
	return nil
}

type Layer struct {
	ID           string `json:"id"`
	Source       string `json:"source"`
	SourceLayer  string `json:"source_layer"`
	Kind         string `json:"kind"`
	MinZoom      int    `json:"min_zoom"`
	MaxZoom      int    `json:"max_zoom"`
	Bounds       Bounds `json:"bounds"`
	SchemaSHA256 string `json:"schema_sha256"`
}
type Style struct {
	SHA256           string   `json:"sha256"`
	Sources          []string `json:"sources"`
	GlyphsSHA256     string   `json:"glyphs_sha256"`
	SpriteJSONSHA256 string   `json:"sprite_json_sha256"`
	SpritePNGSHA256  string   `json:"sprite_png_sha256"`
}
type Bundle struct {
	Version int      `json:"version"`
	Sources []Source `json:"sources"`
	Layers  []Layer  `json:"layers"`
	Style   Style    `json:"style"`
}

// Decode rejects unknown/duplicate keys and surplus values before binding a
// typed bundle. Duplicate fields cannot acquire different reviewer semantics.
func Decode(raw []byte) (Bundle, error) {
	var b Bundle
	if len(raw) > MaxBundleBytes || !utf8.Valid(raw) {
		return b, ErrInput
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	d.UseNumber()
	var walk func() error
	walk = func() error {
		t, e := d.Token()
		if e != nil {
			return ErrInput
		}
		switch t {
		case json.Delim('{'):
			seen := map[string]bool{}
			for d.More() {
				k, e := d.Token()
				s, ok := k.(string)
				if e != nil || !ok || seen[s] {
					return ErrInput
				}
				seen[s] = true
				if e = walk(); e != nil {
					return e
				}
			}
			_, e = d.Token()
			return e
		case json.Delim('['):
			for d.More() {
				if e := walk(); e != nil {
					return e
				}
			}
			_, e = d.Token()
			return e
		}
		return nil
	}
	// Encoding length bounds allocations; a separate token depth ceiling avoids
	// adversarial nesting even though the final typed shape is shallow.
	if depth(raw) > 8 || walk() != nil {
		return b, ErrInput
	}
	if _, e := d.Token(); e != io.EOF {
		return b, ErrInput
	}
	d = json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(&b) != nil || b.Validate() != nil {
		return Bundle{}, ErrInput
	}
	return b, nil
}
func depth(raw []byte) int {
	d, max := 0, 0
	quoted, escaped := false, false
	for _, c := range raw {
		if quoted {
			if escaped {
				escaped = false
			} else if c == '\\' {
				escaped = true
			} else if c == '"' {
				quoted = false
			}
			continue
		}
		if c == '"' {
			quoted = true
		} else if c == '{' || c == '[' {
			d++
			if d > max {
				max = d
			}
		} else if c == '}' || c == ']' {
			d--
		}
	}
	return max
}
func (b Bundle) Validate() error {
	if b.Version != 1 || len(b.Sources) < 1 || len(b.Sources) > MaxSources || len(b.Layers) < 1 || len(b.Layers) > MaxLayers {
		return ErrInput
	}
	sources := map[string]bool{}
	for _, s := range b.Sources {
		date, e := time.Parse("2006-01-02", s.DataDate)
		if !token.MatchString(s.ID) || sources[s.ID] || !token.MatchString(s.Release) || e != nil || date.Format("2006-01-02") != s.DataDate || !label(s.Licence, 80) || !label(s.Attribution, 256) || (s.Visibility != "public" && s.Visibility != "private") {
			return ErrInput
		}
		sources[s.ID] = true
	}
	layers := map[string]bool{}
	used := map[string]bool{}
	for _, l := range b.Layers {
		if !token.MatchString(l.ID) || layers[l.ID] || !sources[l.Source] || !token.MatchString(l.SourceLayer) || (l.Kind != "vector" && l.Kind != "raster") || l.MinZoom < 0 || l.MaxZoom > 22 || l.MinZoom > l.MaxZoom || !hashPattern.MatchString(l.SchemaSHA256) {
			return ErrInput
		}
		for _, v := range l.Bounds {
			if math.IsNaN(v) || math.IsInf(v, 0) {
				return ErrInput
			}
		}
		if l.Bounds[0] < -180 || l.Bounds[2] > 180 || l.Bounds[1] < -90 || l.Bounds[3] > 90 || l.Bounds[0] >= l.Bounds[2] || l.Bounds[1] >= l.Bounds[3] {
			return ErrInput
		}
		layers[l.ID] = true
		used[l.Source] = true
	}
	if len(used) != len(sources) || len(b.Style.Sources) != len(sources) {
		return ErrInput
	}
	seen := map[string]bool{}
	for _, s := range b.Style.Sources {
		if !sources[s] || seen[s] {
			return ErrInput
		}
		seen[s] = true
	}
	for _, h := range []string{b.Style.SHA256, b.Style.GlyphsSHA256, b.Style.SpriteJSONSHA256, b.Style.SpritePNGSHA256} {
		if !hashPattern.MatchString(h) {
			return ErrInput
		}
	}
	raw, e := json.Marshal(b)
	if e != nil || len(raw) > MaxBundleBytes {
		return ErrInput
	}
	return nil
}
func (b Bundle) public() bool {
	for _, s := range b.Sources {
		if s.Visibility != "public" {
			return false
		}
	}
	return true
}
func canonical(b Bundle) ([]byte, error) {
	if b.Validate() != nil {
		return nil, ErrInput
	}
	return json.Marshal(b)
}
