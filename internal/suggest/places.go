package suggest

import (
	"cmp"
	"context"
	_ "embed"
	"encoding/binary"
	"encoding/json"
	"math"
	"slices"
	"sort"
	"strconv"
	"strings"
)

// The groups a visitor filters the map by, and the kinds of place in each. "shop:*" is every shop kind that no group
// names. Kinds that many places have and no group takes are named as left out.
//
//go:embed groups.json
var groupsJSON []byte

var groups, groupByKind, leftOut = func() ([]string, map[string]uint8, []string) {
	var table struct {
		Groups []struct {
			Name  string
			Kinds []string
		}
		LeftOut []string `json:"left_out"`
	}
	if e := json.Unmarshal(groupsJSON, &table); e != nil {
		panic(e)
	}
	names, kinds := []string{""}, map[string]uint8{}
	for i, g := range table.Groups {
		names = append(names, g.Name)
		for _, k := range g.Kinds {
			kinds[k] = uint8(i + 1)
		}
	}
	return names, kinds, table.LeftOut
}()

func groupNumber(category string) uint8 {
	if n := groupByKind[category]; n != 0 {
		return n
	}
	class, _, _ := strings.Cut(category, ":")
	return groupByKind[class+":*"]
}

// Group is the group of a place's category; "" when no filter shows it.
func Group(category string) string { return groups[groupNumber(category)] }

// Groups are the names that InView takes.
func Groups() []string { return slices.Clone(groups[1:]) }

// LeftOut are the common kinds that no filter shows.
func LeftOut() []string { return slices.Clone(leftOut) }

const (
	smallCell  = 100_000 // a hundredth of a degree, about 1.1 km, in the rows' units
	smallLon   = 3200    // cells from 67° to 99°
	smallLat   = 3300    // cells from 5° to 38°
	keyGroups  = 16      // room for the groups in a key
	entryBytes = 8
	// MaxBox is the widest and highest view that is answered, in degrees: about 27 km.
	MaxBox = 0.25
	// MaxShown is the most places one view gets.
	MaxShown = 200
)

func smallIndex(v int32, origin float64, cells int) int {
	return min(max((int(v)-int(origin)*1e7)/smallCell, 0), cells-1)
}

func smallCellOf(lon, lat int32) int {
	return smallIndex(lat, originLat, smallLat)*smallLon + smallIndex(lon, originLon, smallLon)
}

// placeSection lists the rows of every small cell by group, best first. A home that is mapped several times under one
// name is there once, so that what is counted is what is listed.
func (b *builder) placeSection(rows []pending) []byte {
	type entry struct{ key, row uint32 }
	entries, homes := []entry{}, map[string][]uint32{}
	homeGroup := groupByKind["building:apartments"]
	for i, r := range rows {
		if r.shown == 0 {
			continue
		}
		if r.shown == homeGroup {
			name := b.firstName(r)
			if slices.ContainsFunc(homes[name], func(o uint32) bool {
				return distanceKM([2]float64{float64(r.lon) / 1e7, float64(r.lat) / 1e7}, [2]float64{float64(rows[o].lon) / 1e7, float64(rows[o].lat) / 1e7}) <= sameHomeKM
			}) {
				continue
			}
			homes[name] = append(homes[name], uint32(i))
		}
		entries = append(entries, entry{uint32(smallCellOf(r.lon, r.lat)*keyGroups + int(r.shown)), uint32(i)})
	}
	slices.SortFunc(entries, func(a, b entry) int { return cmp.Or(cmp.Compare(a.key, b.key), cmp.Compare(a.row, b.row)) })
	le := binary.LittleEndian
	spans, list, count := []byte{}, []byte{}, uint32(0)
	for i, e := range entries {
		list = le.AppendUint32(list, e.row)
		if i+1 == len(entries) || entries[i+1].key != e.key {
			spans, count = le.AppendUint32(le.AppendUint32(spans, e.key), uint32(i+1)), count+1
		}
	}
	return slices.Concat(le.AppendUint32(nil, count), spans, list)
}

// firstName is a row's first label as it is matched.
func (b *builder) firstName(p pending) string {
	c := cursor{b: b.record(p)}
	c.ident()
	c.text()
	c.text()
	c.number()
	c.text()
	return Normalize(string(c.text()))
}

// Box is a part of the map, its edges included.
type Box struct{ West, South, East, North float64 }

// ParseBox reads "west,south,east,north" in degrees.
func ParseBox(raw string) (Box, bool) {
	parts := strings.Split(raw, ",")
	if len(parts) != 4 {
		return Box{}, false
	}
	var v [4]float64
	for i, part := range parts {
		var e error
		if v[i], e = strconv.ParseFloat(part, 64); e != nil {
			return Box{}, false
		}
	}
	box := Box{West: v[0], South: v[1], East: v[2], North: v[3]}
	return box, box.Valid()
}

// Shown is one place on the map.
type Shown struct {
	ID        string     `json:"id"`
	Label     string     `json:"label"`
	Secondary string     `json:"secondary"`
	Category  string     `json:"category"`
	Group     string     `json:"group"`
	Point     [2]float64 `json:"point"`
}

// InView returns the best places of the wanted groups in a box, at most limit of them, and how many there are. No group
// means every group. A box larger than MaxBox is ErrQuery, like an unknown group: the caller checks both first.
func (x *Index) InView(ctx context.Context, box Box, wanted []string, limit int, languages []string) ([]Shown, int, error) {
	if !box.Valid() || box.TooWide() || limit < 1 || limit > MaxShown {
		return nil, 0, ErrQuery
	}
	var mask uint32
	for _, name := range wanted {
		n := slices.Index(groups, name)
		if n < 1 {
			return nil, 0, ErrQuery
		}
		mask |= 1 << n
	}
	if mask == 0 {
		mask = math.MaxUint32
	}
	if e := ctx.Err(); e != nil {
		return nil, 0, e
	}
	if x == nil {
		return nil, 0, ErrUnavailable
	}
	x.lock.RLock()
	defer x.lock.RUnlock()
	if e := x.files(); e != nil {
		return nil, 0, e
	}
	rows, total, e := x.view.inView(box, mask, limit)
	if e != nil {
		return nil, 0, e
	}
	out := make([]Shown, 0, len(rows))
	for _, row := range rows {
		s, e := x.view.point(row)
		if e == nil {
			e = x.view.record(&s)
		}
		if e != nil {
			return nil, 0, e
		}
		label, e := s.label(languages)
		if e != nil {
			return nil, 0, e
		}
		out = append(out, Shown{s.rank.id.String(), label, string(s.secondary), string(s.category), Group(string(s.category)), [2]float64{s.lon, s.lat}})
	}
	return out, total, ctx.Err()
}

func (b Box) Valid() bool {
	return b.West >= -180 && b.East <= 180 && b.South >= -90 && b.North <= 90 && b.West < b.East && b.South < b.North
}

func (b Box) TooWide() bool { return b.East-b.West > MaxBox+1e-9 || b.North-b.South > MaxBox+1e-9 }

// inView finds the rows. A row number is also its rank, so the best rows of a cell are its first ones.
func (v view) inView(box Box, mask uint32, limit int) ([]uint32, int, error) {
	unit := func(d float64) int32 { return int32(math.Round(d * 1e7)) }
	west, south, east, north := unit(box.West), unit(box.South), unit(box.East), unit(box.North)
	x0, x1 := smallIndex(west, originLon, smallLon), smallIndex(east, originLon, smallLon)
	y0, y1 := smallIndex(south, originLat, smallLat), smallIndex(north, originLat, smallLat)
	le := binary.LittleEndian
	count := int(le.Uint32(v.places))
	spans, list := v.places[4:4+entryBytes*count], v.places[4+entryBytes*count:]
	key := func(i int) uint32 { return le.Uint32(spans[entryBytes*i:]) }
	end := func(i int) int {
		if i < 0 {
			return 0
		}
		return int(le.Uint32(spans[entryBytes*i+4:]))
	}
	found, total := []uint32{}, 0
	cut := func(most int) {
		if len(found) > most {
			slices.Sort(found)
			found = found[:limit]
		}
	}
	for y := y0; y <= y1; y++ {
		first, last := uint32((y*smallLon+x0)*keyGroups), uint32((y*smallLon+x1)*keyGroups+keyGroups-1)
		for i := sort.Search(count, func(i int) bool { return key(i) >= first }); i < count && key(i) <= last; i++ {
			if mask&(1<<(key(i)%keyGroups)) == 0 {
				continue
			}
			from, to := end(i-1), end(i)
			if from > to || to > len(list)/4 {
				return nil, 0, ErrUnavailable
			}
			// Only a cell at the edge can hold a point outside the box.
			column := int(key(i)/keyGroups) % smallLon
			if y > y0 && y < y1 && column > x0 && column < x1 {
				total += to - from
				for n := from; n < min(to, from+limit); n++ {
					found = append(found, le.Uint32(list[4*n:]))
				}
			} else {
				for n := from; n < to; n++ {
					row := le.Uint32(list[4*n:])
					if uint64(row) >= uint64(v.rows) {
						return nil, 0, ErrUnavailable
					}
					b := v.row[rowBytes*int(row):]
					if lon, lat := int32(le.Uint32(b)), int32(le.Uint32(b[4:])); lon < west || lon > east || lat < south || lat > north {
						continue
					}
					total++
					found = append(found, row)
				}
			}
			cut(16 * limit)
		}
	}
	slices.Sort(found)
	return found[:min(len(found), limit)], total, nil
}
