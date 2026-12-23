package suggest

import (
	"bytes"
	"cmp"
	"context"
	"encoding/binary"
	"math"
	"regexp"
	"slices"
	"sort"
	"strconv"
	"strings"
	"unicode"
	"unicode/utf8"

	"mapsservice.local/maps/internal/countrysearch"
	"mapsservice.local/maps/internal/discovery"
	"mapsservice.local/maps/internal/postal"
)

// A bare pair needs a comma, or a decimal point in both numbers: "12 77" is text.
var (
	commaPair = regexp.MustCompile(`^([+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+))\s*,\s*([+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+))$`)
	spacePair = regexp.MustCompile(`^([+-]?(?:[0-9]+\.[0-9]*|\.[0-9]+))\s+([+-]?(?:[0-9]+\.[0-9]*|\.[0-9]+))$`)
)

func coordinate(raw string) (Item, bool) {
	s := strings.TrimSpace(raw)
	var lon, lat float64
	var typed []string
	if rest, prefixed := cutCoordinatePrefix(s); prefixed {
		p, e := discovery.Parse(s)
		if e != nil || p.Kind != "coordinate" || !countrysearch.Inside(p.Lon, p.Lat) {
			return Item{}, false
		}
		lon, lat, typed = p.Lon, p.Lat, strings.Split(rest, ",")
	} else {
		m := commaPair.FindStringSubmatch(s)
		if m == nil {
			m = spacePair.FindStringSubmatch(s)
		}
		if m == nil {
			return Item{}, false
		}
		a, ae := strconv.ParseFloat(m[1], 64)
		b, be := strconv.ParseFloat(m[2], 64)
		switch {
		case ae != nil || be != nil:
			return Item{}, false
		case countrysearch.Inside(a, b):
			lon, lat = a, b
		case countrysearch.Inside(b, a):
			lon, lat = b, a
		default:
			return Item{}, false
		}
		typed = m[1:]
	}
	number := func(v float64) string { return strconv.FormatFloat(v, 'f', -1, 64) }
	return Item{Kind: "coordinate", ID: "lonlat:" + number(lon) + "," + number(lat),
		Label: strings.TrimSpace(typed[0]) + ", " + strings.TrimSpace(typed[1]), Point: [2]float64{lon, lat}}, true
}

func cutCoordinatePrefix(s string) (string, bool) {
	if rest, ok := strings.CutPrefix(s, "lonlat:"); ok {
		return rest, true
	}
	return strings.CutPrefix(s, "latlon:")
}

func (x *Index) Suggest(ctx context.Context, q Query, pins PINLookup) ([]Item, error) {
	if len(q.Text) > MaxRawBytes || !utf8.ValidString(q.Text) || strings.ContainsFunc(q.Text, unicode.IsControl) || q.Limit < 1 || q.Limit > MaxLimit {
		return nil, ErrQuery
	}
	if b := q.Bias; b != nil && !(b[0] >= -180 && b[0] <= 180 && b[1] >= -90 && b[1] <= 90) {
		return nil, ErrQuery
	}
	text := Normalize(q.Text)
	if text == "" || len(text) > MaxQueryBytes {
		return nil, ErrQuery
	}
	if e := ctx.Err(); e != nil {
		return nil, e
	}
	if x == nil {
		return nil, ErrUnavailable
	}
	x.lock.RLock()
	defer x.lock.RUnlock()
	if e := x.files(); e != nil {
		return nil, e
	}
	if item, ok := coordinate(q.Text); ok {
		return []Item{item}, nil
	}
	items := []Item{}
	if pins != nil && postal.ValidCode(text) {
		if lon, lat, secondary, ok := pins(text); ok {
			items = append(items, Item{Kind: "pin_code", ID: "pin:" + text, Label: text, Secondary: secondary, Point: [2]float64{lon, lat}})
		}
	}
	if len(items) == q.Limit {
		return items, nil
	}
	places, e := x.view.search(ctx, []byte(text), q, q.Limit-len(items))
	if e != nil {
		return nil, e
	}
	return append(items, places...), nil
}

// keyReader reads keys one after another from the start of a block.
type keyReader struct {
	v       view
	c       cursor
	key     []byte
	posting uint64 // index of the current key's first posting
	count   uint64
	n       int
}

// block positions a reader at block n.
func (v view) block(n int) keyReader {
	r := keyReader{v: v, n: n * BlockKeys}
	b := v.blocks[n*blockBytes:]
	offset := binary.LittleEndian.Uint64(b)
	r.posting = binary.LittleEndian.Uint64(b[8:])
	if offset > uint64(len(v.coded)) {
		r.c.fail()
		return r
	}
	r.c.b = v.coded[offset:]
	return r
}

// next reads one key; false at the end or on damage, which sets c.bad.
func (r *keyReader) next() bool {
	if r.c.bad || r.n >= r.v.keys {
		return false
	}
	r.posting += r.count
	shared := r.c.number()
	rest := r.c.text()
	r.count = r.c.number()
	total := uint64(len(r.v.postings) / 4)
	if r.c.bad || shared > uint64(len(r.key)) || r.n%BlockKeys == 0 && shared != 0 || shared+uint64(len(rest)) > MaxRawBytes ||
		r.posting > total || r.count > total-r.posting {
		r.c.fail()
		return false
	}
	r.key = append(r.key[:shared], rest...)
	r.n++
	return true
}

// seek returns a reader whose next keys include the first one >= prefix.
func (v view) seek(prefix []byte) (keyReader, error) {
	blocks := len(v.blocks) / blockBytes
	if blocks == 0 {
		return keyReader{v: v}, nil
	}
	damaged := false
	after := sort.Search(blocks, func(n int) bool {
		r := v.block(n)
		if !r.next() {
			damaged = true
			return true
		}
		return bytes.Compare(r.key, prefix) > 0
	})
	if damaged {
		return keyReader{}, ErrUnavailable
	}
	return v.block(max(after-1, 0)), nil
}

func (v view) value(i uint64) uint32 { return binary.LittleEndian.Uint32(v.postings[4*i:]) }

// table finds the prefix's precomputed list; the bytes follow its prefix.
func (v view) table(prefix []byte) (cursor, bool, error) {
	damaged := false
	read := func(i int) ([]byte, cursor) {
		offset := binary.LittleEndian.Uint64(v.directory[8*i:])
		if offset > uint64(len(v.tabled)) {
			damaged = true
			return nil, cursor{}
		}
		c := cursor{b: v.tabled[offset:]}
		name := c.text()
		damaged = damaged || c.bad
		return name, c
	}
	i := sort.Search(v.tables, func(i int) bool {
		name, _ := read(i)
		return bytes.Compare(name, prefix) >= 0
	})
	var c cursor
	found := false
	if i < v.tables {
		var name []byte
		name, c = read(i)
		found = bytes.Equal(name, prefix)
	}
	if damaged {
		return cursor{}, false, ErrUnavailable
	}
	return c, found, nil
}

// candidates of one table: the national list and the cells around the bias.
func (v view) candidates(c cursor, prefix []byte, bias *[2]float64) ([]match, error) {
	national, cells := c.number(), c.number()
	// Bounded before multiplying, so that a damaged count cannot wrap around.
	if national > TopK || cells > uint64(len(c.b))/8 {
		return nil, ErrUnavailable
	}
	list, spans := c.take(4*national), c.take(8*cells)
	rest := c.b
	if c.bad {
		return nil, ErrUnavailable
	}
	values := []uint32{}
	le := binary.LittleEndian
	for i := uint64(0); i < national; i++ {
		values = append(values, le.Uint32(list[4*i:]))
	}
	if bias != nil {
		row, column := gridIndex(bias[1], originLat, latCells), gridIndex(bias[0], originLon, lonCells)
		for dy := -1; dy <= 1; dy++ {
			for dx := -1; dx <= 1; dx++ {
				y, x := row+dy, column+dx
				if y < 0 || y >= latCells || x < 0 || x >= lonCells {
					continue
				}
				cell := uint32(y*lonCells + x)
				i := sort.Search(int(cells), func(i int) bool { return le.Uint32(spans[8*i:]) >= cell })
				if i == int(cells) || le.Uint32(spans[8*i:]) != cell {
					continue
				}
				from, to := uint64(0), uint64(le.Uint32(spans[8*i+4:]))
				if i > 0 {
					from = uint64(le.Uint32(spans[8*i-4:]))
				}
				if from > to || to-from > TopK || to > uint64(len(rest))/4 {
					return nil, ErrUnavailable
				}
				for n := from; n < to; n++ {
					values = append(values, le.Uint32(rest[4*n:]))
				}
			}
		}
	}
	// A table does not say which of its rows matched exactly; the key itself does.
	r, e := v.seek(prefix)
	if e != nil {
		return nil, e
	}
	var from, count uint64
	for r.next() {
		if order := bytes.Compare(r.key, prefix); order >= 0 {
			if order == 0 {
				from, count = r.posting, r.count
			}
			break
		}
	}
	if r.c.bad {
		return nil, ErrUnavailable
	}
	out := make([]match, 0, len(values))
	for _, value := range values {
		m := match{row: value >> 1, quality: start}
		if value&1 != 0 {
			m.quality = suffix
		} else if i := uint64(sort.Search(int(count), func(i int) bool { return v.value(from+uint64(i)) >= value })); i < count && v.value(from+i) == value {
			m.quality = exact
		}
		out = append(out, m)
	}
	return out, nil
}

// scan reads every posting of every key under the prefix.
func (v view) scan(ctx context.Context, prefix []byte) ([]match, error) {
	r, e := v.seek(prefix)
	if e != nil {
		return nil, e
	}
	out := []match{}
	for r.next() {
		if r.n%1024 == 0 && ctx.Err() != nil {
			return nil, ctx.Err()
		}
		if !bytes.HasPrefix(r.key, prefix) {
			if bytes.Compare(r.key, prefix) > 0 {
				break
			}
			continue
		}
		whole := start
		if len(r.key) == len(prefix) {
			whole = exact
		}
		for i := r.posting; i < r.posting+r.count; i++ {
			value := v.value(i)
			m := match{row: value >> 1, quality: whole}
			if value&1 != 0 {
				m.quality = suffix
			}
			out = append(out, m)
		}
	}
	if r.c.bad {
		return nil, ErrUnavailable
	}
	return out, nil
}

type scored struct {
	score      float64
	lon, lat   float64
	row        uint32
	rank       rank
	category   []byte
	secondary  []byte
	labelBytes cursor // the labels, after their count
	labels     uint64
}

func (v view) record(s *scored) error {
	offset := binary.LittleEndian.Uint64(v.row[rowBytes*int(s.row)+16:])
	if offset > uint64(len(v.records)) {
		return ErrUnavailable
	}
	c := cursor{b: v.records[offset:]}
	id := c.ident()
	s.category, s.secondary = c.text(), c.text()
	s.labels = c.number()
	s.labelBytes = c
	c.text()
	first := c.text()
	if c.bad || s.labels == 0 {
		return ErrUnavailable
	}
	s.rank = rank{id, utf8.RuneCount(first)}
	return nil
}

// label is the first preferred language the row has, else its first label.
func (s *scored) label(languages []string) (string, error) {
	var found, first []byte
	best := len(languages)
	c := s.labelBytes
	for i := uint64(0); i < s.labels && !c.bad; i++ {
		language, text := c.text(), c.text()
		if i == 0 {
			first = text
		}
		for n, want := range languages[:best] {
			if strings.EqualFold(string(language), want) {
				best, found = n, text
				break
			}
		}
	}
	if c.bad {
		return "", ErrUnavailable
	}
	if found == nil {
		found = first
	}
	return string(found), nil
}

func distanceKM(a, b [2]float64) float64 {
	const radians, radius = math.Pi / 180, 6371.0
	sinLat, sinLon := math.Sin((b[1]-a[1])*radians/2), math.Sin((b[0]-a[0])*radians/2)
	h := sinLat*sinLat + math.Cos(a[1]*radians)*math.Cos(b[1]*radians)*sinLon*sinLon
	return 2 * radius * math.Asin(math.Sqrt(min(h, 1)))
}

// matches scores every row a prefix finds, or the best of them where a table answers.
func (v view) matches(ctx context.Context, prefix []byte, bias *[2]float64) ([]scored, error) {
	table, found, e := v.table(prefix)
	if e != nil {
		return nil, e
	}
	var matches []match
	if found {
		matches, e = v.candidates(table, prefix, bias)
	} else {
		matches, e = v.scan(ctx, prefix)
	}
	if e != nil {
		return nil, e
	}
	// One row once, at its best quality.
	slices.SortFunc(matches, func(a, b match) int { return cmp.Or(cmp.Compare(a.row, b.row), cmp.Compare(a.quality, b.quality)) })
	matches = slices.CompactFunc(matches, func(a, b match) bool { return a.row == b.row })
	le := binary.LittleEndian
	ranked := make([]scored, len(matches))
	for i, m := range matches {
		s, e := v.point(m.row)
		if e != nil {
			return nil, e
		}
		s.score = score(m.quality, math.Float32frombits(le.Uint32(v.row[rowBytes*int(m.row)+8:])))
		if bias != nil {
			s.score /= 1 + distanceKM(*bias, [2]float64{s.lon, s.lat})/DecayKM
		}
		ranked[i] = s
	}
	return ranked, nil
}

func (v view) search(ctx context.Context, prefix []byte, q Query, limit int) ([]Item, error) {
	ranked, e := v.matches(ctx, prefix, q.Bias)
	if e != nil {
		return nil, e
	}
	slices.SortFunc(ranked, func(a, b scored) int { return cmp.Or(cmp.Compare(b.score, a.score), cmp.Compare(a.row, b.row)) })
	// Only rows that can still be shown need their record read for tie-breaking.
	end := min(limit, len(ranked))
	for end > 0 && end < len(ranked) && ranked[end].score == ranked[end-1].score {
		end++
	}
	ranked = ranked[:end]
	for i := range ranked {
		if e := v.record(&ranked[i]); e != nil {
			return nil, e
		}
	}
	slices.SortFunc(ranked, func(a, b scored) int {
		return cmp.Or(cmp.Compare(b.score, a.score), a.rank.compare(b.rank), cmp.Compare(a.row, b.row))
	})
	items := []Item{}
	for _, s := range ranked[:min(limit, len(ranked))] {
		text, e := s.label(q.Languages)
		if e != nil {
			return nil, e
		}
		items = append(items, Item{Kind: "place", ID: s.rank.id.String(), Label: text,
			Secondary: string(s.secondary), Category: string(s.category), Point: [2]float64{s.lon, s.lat}})
	}
	return items, ctx.Err()
}

// place reads a whole Overture row; s holds its row and point.
func (v view) place(s *scored, languages []string) (Place, error) {
	if e := v.record(s); e != nil {
		return Place{}, e
	}
	text, e := s.label(languages)
	if e != nil || s.rank.id.kind != overture {
		return Place{}, ErrUnavailable
	}
	p := Place{Item: Item{Kind: "place", ID: s.rank.id.String(), Label: text, Secondary: string(s.secondary), Category: string(s.category), Point: [2]float64{s.lon, s.lat}}}
	c := s.labelBytes
	for range 2 * s.labels {
		if c.text(); c.bad {
			return Place{}, ErrUnavailable
		}
	}
	for _, field := range p.fields() {
		*field = string(c.text())
	}
	if c.bad {
		return Place{}, ErrUnavailable
	}
	return p, nil
}

func (v view) point(row uint32) (scored, error) {
	if uint64(row) >= uint64(v.rows) {
		return scored{}, ErrUnavailable
	}
	b := v.row[rowBytes*int(row):]
	le := binary.LittleEndian
	return scored{row: row, lon: float64(int32(le.Uint32(b))) / 1e7, lat: float64(int32(le.Uint32(b[4:]))) / 1e7}, nil
}

// Place returns one Overture place by its id; false when the index has none.
func (x *Index) Place(id string, languages []string) (Place, bool, error) {
	want, ok := parseID(id)
	if x == nil {
		return Place{}, false, ErrUnavailable
	}
	if !ok || want.kind != overture {
		return Place{}, false, nil
	}
	x.lock.RLock()
	defer x.lock.RUnlock()
	if e := x.files(); e != nil {
		return Place{}, false, e
	}
	v, damaged := x.view, false
	read := func(i int) scored {
		s, e := v.point(binary.LittleEndian.Uint32(v.overture[4*i:]))
		if e == nil {
			e = v.record(&s)
		}
		damaged = damaged || e != nil
		return s
	}
	count := len(v.overture) / 4
	i := sort.Search(count, func(i int) bool { return read(i).rank.id.compare(want) >= 0 })
	if damaged {
		return Place{}, false, ErrUnavailable
	}
	if i == count {
		return Place{}, false, nil
	}
	s := read(i)
	if s.rank.id != want {
		return Place{}, false, nil
	}
	p, e := v.place(&s, languages)
	return p, e == nil, e
}

// Places returns the Overture places a whole search finds, best first.
func (x *Index) Places(ctx context.Context, q Query) ([]Place, error) {
	text := Normalize(q.Text)
	if text == "" || len(text) > MaxQueryBytes || q.Limit < 1 {
		return nil, nil
	}
	if x == nil {
		return nil, ErrUnavailable
	}
	x.lock.RLock()
	defer x.lock.RUnlock()
	if e := x.files(); e != nil {
		return nil, e
	}
	ranked, e := x.view.matches(ctx, []byte(text), q.Bias)
	if e != nil {
		return nil, e
	}
	slices.SortFunc(ranked, func(a, b scored) int { return cmp.Or(cmp.Compare(b.score, a.score), cmp.Compare(a.row, b.row)) })
	out := []Place{}
	for i := range ranked {
		if len(out) == q.Limit {
			break
		}
		if e := x.view.record(&ranked[i]); e != nil {
			return nil, e
		}
		if ranked[i].rank.id.kind != overture {
			continue
		}
		p, e := x.view.place(&ranked[i], q.Languages)
		if e != nil {
			return nil, e
		}
		out = append(out, p)
	}
	return out, ctx.Err()
}
