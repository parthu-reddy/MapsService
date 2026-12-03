// Package placeindex serves a separately reviewed local named-settlement index.
// It retains original OSM point identities and does not provide an address geocoder.
package placeindex

import (
	"bufio"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"math"
	"os"
	"path/filepath"
	"regexp"
	"sort"
	"strings"
	"unicode"

	"mapsservice.local/maps/internal/discovery"
)

var ErrUnavailable = errors.New("PLACE_INDEX_UNAVAILABLE")
var digest = regexp.MustCompile(`^[a-f0-9]{64}$`)
var identity = regexp.MustCompile(`^[1-9][0-9]{0,18}$`)
var kinds = map[string]int{"city": 0, "town": 1, "suburb": 2, "village": 3, "neighbourhood": 4, "hamlet": 5, "locality": 6, "isolated_dwelling": 7, "island": 8}

const ReleaseID = "ac4a79b5-4db8-44b1-b8fe-61ba04b5f176"

type Config struct {
	Directory   string `json:"directory"`
	ManifestSHA string `json:"manifest_sha256"`
}
type Entry struct {
	ID      string            `json:"osm_id"`
	Name    string            `json:"name"`
	Place   string            `json:"place"`
	Lon     float64           `json:"lon"`
	Lat     float64           `json:"lat"`
	Aliases []string          `json:"aliases"`
	Address map[string]string `json:"address"`
}
type Index struct {
	Hash, SourceSHA string
	path            string
	info            os.FileInfo
	manifestPath    string
	manifestInfo    os.FileInfo
	rows            []Entry
	ids             map[string]int
	names           map[string][]int
	tokens          map[string][]int
}

func Valid(c Config) bool {
	return filepath.IsAbs(c.Directory) && filepath.Clean(c.Directory) == c.Directory && digest.MatchString(c.ManifestSHA)
}
func normalize(s string) string {
	return strings.Join(strings.FieldsFunc(strings.ToLower(s), func(r rune) bool { return !unicode.IsLetter(r) && !unicode.IsNumber(r) }), " ")
}
func safe(s string, limit int) bool {
	if len(s) < 1 || len(s) > limit {
		return false
	}
	for _, r := range s {
		if unicode.IsControl(r) {
			return false
		}
	}
	return true
}
func same(path string, before os.FileInfo) bool {
	now, e := os.Lstat(path)
	return e == nil && now.Mode().IsRegular() && os.SameFile(before, now) && before.Size() == now.Size() && before.ModTime().Equal(now.ModTime())
}
func (i *Index) Check(ctx context.Context) error {
	if ctx.Err() != nil {
		return ctx.Err()
	}
	if i == nil || !same(i.path, i.info) || !same(i.manifestPath, i.manifestInfo) {
		return ErrUnavailable
	}
	return nil
}
func Open(ctx context.Context, c Config) (*Index, error) {
	if !Valid(c) {
		return nil, ErrUnavailable
	}
	resolved, e := filepath.EvalSymlinks(c.Directory)
	if e != nil || resolved != c.Directory {
		return nil, ErrUnavailable
	}
	mp := filepath.Join(c.Directory, "manifest.json")
	f, e := os.Open(mp)
	if e != nil {
		return nil, ErrUnavailable
	}
	defer f.Close()
	mi, e := f.Stat()
	if e != nil || !mi.Mode().IsRegular() || mi.Size() > 65536 {
		return nil, ErrUnavailable
	}
	raw, e := io.ReadAll(io.LimitReader(f, 65537))
	h := sha256.Sum256(raw)
	if e != nil || hex.EncodeToString(h[:]) != c.ManifestSHA || !same(mp, mi) {
		return nil, ErrUnavailable
	}
	var m struct {
		Version    int    `json:"version"`
		Scope      string `json:"scope"`
		Source     string `json:"source_sha256"`
		Places     string `json:"places_sha256"`
		Records    int    `json:"records"`
		Bytes      int64  `json:"bytes"`
		Production bool   `json:"production_admitted"`
		Review     string `json:"review_sha256"`
	}
	if json.Unmarshal(raw, &m) != nil || m.Version != 1 || m.Scope != "local_named_settlement_points_only" || m.Production || !digest.MatchString(m.Source) || !digest.MatchString(m.Places) || !digest.MatchString(m.Review) || m.Records < 1 || m.Records > 1500000 || m.Bytes < 1 || m.Bytes > 256<<20 {
		return nil, ErrUnavailable
	}
	p := filepath.Join(c.Directory, "places.ndjson")
	data, e := os.Open(p)
	if e != nil {
		return nil, ErrUnavailable
	}
	defer data.Close()
	info, e := data.Stat()
	if e != nil || !info.Mode().IsRegular() || info.Size() != m.Bytes {
		return nil, ErrUnavailable
	}
	i := &Index{Hash: c.ManifestSHA, SourceSHA: m.Source, path: p, info: info, manifestPath: mp, manifestInfo: mi, ids: map[string]int{}, names: map[string][]int{}, tokens: map[string][]int{}}
	hasher := sha256.New()
	scanner := bufio.NewScanner(io.TeeReader(data, hasher))
	scanner.Buffer(make([]byte, 4096), 8192)
	for scanner.Scan() {
		if ctx.Err() != nil {
			return nil, ctx.Err()
		}
		var row Entry
		if json.Unmarshal(scanner.Bytes(), &row) != nil || !identity.MatchString(row.ID) || !safe(row.Name, 256) || row.Lon < 67 || row.Lon > 99 || row.Lat < 5 || row.Lat > 38 || len(row.Aliases) > 8 {
			return nil, ErrUnavailable
		}
		if _, ok := kinds[row.Place]; !ok {
			return nil, ErrUnavailable
		}
		if _, ok := i.ids[row.ID]; ok {
			return nil, ErrUnavailable
		}
		if len(row.Address) > 4 {
			return nil, ErrUnavailable
		}
		if row.Address == nil {
			return nil, ErrUnavailable
		}
		for k, v := range row.Address {
			if !strings.HasPrefix(k, "addr:") || !safe(v, 128) {
				return nil, ErrUnavailable
			}
		}
		n := len(i.rows)
		if n >= m.Records {
			return nil, ErrUnavailable
		}
		i.ids[row.ID] = n
		i.rows = append(i.rows, row)
		seenNames, seenTokens := map[string]bool{}, map[string]bool{}
		for _, name := range append([]string{row.Name}, row.Aliases...) {
			if !safe(name, 256) {
				return nil, ErrUnavailable
			}
			key := normalize(name)
			if key == "" {
				// Retain literal source labels/point identities. Punctuation-only
				// names have no searchable tokens; never invent a replacement name.
				continue
			}
			if !seenNames[key] {
				i.names[key] = append(i.names[key], n)
				seenNames[key] = true
			}
			for _, token := range strings.Fields(key) {
				if !seenTokens[token] {
					i.tokens[token] = append(i.tokens[token], n)
					seenTokens[token] = true
				}
			}
		}
	}
	if scanner.Err() != nil || len(i.rows) != m.Records || hex.EncodeToString(hasher.Sum(nil)) != m.Places || i.Check(ctx) != nil {
		return nil, ErrUnavailable
	}
	return i, nil
}
func (i *Index) Release() discovery.Release {
	return discovery.Release{ID: ReleaseID, Index: "sha256:" + i.Hash, SourceID: "osm-india-named-settlement-points-development", SourceSHA: i.SourceSHA, PreparedSHA: i.Hash, Coverage: ReleaseID}
}
func (i *Index) page(ids []int) discovery.Page {
	p := discovery.Page{Release: i.Release(), Features: []discovery.Feature{}, Interpretation: &discovery.Interpretation{Method: "original_named_settlement_points", Confidence: "unassessed", Ambiguity: "not_resolved", CoverageRule: "full_canonical_geometry"}}
	for _, n := range ids {
		r := i.rows[n]
		name, kind := r.Name, "place:"+r.Place
		geometry, _ := json.Marshal(map[string]any{"type": "Point", "coordinates": []float64{r.Lon, r.Lat}})
		p.Features = append(p.Features, discovery.Feature{ID: "osm:node:" + r.ID, OSMType: "node", OSMID: r.ID, Name: &name, Category: &kind, Names: map[string]string{}, Label: &discovery.Label{Text: name, Basis: "original_source_name"}, Address: r.Address, Geometry: geometry, GeometryStatus: "available", Supported: true})
	}
	return p
}
func (i *Index) Query(ctx context.Context, q string, limit int) (discovery.Page, error) {
	if e := i.Check(ctx); e != nil {
		return discovery.Page{}, e
	}
	key := normalize(q)
	if !safe(q, 128) || key == "" || limit < 1 || limit > 50 {
		return discovery.Page{}, ErrUnavailable
	}
	selected := append([]int{}, i.names[key]...)
	if len(selected) == 0 {
		tokens := strings.Fields(key)
		var candidates []int
		for n, t := range tokens {
			v := i.tokens[t]
			if len(v) == 0 {
				return i.page(nil), nil
			}
			if n == 0 || len(v) < len(candidates) {
				candidates = v
			}
		}
		if len(candidates) > 20000 {
			return discovery.Page{}, ErrUnavailable
		}
		for _, id := range candidates {
			if ctx.Err() != nil {
				return discovery.Page{}, ctx.Err()
			}
			r := i.rows[id]
			joined := " " + normalize(r.Name+" "+strings.Join(r.Aliases, " ")) + " "
			match := true
			for _, t := range tokens {
				if !strings.Contains(joined, " "+t+" ") {
					match = false
					break
				}
			}
			if match {
				selected = append(selected, id)
			}
		}
	}
	sort.Slice(selected, func(a, b int) bool {
		l, r := i.rows[selected[a]], i.rows[selected[b]]
		if kinds[l.Place] != kinds[r.Place] {
			return kinds[l.Place] < kinds[r.Place]
		}
		if l.Name != r.Name {
			return l.Name < r.Name
		}
		if len(l.ID) != len(r.ID) {
			return len(l.ID) < len(r.ID)
		}
		return l.ID < r.ID
	})
	if len(selected) > limit {
		selected = selected[:limit]
	}
	return i.page(selected), i.Check(ctx)
}
func (i *Index) Lookup(ctx context.Context, id string) (discovery.Page, error) {
	if e := i.Check(ctx); e != nil {
		return discovery.Page{}, e
	}
	n, ok := i.ids[strings.TrimPrefix(id, "osm:node:")]
	if !strings.HasPrefix(id, "osm:node:") || !ok {
		return i.page(nil), nil
	}
	return i.page([]int{n}), nil
}

// Nearest returns the closest named settlement point within radius metres (an
// empty page when none is that close). It scans every row: 311,001 points take a
// few milliseconds, and no spatial structure has to be trusted or kept in step.
func (i *Index) Nearest(ctx context.Context, lon, lat, radius float64) (discovery.Page, error) {
	if e := i.Check(ctx); e != nil {
		return discovery.Page{}, e
	}
	if math.IsNaN(lon) || math.IsNaN(lat) || math.IsInf(lon, 0) || math.IsInf(lat, 0) || radius <= 0 || radius > 50000 {
		return discovery.Page{}, ErrUnavailable
	}
	best, distance := -1, radius
	const r = math.Pi / 180
	for n, row := range i.rows {
		if math.Abs(row.Lat-lat) > radius/111000 {
			continue
		}
		v := math.Pow(math.Sin((row.Lat-lat)*r/2), 2) + math.Cos(lat*r)*math.Cos(row.Lat*r)*math.Pow(math.Sin((row.Lon-lon)*r/2), 2)
		if d := 12742008.8 * math.Asin(math.Sqrt(math.Min(1, v))); d <= distance {
			if d < distance || best < 0 || row.ID < i.rows[best].ID {
				best, distance = n, d
			}
		}
	}
	if best < 0 {
		return i.page(nil), i.Check(ctx)
	}
	page := i.page([]int{best})
	page.Features[0].Distance = &distance
	return page, i.Check(ctx)
}
