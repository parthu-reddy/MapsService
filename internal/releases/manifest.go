// Package releases owns unmounted compatible release sets. Artifact admission is
// an operator boundary; source adapters, serving pools and product mounting are separate.
package releases

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"regexp"
	"sort"
	"time"
	"unicode/utf8"
)

const MaxManifestBytes = 32768
const MaxPayloadBytes = 1048576
const MaxSourceSkewSeconds = 604800 // engineering ceiling, never an implicit policy

var (
	ErrInput         = errors.New("invalid release input")
	ErrCompatibility = errors.New("incompatible release set")
	ErrGate          = errors.New("release admission required")
	ErrQuota         = errors.New("release quota exceeded")
	token            = regexp.MustCompile(`^[a-z][a-z0-9_-]{0,63}$`)
	hashPattern      = regexp.MustCompile(`^[0-9a-f]{64}$`)
	keyPattern       = regexp.MustCompile(`^[A-Za-z0-9_-]{16,128}$`)
)

// Each edge is mandatory and exact. Required empty metadata/control snapshots
// are explicit artifacts, never a silent omission after a graph change.
var dependencies = map[string][]string{
	"coverage_source": {}, "postal_source": {}, "map_source": {}, "search_source": {},
	"coverage": {"coverage_source"}, "postal": {"postal_source", "coverage"},
	"adjacency": {"postal", "coverage"}, "tile_schema": {},
	"tiles": {"map_source", "tile_schema", "coverage"}, "glyphs": {},
	"sprite_json": {"sprite_png"}, "sprite_png": {},
	"style":    {"tiles", "tile_schema", "glyphs", "sprite_json", "sprite_png"},
	"profiles": {}, "graph": {"map_source", "profiles", "coverage"},
	"templates": {}, "metadata": {"templates"},
	"bindings": {"graph", "profiles", "metadata"},
	"controls": {"graph", "profiles", "bindings"},
	"search":   {"search_source", "coverage"}, "poi": {"search_source", "coverage"},
}

// SHA256 identifies the descriptor; that immutable descriptor pins payload bytes.
type Ref struct {
	Release string `json:"release"`
	SHA256  string `json:"sha256"`
}
type Artifact struct {
	Version       int            `json:"version"`
	Kind          string         `json:"kind"`
	Release       string         `json:"release"`
	PayloadSHA256 string         `json:"payload_sha256"`
	SourceTime    string         `json:"source_time,omitempty"`
	Requires      map[string]Ref `json:"requires"`
}
type Manifest struct {
	Version              int            `json:"version"`
	Name                 string         `json:"name"`
	Components           map[string]Ref `json:"components"`
	MaxSourceSkewSeconds int64          `json:"max_source_skew_seconds"`
	SkewEvidenceSHA256   string         `json:"skew_evidence_sha256"`
}

func digest(b []byte) string { h := sha256.Sum256(b); return hex.EncodeToString(h[:]) }
func validRef(r Ref) bool    { return token.MatchString(r.Release) && hashPattern.MatchString(r.SHA256) }

// strict bounds token depth and rejects duplicate keys, unknown fields and
// trailing values before typed decoding. No raw arbitrary object becomes policy.
func strict(raw []byte, target any) error {
	if len(raw) == 0 || len(raw) > MaxManifestBytes || !utf8.Valid(raw) {
		return ErrInput
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	d.UseNumber()
	var walk func(int) error
	walk = func(depth int) error {
		if depth > 8 {
			return ErrInput
		}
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
				if walk(depth+1) != nil {
					return ErrInput
				}
			}
			_, e = d.Token()
			return e
		case json.Delim('['):
			for d.More() {
				if walk(depth+1) != nil {
					return ErrInput
				}
			}
			_, e = d.Token()
			return e
		}
		return nil
	}
	if walk(0) != nil {
		return ErrInput
	}
	if _, e := d.Token(); e != io.EOF {
		return ErrInput
	}
	d = json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(target) != nil {
		return ErrInput
	}
	return nil
}
func Decode(raw []byte) (Manifest, error) {
	return parsedManifests.decode(raw, decodeManifest, cloneManifest)
}
func decodeManifest(raw []byte) (Manifest, error) {
	var m Manifest
	if strict(raw, &m) != nil || m.Validate() != nil {
		return Manifest{}, ErrInput
	}
	return m, nil
}
func (m Manifest) Validate() error {
	if m.Version != 1 || !token.MatchString(m.Name) || len(m.Components) != len(dependencies) || m.MaxSourceSkewSeconds < 0 || m.MaxSourceSkewSeconds > MaxSourceSkewSeconds || !hashPattern.MatchString(m.SkewEvidenceSHA256) {
		return ErrInput
	}
	for k := range dependencies {
		if !validRef(m.Components[k]) {
			return ErrInput
		}
	}
	return nil
}
func DecodeArtifact(raw []byte) (Artifact, error) {
	return parsedArtifacts.decode(raw, decodeArtifact, cloneArtifact)
}
func decodeArtifact(raw []byte) (Artifact, error) {
	var a Artifact
	if strict(raw, &a) != nil || a.Version != 1 || !token.MatchString(a.Release) || !hashPattern.MatchString(a.PayloadSHA256) {
		return Artifact{}, ErrInput
	}
	deps, ok := dependencies[a.Kind]
	if !ok || a.Requires == nil || len(deps) != len(a.Requires) {
		return Artifact{}, ErrInput
	}
	for _, k := range deps {
		if !validRef(a.Requires[k]) {
			return Artifact{}, ErrInput
		}
	}
	source := a.Kind == "coverage_source" || a.Kind == "postal_source" || a.Kind == "map_source" || a.Kind == "search_source"
	if source {
		t, e := time.Parse(time.RFC3339, a.SourceTime)
		_, offset := t.Zone()
		if e != nil || offset != 0 || t.Year() < 2000 || t.Year() > 2200 {
			return Artifact{}, ErrInput
		}
	} else if a.SourceTime != "" {
		return Artifact{}, ErrInput
	}
	return a, nil
}

// Compatible consumes independently resolved immutable descriptors, rather than
// trusting a candidate's boolean assertion of compatibility.
func Compatible(m Manifest, resolved map[string]Artifact) error {
	if m.Validate() != nil || len(resolved) != len(dependencies) {
		return ErrCompatibility
	}
	var earliest, latest time.Time
	for k, ref := range m.Components {
		a, ok := resolved[k]
		if !ok || a.Kind != k || a.Release != ref.Release {
			return ErrCompatibility
		}
		raw, e := json.Marshal(a)
		if e != nil || digest(raw) != ref.SHA256 {
			return ErrCompatibility
		}
		if _, e = DecodeArtifact(raw); e != nil {
			return ErrCompatibility
		}
		for dep, want := range a.Requires {
			if m.Components[dep] != want {
				return ErrCompatibility
			}
		}
		if a.SourceTime != "" {
			t, _ := time.Parse(time.RFC3339, a.SourceTime)
			if earliest.IsZero() || t.Before(earliest) {
				earliest = t
			}
			if latest.IsZero() || t.After(latest) {
				latest = t
			}
		}
	}
	if latest.Sub(earliest) > time.Duration(m.MaxSourceSkewSeconds)*time.Second {
		return ErrCompatibility
	}
	return nil
}

func kinds() []string {
	out := make([]string, 0, len(dependencies))
	for k := range dependencies {
		out = append(out, k)
	}
	sort.Strings(out)
	return out
}
