package main

import (
	"bufio"
	"encoding/json"
	"errors"
	"hash/maphash"
	"io"
	"math"
	"os"
	"path/filepath"
	"slices"
	"strings"

	"mapsservice.local/maps/internal/suggest"
)

// osmPlace is one line of places.ndjson (scripts/national/suggest_osm.py).
type osmPlace struct {
	ID         string            `json:"id"`
	Category   string            `json:"category"`
	Names      map[string]string `json:"names"`
	Population float64           `json:"population"`
	Known      bool              `json:"known"` // it has a Wikipedia or Wikidata entry
	Point      [2]float64        `json:"point"`
}

// overturePlace is one line of overture.ndjson (scripts/national/suggest_overture.py).
type overturePlace struct {
	ID         string            `json:"id"`
	Category   string            `json:"category"`
	Name       string            `json:"name"`
	Names      map[string]string `json:"names"` // by language
	Confidence float64           `json:"confidence"`
	Point      [2]float64        `json:"point"`
	Address    string            `json:"address"`
	Locality   string            `json:"locality"`
	Postcode   string            `json:"postcode"`
	Website    string            `json:"website"`
}

// border is one line of borders.ndjson: a state (4) or a district (5).
type border struct {
	Level       int            `json:"level"`
	Name        string         `json:"name"`
	ID          int64          `json:"id"`
	MissingWays int            `json:"missing_ways"`
	Lines       [][][2]float64 `json:"lines"`
}

func lines[T any](path string, each func(T) error) error {
	f, e := os.Open(path)
	if e != nil {
		return e
	}
	defer f.Close()
	d := json.NewDecoder(bufio.NewReaderSize(f, 1<<20))
	for {
		var v T
		if e := d.Decode(&v); errors.Is(e, io.EOF) {
			return nil
		} else if e != nil {
			return e
		}
		if e := each(v); e != nil {
			return e
		}
	}
}

// band is the height in degrees of the strips an area's outline is cut into, so
// that a point is tested against the few segments at its own latitude.
const band = 0.02

type area struct {
	name                     string
	id                       int64
	west, south, east, north float64
	strips                   map[int][][4]float64
}

// closeGap joins the two loose ends of an outline that misses a single way; false when it still does not close.
func closeGap(b *border) bool {
	if b.MissingWays == 0 {
		return true
	}
	ends := map[[2]float64]int{}
	for _, line := range b.Lines {
		if len(line) > 0 {
			ends[line[0]]++
			ends[line[len(line)-1]]++
		}
	}
	loose := [][2]float64{}
	for p, n := range ends {
		if n%2 != 0 {
			loose = append(loose, p)
		}
	}
	if b.MissingWays != 1 || len(loose) != 2 {
		return false
	}
	b.Lines = append(b.Lines, loose)
	return true
}

func newArea(b border) *area {
	a := &area{name: b.Name, id: b.ID, west: 180, south: 90, east: -180, north: -90, strips: map[int][][4]float64{}}
	for _, line := range b.Lines {
		for i, p := range line {
			a.west, a.south, a.east, a.north = min(a.west, p[0]), min(a.south, p[1]), max(a.east, p[0]), max(a.north, p[1])
			if i == 0 {
				continue
			}
			q := line[i-1]
			for s := int(math.Floor(min(p[1], q[1]) / band)); s <= int(math.Floor(max(p[1], q[1])/band)); s++ {
				a.strips[s] = append(a.strips[s], [4]float64{q[0], q[1], p[0], p[1]})
			}
		}
	}
	return a
}

// holds counts crossings to the east; the outline is unordered segments, inner rings included.
func (a *area) holds(lon, lat float64) bool {
	if lon < a.west || lon > a.east || lat < a.south || lat > a.north {
		return false
	}
	inside := false
	for _, s := range a.strips[int(math.Floor(lat/band))] {
		if (s[1] > lat) != (s[3] > lat) && lon < (s[2]-s[0])*(lat-s[1])/(s[3]-s[1])+s[0] {
			inside = !inside
		}
	}
	return inside
}

func holder(areas []*area, p [2]float64) string {
	for _, a := range areas {
		if a.holds(p[0], p[1]) {
			return a.name
		}
	}
	return ""
}

type settlement struct {
	name  string
	kind  string
	point [2]float64
}

const settlementCell = 0.1

// near is a set of names by position. A name is looked up in its own cell and
// the eight around it, so it is found up to one cell away and never beyond two.
type near struct {
	cell float64
	seed maphash.Seed
	set  map[uint64]struct{}
}

func newNear(cell float64) *near {
	return &near{cell, maphash.MakeSeed(), map[uint64]struct{}{}}
}
func (n *near) key(name string, x, y int) uint64 {
	return maphash.Comparable(n.seed, struct {
		name string
		x, y int
	}{name, x, y})
}
func (n *near) at(p [2]float64) (int, int) {
	return int(math.Floor(p[0] / n.cell)), int(math.Floor(p[1] / n.cell))
}
func (n *near) add(name string, p [2]float64) {
	x, y := n.at(p)
	n.set[n.key(name, x, y)] = struct{}{}
}
func (n *near) has(name string, p [2]float64) bool {
	x, y := n.at(p)
	for dx := -1; dx <= 1; dx++ {
		for dy := -1; dy <= 1; dy++ {
			if _, ok := n.set[n.key(name, x+dx, y+dy)]; ok {
				return true
			}
		}
	}
	return false
}

func kilometres(a, b [2]float64) float64 {
	x := (a[0] - b[0]) * math.Cos((a[1]+b[1])/2*math.Pi/180)
	return math.Hypot(x, a[1]-b[1]) * 111.195
}

// weights is the importance of a kind of place, on the 0..1 scale of
// suggest.Row; a place with none of these gets ordinary.
var weights = map[string]float64{
	"place:country": .8, "place:state": .6, "place:city": .45, "place:district": .4, "place:town": .25, "place:island": .15, "place:suburb": .16, "place:quarter": .12,
	"place:village": .12, "place:neighbourhood": .08, "place:hamlet": .06, "place:locality": .04, "place:isolated_dwelling": .02,
	"aeroway:aerodrome": .2, "railway:station": .15, "railway:halt": .08, "public_transport:station": .1, "amenity:bus_station": .06, "highway:bus_stop": 0,
	"highway:motorway": .1, "highway:trunk": .1, "highway:primary": .1, "highway:secondary": .08, "highway:tertiary": .05, "highway:residential": .02, "highway:unclassified": .02,
	"boundary:administrative": .05, "amenity:university": .04, "amenity:hospital": .03, "amenity:college": .03, "shop:mall": .04, "leisure:park": .03, "leisure:stadium": .04,
	"tourism:attraction": .06, "tourism:museum": .04, "natural:peak": .02, "natural:water": .02, "waterway:river": .08, "waterway:dam": .04, "boundary:national_park": .08,
}

const ordinary = 0.01

// parts are pieces of a place that has a row of its own.
var parts = map[string]bool{"railway:stop": true, "railway:subway_entrance": true, "railway:platform": true, "highway:elevator": true, "highway:platform": true,
	"public_transport:stop_position": true, "public_transport:platform": true}

func importance(p osmPlace) float64 {
	w, ok := weights[p.Category]
	if !ok {
		w = ordinary
	}
	if p.Known {
		w += .12
	}
	if strings.HasPrefix(p.Category, "place:") && p.Population > 10000 {
		w += .08 * math.Log10(p.Population/10000)
	}
	return min(w, 1)
}

const (
	sameSpot = 0.003 // degrees, about 300 m
	sameShop = 0.001 // degrees, about 100 m: two branches can be nearer than sameSpot
	sameTown = 0.2   // degrees, between a town's node and the middle of its boundary
)

// merger turns the two exports into index rows.
type merger struct {
	osm, overture     string
	states, districts []*area
	settlements       map[[2]int][]settlement
	spots, towns, own *near

	BordersOpen, BoundariesDropped, OvertureRead, OvertureInOSM, OvertureRepeated int64
}

func newMerger(osm, overture string) (*merger, error) {
	m := &merger{osm: osm, overture: overture, settlements: map[[2]int][]settlement{}, spots: newNear(sameSpot), towns: newNear(sameTown), own: newNear(sameShop)}
	if e := lines(filepath.Join(osm, "borders.ndjson"), func(b border) error {
		// An outline that leaves the extract does not close, so it cannot say what is inside.
		if !closeGap(&b) {
			m.BordersOpen++
			return nil
		}
		if a := newArea(b); b.Level == 4 {
			m.states = append(m.states, a)
		} else {
			m.districts = append(m.districts, a)
		}
		return nil
	}); e != nil {
		return nil, e
	}
	return m, lines(filepath.Join(osm, "places.ndjson"), func(p osmPlace) error {
		kind, place := strings.CutPrefix(p.Category, "place:")
		for tag, value := range p.Names {
			if tag != "name" && tag != "name:en" {
				continue
			}
			key := suggest.Normalize(value)
			m.spots.add(key, p.Point)
			if place {
				m.towns.add(key, p.Point)
			}
		}
		if place {
			name := p.Names["name:en"]
			if name == "" {
				name = p.Names["name"]
			}
			cell := [2]int{int(math.Floor(p.Point[0] / settlementCell)), int(math.Floor(p.Point[1] / settlementCell))}
			m.settlements[cell] = append(m.settlements[cell], settlement{name, kind, p.Point})
		}
		return nil
	})
}

// around names the nearest part of town and the nearest city or town. A road
// runs through many small parts, so it takes the larger ones only.
func (m *merger) around(p [2]float64, road bool) (locality, city string) {
	x, y := int(math.Floor(p[0]/settlementCell)), int(math.Floor(p[1]/settlementCell))
	part, town := 3.0, 1.0 // km, and a share of the reach below
	for dx := -2; dx <= 2; dx++ {
		for dy := -2; dy <= 2; dy++ {
			for _, s := range m.settlements[[2]int{x + dx, y + dy}] {
				d := kilometres(p, s.point)
				switch s.kind {
				case "suburb", "quarter", "neighbourhood", "village":
					if d < part && (!road || s.kind == "suburb") {
						part, locality = d, s.name
					}
				case "city":
					if d/20 < town {
						town, city = d/20, s.name
					}
				case "town":
					if d/6 < town {
						town, city = d/6, s.name
					}
				}
			}
		}
	}
	return locality, city
}

func (m *merger) osmRow(p osmPlace) (suggest.Row, bool) {
	if parts[p.Category] {
		return suggest.Row{}, false
	}
	r := suggest.Row{ID: p.ID, Category: buildingKind(p), Importance: importance(p), Lon: p.Point[0], Lat: p.Point[1], Names: p.Names}
	if p.Category == "boundary:administrative" {
		// A town is both a point and an outline; the point stands for it.
		if m.towns.has(suggest.Normalize(p.Names["name"]), p.Point) || p.Names["name:en"] != "" && m.towns.has(suggest.Normalize(p.Names["name:en"]), p.Point) {
			m.BoundariesDropped++
			return r, false
		}
	}
	state := holder(m.states, p.Point)
	switch p.Category {
	case "place:country", "place:state":
	case "place:city", "place:district":
		r.Context = []string{state}
	case "place:town", "place:village", "place:hamlet", "place:locality", "place:isolated_dwelling", "boundary:administrative":
		r.Context = []string{holder(m.districts, p.Point), state}
	default:
		locality, city := m.around(p.Point, strings.HasPrefix(p.Category, "highway:"))
		if city == "" {
			city = holder(m.districts, p.Point)
		}
		if strings.HasPrefix(p.Category, "place:") {
			locality = ""
		}
		r.Context = []string{locality, city, state}
	}
	return r, true
}

const addressRunes = 60

// shortAddress is the start of a street address, cut after a whole part.
func shortAddress(address string) []string {
	parts, total := []string{}, 0
	for part := range strings.SplitSeq(address, ",") {
		if part = strings.TrimSpace(part); len([]rune(part)) < 3 && !strings.ContainsAny(part, "0123456789") {
			continue
		}
		if total += len([]rune(part)); total > addressRunes {
			break
		}
		parts = append(parts, part)
	}
	return parts
}

func (m *merger) overtureRow(p overturePlace) (suggest.Row, bool) {
	m.OvertureRead++
	name := suggest.Normalize(p.Name)
	if m.spots.has(name, p.Point) {
		m.OvertureInOSM++
		return suggest.Row{}, false
	}
	// The export is ordered by confidence, so the surest of a repeated place stays.
	if m.own.has(name, p.Point) {
		m.OvertureRepeated++
		return suggest.Row{}, false
	}
	m.own.add(name, p.Point)
	state := holder(m.states, p.Point)
	names := map[string]string{"name": p.Name}
	for language, name := range p.Names {
		names["name:"+language] = name
	}
	return suggest.Row{ID: "overture:" + p.ID, Category: kindOf(p), Importance: ordinary * p.Confidence, Lon: p.Point[0], Lat: p.Point[1], Names: names,
		Context: slices.Concat(shortAddress(p.Address), []string{p.Locality, state}),
		Details: suggest.Details{Street: p.Address, City: p.Locality, State: state, Postcode: p.Postcode, Website: p.Website}}, true
}

func (m *merger) rows(yield func(suggest.Row) error) error {
	if e := lines(filepath.Join(m.osm, "places.ndjson"), func(p osmPlace) error {
		if r, ok := m.osmRow(p); ok {
			return yield(r)
		}
		return nil
	}); e != nil {
		return e
	}
	return lines(filepath.Join(m.overture, "overture.ndjson"), func(p overturePlace) error {
		if r, ok := m.overtureRow(p); ok {
			return yield(r)
		}
		return nil
	})
}
