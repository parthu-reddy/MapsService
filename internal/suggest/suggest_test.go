package suggest

import (
	"bufio"
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"os"
	"path/filepath"
	"reflect"
	"slices"
	"strings"
	"sync"
	"testing"
	"time"
)

var ctx = context.Background()
var identity = Identity{Source: strings.Repeat("a", 64)}

func digestOf(raw []byte) string { h := sha256.Sum256(raw); return hex.EncodeToString(h[:]) }

func feed(rows []Row) func(func(Row) error) error {
	return func(yield func(Row) error) error {
		for _, r := range rows {
			if e := yield(r); e != nil {
				return e
			}
		}
		return nil
	}
}

func directory(t testing.TB) string {
	t.Helper()
	dir, e := filepath.EvalSymlinks(t.TempDir())
	if e != nil {
		t.Fatal(e)
	}
	return dir
}

func pinned(t testing.TB, dir string) Config {
	t.Helper()
	raw, e := os.ReadFile(filepath.Join(dir, ManifestFile))
	if e != nil {
		t.Fatal(e)
	}
	return Config{Directory: dir, ManifestSHA: digestOf(raw)}
}

func build(t testing.TB, o Options, rows ...Row) (string, Manifest) {
	t.Helper()
	dir := directory(t)
	m, e := Build(ctx, dir, identity, feed(rows), o)
	if e != nil {
		t.Fatal("build:", e)
	}
	return dir, m
}

func open(t testing.TB, o Options, rows ...Row) *Index {
	t.Helper()
	dir, _ := build(t, o, rows...)
	x, e := Open(ctx, pinned(t, dir))
	if e != nil {
		t.Fatal("open:", e)
	}
	t.Cleanup(x.Close)
	return x
}

func place(id int64, name string, importance, lon, lat float64) Row {
	return Row{ID: fmt.Sprint("osm:node:", id), Category: "place:suburb", Importance: importance, Lon: lon, Lat: lat, Names: map[string]string{"name": name}}
}

func ids(t testing.TB, x *Index, q Query) []string {
	t.Helper()
	if q.Limit == 0 {
		q.Limit = MaxLimit
	}
	items, e := x.Suggest(ctx, q, nil)
	if e != nil {
		t.Fatalf("suggest %q: %v", q.Text, e)
	}
	out := []string{}
	for _, i := range items {
		out = append(out, i.ID)
	}
	return out
}

func want(t *testing.T, name string, got []string, expected ...string) {
	t.Helper()
	if !slices.Equal(got, append([]string{}, expected...)) {
		t.Errorf("%s: got %v, want %v", name, got, expected)
	}
}

func TestNormalize(t *testing.T) {
	for _, c := range []struct{ name, in, out string }{
		{"case and whitespace", "  MG \t ROAD ", "mg road"},
		{"punctuation is a space", "St.John's-Church (East), No.5/2", "st johns church east no 5 2"},
		{"both apostrophes vanish", "Watson’s Ulsoor", "watsons ulsoor"},
		{"full width", "ＭＧ　Ｒｏａｄ", "mg road"},
		{"full case fold", "Straße", "strasse"},
		{"Latin marks, composed", "Café Crème", "cafe creme"},
		{"Latin marks, decomposed", "Cafe\u0301", "cafe"},
		{"Kannada vowel signs and virama stay", "ಚರ್ಚ್ ಬೀದಿ", "ಚರ್ಚ್ ಬೀದಿ"},
		{"Devanagari signs stay", "कब्बन पार्क", "कब्बन पार्क"},
		{"Devanagari nukta has one form", "\u0958\u093f\u0932\u093e", "\u0915\u093c\u093f\u0932\u093e"},
		{"invisible joiners vanish", "ಲಾಲ್\u200cಬಾಗ್\u200d", "ಲಾಲ್ಬಾಗ್"},
		{"Kannada digits", "ಇಂದಿರಾನಗರ ೧ನೇ ಹಂತ", "ಇಂದಿರಾನಗರ 1ನೇ ಹಂತ"},
		{"Devanagari digits", "५६०००१", "560001"},
		{"danda is punctuation", "राम। नगर", "राम नगर"},
		{"nothing searchable", " .,-!' ", ""},
	} {
		if got := Normalize(c.in); got != c.out {
			t.Errorf("%s: %q gave %q, want %q", c.name, c.in, got, c.out)
		} else if again := Normalize(got); again != got {
			t.Errorf("%s: not stable: %q", c.name, again)
		}
	}
}

// decoded is read by this test's own decoder, written from the package comment,
// so a reader and writer that agree on a different format still fail.
type decoded struct {
	Rows     []Row // Names holds labels by language; Context holds the secondary text
	Keys     []string
	Posts    [][]uint32
	Tables   map[string]table
	Overture []string
	Words    map[string][]string // by first letter and length of the sound, "k5": "sound=word"
	Places   map[string][]uint32 // the rows on the map by "south,west/group", hundredths of a degree and the group's number
}
type table struct {
	National []uint32
	Cells    map[uint32][]uint32
}

func decode(t *testing.T, dir string) decoded {
	t.Helper()
	raw, e := os.ReadFile(filepath.Join(dir, IndexFile))
	if e != nil {
		t.Fatal(e)
	}
	le := binary.LittleEndian
	if len(raw) < 112 || string(raw[:8]) != "MAPSUG04" {
		t.Fatal("header")
	}
	var count [4]int
	for i := range count {
		count[i] = int(le.Uint32(raw[8+4*i:]))
	}
	var at [11]uint64
	for i := range at {
		at[i] = le.Uint64(raw[24+8*i:])
		if i > 0 && at[i] < at[i-1] {
			t.Fatal("sections out of order")
		}
	}
	if at[0] != 112 || at[10] != uint64(len(raw)) || at[1]-at[0] != uint64(24*count[0]) || at[3]-at[2] != uint64(16*count[2]) || at[6]-at[5] != uint64(8*count[3]) || count[2] != (count[1]+15)/16 {
		t.Fatal("section sizes", at, count)
	}
	section := func(i int) []byte { return raw[at[i]:at[i+1]] }
	number := func(b *[]byte) uint64 {
		v, n := binary.Uvarint(*b)
		if n <= 0 {
			t.Fatal("uvarint")
		}
		*b = (*b)[n:]
		return v
	}
	text := func(b *[]byte) string {
		n := number(b)
		s := string((*b)[:n])
		*b = (*b)[n:]
		return s
	}
	fixed := func(b *[]byte) uint32 { v := le.Uint32(*b); *b = (*b)[4:]; return v }
	d := decoded{Tables: map[string]table{}}
	kinds := map[byte]string{'N': "node", 'W': "way", 'R': "relation"}
	rest := section(1)
	for i := range count[0] {
		b := section(0)[24*i:]
		if le.Uint32(b[12:]) != 0 || le.Uint64(b[16:]) != uint64(len(section(1))-len(rest)) {
			t.Fatal("row", i)
		}
		r := Row{Lon: float64(int32(le.Uint32(b))) / 1e7, Lat: float64(int32(le.Uint32(b[4:]))) / 1e7, Importance: float64(math.Float32frombits(le.Uint32(b[8:]))), Names: map[string]string{}}
		kind := rest[0]
		rest = rest[1:]
		if kind == 'O' {
			r.ID = "overture:" + uuidText(rest[:16])
			rest = rest[16:]
		} else {
			r.ID = fmt.Sprintf("osm:%s:%d", kinds[kind], number(&rest))
		}
		r.Category = text(&rest)
		r.Context = []string{text(&rest)}
		last := ""
		for n := range number(&rest) {
			lang := text(&rest)
			if n > 0 && lang <= last {
				t.Fatal("label order")
			}
			last = lang
			r.Names[lang] = text(&rest)
		}
		if kind == 'O' {
			r.Details = Details{text(&rest), text(&rest), text(&rest), text(&rest), text(&rest)}
		}
		d.Rows = append(d.Rows, r)
	}
	if len(rest) != 0 {
		t.Fatal("record bytes left")
	}
	keys, posts, previous := section(3), section(4), ""
	for i := range count[1] {
		if i%16 == 0 {
			b := section(2)[i:]
			if le.Uint64(b) != uint64(len(section(3))-len(keys)) || le.Uint64(b[8:]) != uint64(len(section(4))-len(posts))/4 {
				t.Fatal("block", i/16)
			}
		}
		shared := number(&keys)
		if i%16 == 0 && shared != 0 {
			t.Fatal("block does not restart")
		}
		key := previous[:shared] + text(&keys)
		if i > 0 && key <= previous {
			t.Fatal("key order", previous, key)
		}
		previous = key
		list := []uint32{}
		for range number(&keys) {
			list = append(list, fixed(&posts))
		}
		if len(list) == 0 || !slices.IsSorted(list) {
			t.Fatal("postings of", key)
		}
		d.Keys, d.Posts = append(d.Keys, key), append(d.Posts, list)
	}
	if len(keys) != 0 || len(posts) != 0 {
		t.Fatal("key bytes left")
	}
	rest = section(6)
	last := ""
	for i := range count[3] {
		if le.Uint64(section(5)[8*i:]) != uint64(len(section(6))-len(rest)) {
			t.Fatal("table directory", i)
		}
		prefix := text(&rest)
		if prefix <= last {
			t.Fatal("table order")
		}
		last = prefix
		nation, cells := number(&rest), number(&rest)
		one := table{Cells: map[uint32][]uint32{}}
		for range nation {
			one.National = append(one.National, fixed(&rest))
		}
		var cell, end []uint32
		for n := range cells {
			cell, end = append(cell, fixed(&rest)), append(end, fixed(&rest))
			if n > 0 && (cell[n] <= cell[n-1] || end[n] <= end[n-1]) {
				t.Fatal("cell order")
			}
		}
		from := uint32(0)
		for n := range cell {
			for ; from < end[n]; from++ {
				one.Cells[cell[n]] = append(one.Cells[cell[n]], fixed(&rest))
			}
		}
		d.Tables[prefix] = one
	}
	if len(rest) != 0 {
		t.Fatal("table bytes left")
	}
	rest = section(7)
	previous = ""
	for len(rest) > 0 {
		id := d.Rows[fixed(&rest)].ID
		if !strings.HasPrefix(id, "overture:") || id <= previous {
			t.Fatal("overture order", id)
		}
		previous = id
		d.Overture = append(d.Overture, id)
	}
	ends := section(8)
	rest = ends[4*26*32:]
	size := len(rest)
	d.Words = map[string][]string{}
	for i := range 26 * 32 {
		for end := int(le.Uint32(ends[4*i:])); size-len(rest) < end; {
			spoken := string(rest[:i%32+1])
			rest = rest[i%32+1:]
			word := text(&rest)
			if spoken[0] != byte('a'+i/32) || word == spoken {
				t.Fatal("word group", i, spoken, word)
			}
			group := fmt.Sprintf("%c%d", 'a'+i/32, i%32+1)
			d.Words[group] = append(d.Words[group], spoken+"="+word)
		}
	}
	if len(rest) != 0 {
		t.Fatal("word bytes left")
	}
	rest = section(9)
	spans, from, before := rest[4:], uint32(0), uint32(0)
	size = int(fixed(&rest))
	rest = rest[8*size:]
	d.Places = map[string][]uint32{}
	for i := range size {
		k, end := le.Uint32(spans[8*i:]), le.Uint32(spans[8*i+4:])
		if i > 0 && k <= before || end <= from {
			t.Fatal("place order", i)
		}
		cell := int(k / 16)
		name := fmt.Sprintf("%d,%d/%d", 500+cell/3200, 6700+cell%3200, k%16)
		for before = k; from < end; from++ {
			d.Places[name] = append(d.Places[name], fixed(&rest))
		}
	}
	if len(rest) != 0 {
		t.Fatal("place bytes left")
	}
	return d
}

func uuidText(b []byte) string {
	return fmt.Sprintf("%x-%x-%x-%x-%x", b[:4], b[4:6], b[6:8], b[8:10], b[10:16])
}

func formatRows() []Row {
	return []Row{
		{ID: "osm:way:2", Category: "tourism:hotel", Importance: .125, Lon: 77.5, Lat: 13,
			Names: map[string]string{"name": "Road House", "name:kn": "ರಸ್ತೆ ಮನೆ", "name:etymology:wikidata": "Q1001", "ref": "NH 44", "name:left": "Left"}, Context: []string{"Hebbal", "Bengaluru", "Karnataka"}},
		{ID: "osm:relation:9007199254740993", Category: "highway:primary", Importance: .25, Lon: 77.6063, Lat: 12.9752,
			Names: map[string]string{"name": "Mahatma Gandhi Road", "alt_name": "M G Road;Parade"}, Context: []string{"Bengaluru", "Bengaluru", "", "Karnataka"}},
	}
}

func TestFormat(t *testing.T) {
	dir, m := build(t, Options{}, formatRows()...)
	d := decode(t, dir)
	rows := []Row{
		{ID: "osm:relation:9007199254740993", Category: "highway:primary", Importance: .25, Lon: 77.6063, Lat: 12.9752, Names: map[string]string{"": "Mahatma Gandhi Road"}, Context: []string{"Bengaluru, Karnataka"}},
		{ID: "osm:way:2", Category: "tourism:hotel", Importance: .125, Lon: 77.5, Lat: 13, Names: map[string]string{"": "Road House", "kn": "ರಸ್ತೆ ಮನೆ"}, Context: []string{"Hebbal, Bengaluru, Karnataka"}},
	}
	if !reflect.DeepEqual(d.Rows, rows) {
		t.Errorf("rows\n got %+v\nwant %+v", d.Rows, rows)
	}
	// posting = row<<1 | suffix. "mg road" is the spelled-out initials joined.
	keys := []string{"g road", "gandhi road", "house", "m g road", "mahatma gandhi road", "mg road", "parade", "road", "road house", "ಮನೆ", "ರಸ್ತೆ ಮನೆ"}
	posts := [][]uint32{{1}, {1}, {3}, {0}, {0}, {0}, {0}, {1}, {2}, {3}, {2}}
	if !slices.Equal(d.Keys, keys) || !reflect.DeepEqual(d.Posts, posts) || len(d.Tables) != 0 {
		t.Errorf("keys %q\npostings %v\ntables %v", d.Keys, d.Posts, d.Tables)
	}
	// Words of the initials, of other scripts and of "name:left" are not there.
	if words := (map[string][]string{"g6": {"gandhi="}, "h5": {"house="}, "m7": {"mahatma="}, "p6": {"parade="}, "r4": {"road="}}); !reflect.DeepEqual(d.Words, words) {
		t.Errorf("words %v", d.Words)
	}
	// The hotel is of the sixth group; a road is of none.
	if places := (map[string][]uint32{"1300,7750/6": {1}}); !reflect.DeepEqual(d.Places, places) {
		t.Errorf("places %v", d.Places)
	}
	raw, _ := os.ReadFile(filepath.Join(dir, IndexFile))
	expected := Manifest{Identity: identity, IndexRecipe: Recipe(), IndexSHA: digestOf(raw), Bytes: int64(len(raw)), RowsRead: 2, Rows: 2, Keys: 11, Postings: 11, Words: 5, BuildSeconds: m.BuildSeconds, PeakRSSBytes: m.PeakRSSBytes}
	if m != expected || m.BuildSeconds <= 0 || m.PeakRSSBytes < 1<<20 || len(m.IndexRecipe) != 64 {
		t.Errorf("manifest %+v", m)
	}
	var stored Manifest
	text, _ := os.ReadFile(filepath.Join(dir, ManifestFile))
	strict := json.NewDecoder(bytes.NewReader(text))
	strict.DisallowUnknownFields()
	if e := strict.Decode(&stored); e != nil || stored != m {
		t.Errorf("stored manifest %v %+v", e, stored)
	}
}

const truffles, truffles2 = "overture:0000049d-5431-44b2-8711-a2a83cd4d597", "overture:ffff049d-5431-44b2-8711-a2a83cd4d597"

func overtureRows() []Row {
	return []Row{
		{ID: truffles2, Category: "overture:casual_eatery", Importance: .009, Lon: 77.61, Lat: 12.93, Names: map[string]string{"name": "Truffles"}, Context: []string{"5th Block", "Bengaluru"}},
		{ID: truffles, Category: "amenity:cafe", Importance: .009, Lon: 77.60, Lat: 12.97, Names: map[string]string{"name": "Truffles", "name:hi": "ट्रफल्स"}, Context: []string{"St Marks Road", "Bengaluru", "Karnataka"},
			Details: Details{"22, St Marks Road", "Bengaluru", "Karnataka", "560001", "https://truffles.example/"}},
	}
}

func buildBoth(t testing.TB, o Options, rows ...Row) string {
	t.Helper()
	dir := directory(t)
	both := identity
	both.Overture = strings.Repeat("e", 64)
	if m, e := Build(ctx, dir, both, feed(rows), o); e != nil || m.OvertureRows != 2 {
		t.Fatal("build:", e, m)
	}
	return dir
}

func TestOverturePlaces(t *testing.T) {
	dir := buildBoth(t, Options{}, append(overtureRows(), place(1, "Truffles Lane", .3, 77.6, 12.97))...)
	if d := decode(t, dir); !slices.Equal(d.Overture, []string{truffles, truffles2}) {
		t.Error("id section", d.Overture)
	}
	x, e := Open(ctx, pinned(t, dir))
	if e != nil {
		t.Fatal(e)
	}
	defer x.Close()
	want(t, "typed", ids(t, x, Query{Text: "truff", Bias: &[2]float64{77.6, 12.97}}), "osm:node:1", truffles, truffles2)
	first := overtureRows()[1]
	expected := Place{Item{Kind: "place", ID: truffles, Label: "ट्रफल्स", Secondary: "St Marks Road, Bengaluru, Karnataka", Category: "amenity:cafe", Group: "food", Point: [2]float64{77.6, 12.97}, Match: MatchExact}, first.Details}
	if p, ok, e := x.Place(truffles, []string{"hi"}); e != nil || !ok || p != expected {
		t.Errorf("place %v %v %+v", ok, e, p)
	}
	for _, id := range []string{"osm:node:1", "overture:0000049d-5431-44b2-8711-a2a83cd4d598", "overture:0", strings.ToUpper(truffles), ""} {
		if p, ok, e := x.Place(id, nil); e != nil || ok || p != (Place{}) {
			t.Errorf("%q: %v %v %+v", id, ok, e, p)
		}
	}
	found, e := x.Places(ctx, Query{Text: "Truffles", Limit: 5, Bias: &[2]float64{77.61, 12.93}, Languages: []string{"en"}})
	if e != nil || len(found) != 3 || found[0].ID != "osm:node:1" || found[0].Label != "Truffles Lane" || found[0].Details != (Details{}) ||
		found[1].ID != truffles2 || found[2].ID != truffles || found[2].Details != first.Details {
		t.Errorf("a search gives the places of both sources, best first: %v %+v", e, found)
	}
	if found, e = x.Places(ctx, Query{Text: "truffles", Limit: 1}); e != nil || len(found) != 1 {
		t.Error("limit", e, found)
	}
	if found, e = x.Places(ctx, Query{Text: strings.Repeat("long ", 20), Limit: 5}); e != nil || len(found) != 0 {
		t.Error("a query longer than any key finds nothing", e, found)
	}
	x.Close()
	street := place(2, "Truffles Road", .9, 77.6, 12.97)
	street.Category = "highway:residential"
	x = open(t, Options{}, street, place(3, "Truffles Park", .1, 77.6, 12.97))
	if found, e = x.Places(ctx, Query{Text: "truffles", Limit: 5}); e != nil || len(found) != 1 || found[0].ID != "osm:node:3" {
		t.Error("streets are left to the engine", e, found)
	}
	x.Close()
	if _, _, e := x.Place(truffles, nil); !errors.Is(e, ErrUnavailable) {
		t.Error("a closed index answered")
	}
}

func fixture(t testing.TB) []Row {
	t.Helper()
	f, e := os.Open("../../tests/fixtures/suggest/rows.ndjson")
	if e != nil {
		t.Fatal(e)
	}
	defer f.Close()
	rows := []Row{}
	for lines := bufio.NewScanner(f); lines.Scan(); {
		var r struct {
			ID         string
			Category   string
			Importance float64
			Point      [2]float64
			Names      map[string]string
			Context    []string
		}
		if e := json.Unmarshal(lines.Bytes(), &r); e != nil {
			t.Fatal(e)
		}
		row := Row{ID: r.ID, Category: r.Category, Importance: r.Importance, Lon: r.Point[0], Lat: r.Point[1], Names: r.Names, Context: r.Context}
		rows = append(rows, row)
	}
	if len(rows) < 100 {
		t.Fatal("fixture rows missing")
	}
	return rows
}

func TestSameRowsGiveTheSameFile(t *testing.T) {
	rows := fixture(t)
	_, first := build(t, Options{ScanLimit: 20}, rows...)
	slices.Reverse(rows)
	dir, second := build(t, Options{ScanLimit: 20}, rows...)
	if first.IndexSHA != second.IndexSHA {
		t.Error("row order changed the file")
	}
	decode(t, dir)
}

func TestCorpus(t *testing.T) {
	var corpus struct {
		Entries []struct {
			Q        string
			Bias     [2]float64
			Expected []string `json:"expected_ids_in_top_k"`
			K        int
		}
	}
	raw, e := os.ReadFile("../../tests/fixtures/suggest/queries.json")
	if e != nil || json.Unmarshal(raw, &corpus) != nil || len(corpus.Entries) < 30 {
		t.Fatal("corpus", e)
	}
	pins := func(code string) (float64, float64, string, bool) { return 77.6, 12.97, "Bengaluru", code == "560001" }
	for name, o := range map[string]Options{"scanned": {}, "tables": {ScanLimit: 20}} {
		x := open(t, o, fixture(t)...)
		for _, c := range corpus.Entries {
			items, e := x.Suggest(ctx, Query{Text: c.Q, Bias: &c.Bias, Limit: c.K}, pins)
			if e != nil || !slices.ContainsFunc(items, func(i Item) bool { return slices.Contains(c.Expected, i.ID) }) {
				t.Errorf("%s: %q not in the first %d: %v %+v", name, c.Q, c.K, e, items)
			}
		}
	}
}

func TestRanking(t *testing.T) {
	at := func(r Row, category string) Row { r.Category = category; return r }
	centre := &[2]float64{77.6, 13}
	const degrees25km = 25 / 111.195
	for _, c := range []struct {
		name     string
		q        string
		bias     *[2]float64
		rows     []Row
		expected []string
	}{
		{"exact, then name start, then later word", "park", nil, []Row{place(1, "Cubbon Park", .1, 77.6, 13), place(2, "Park Lane", .1, 77.6, 13), place(3, "Park", .1, 77.6, 13)}, []string{"osm:node:3", "osm:node:2", "osm:node:1"}},
		{"importance decides equal matches", "park", nil, []Row{place(1, "Park A", .1, 77.6, 13), place(2, "Park B", .3, 77.6, 13)}, []string{"osm:node:2", "osm:node:1"}},
		{"score is a product: .25*.45 beats .5*.15", "park", nil, []Row{place(1, "Park Lane", .1, 77.6, 13), place(2, "Cubbon Park", .4, 77.6, 13)}, []string{"osm:node:2", "osm:node:1"}},
		{"without a bias the important one leads", "park", nil, []Row{place(1, "Park", .1, 77.6, 13), place(2, "Park", .25, 77.6, 13.45)}, []string{"osm:node:2", "osm:node:1"}},
		{"with a bias the near one leads", "park", centre, []Row{place(1, "Park", .1, 77.6, 13), place(2, "Park", .25, 77.6, 13.45)}, []string{"osm:node:1", "osm:node:2"}},
		{"25 km halves: .19/2 loses to .10", "park", centre, []Row{place(1, "Park", .05, 77.6, 13), place(2, "Park", .14, 77.6, 13+degrees25km)}, []string{"osm:node:1", "osm:node:2"}},
		{"25 km halves: .21/2 beats .10", "park", centre, []Row{place(1, "Park", .05, 77.6, 13), place(2, "Park", .16, 77.6, 13+degrees25km)}, []string{"osm:node:2", "osm:node:1"}},
		{"a local POI beats a distant street", "park", centre, []Row{place(1, "Park", .00001, 77.6, 13), place(2, "Park", .2, 77.6, 15.7)}, []string{"osm:node:1", "osm:node:2"}},
		{"ties: shorter label, then type, then id", "park", nil, []Row{
			{ID: "osm:relation:1", Category: "a:a", Lon: 77.6, Lat: 13, Names: map[string]string{"name": "Park A"}},
			{ID: "osm:way:1", Category: "a:b", Lon: 77.6, Lat: 13, Names: map[string]string{"name": "Park A"}},
			at(place(12, "Park A", 0, 77.6, 13), "a:c"), at(place(3, "Park A", 0, 77.6, 13), "a:d"), place(1, "Park AA", 0, 77.6, 13),
		}, []string{"osm:node:3", "osm:node:12", "osm:way:1", "osm:relation:1", "osm:node:1"}},
		{"one row matched twice appears once, at its best", "park", nil, []Row{
			{ID: "osm:node:1", Category: "a:a", Importance: .1, Lon: 77.6, Lat: 13, Names: map[string]string{"name": "Old Park", "alt_name": "Park Side; Park"}},
			place(2, "Park Lane", .2, 77.6, 13)}, []string{"osm:node:1", "osm:node:2"}},
		{"a word is matched from its start only", "ark", nil, []Row{place(1, "Park", .1, 77.6, 13)}, nil},
	} {
		want(t, c.name, ids(t, open(t, Options{}, c.rows...), Query{Text: c.q, Bias: c.bias}), c.expected...)
	}
}

func TestDuplicatesCollapse(t *testing.T) {
	segment := func(id int64, importance, lat float64, category, context string, extra map[string]string) Row {
		names := map[string]string{"name": "Church Street"}
		for k, v := range extra {
			names[k] = v
		}
		return Row{ID: fmt.Sprint("osm:way:", id), Category: category, Importance: importance, Lon: 77.6, Lat: lat, Names: names, Context: []string{context}}
	}
	// A street is many ways: same name, category, context and 0.5° cell is one item.
	// Anything else must also share a 0.05° cell, so two villages stay two.
	x := open(t, Options{},
		segment(9, .1, 12.97, "highway:residential", "Bengaluru", map[string]string{"old_name": "Chapel Lane"}),
		segment(4, .1, 12.76, "highway:residential", "Bengaluru", nil),
		segment(2, .05, 12.97, "highway:residential", "Bengaluru", nil),
		segment(5, .1, 12.97, "highway:residential", "Hassan", nil),
		segment(6, .1, 12.97, "place:village", "Bengaluru", nil),
		segment(7, .1, 12.971, "place:village", "Bengaluru", nil),
		segment(8, .1, 12.76, "place:village", "Bengaluru", nil))
	got := ids(t, x, Query{Text: "church"})
	want(t, "kept", got, "osm:way:4", "osm:way:5", "osm:way:6", "osm:way:8")
	want(t, "the kept way answers to every segment's names", ids(t, x, Query{Text: "chapel"}), "osm:way:4")
	if m := x.Manifest(); m.RowsRead != 7 || m.Rows != 4 || m.RowsSkipped != 0 {
		t.Errorf("counts %+v", m)
	}
}

func TestLocalityAfterTheName(t *testing.T) {
	home := func(id int64, name string, lon, lat float64, context ...string) Row {
		return Row{ID: fmt.Sprint("osm:way:", id), Category: "landuse:residential", Importance: .01, Lon: lon, Lat: lat, Names: map[string]string{"name": name}, Context: context}
	}
	rows := []Row{
		home(1, "Dream Acres", 77.70, 12.93, "Panathur Rd", "Bengaluru"),
		home(2, "Dream Acres", 77.50, 13.05, "Yelahanka", "Bengaluru"),
		home(3, "Palm Meadows", 77.751, 12.961, "Ramagondanahalli", "Bengaluru"),
		place(4, "Whitefield", .16, 77.75, 12.97),
	}
	for name, o := range map[string]Options{"scanned": {}, "tables": {ScanLimit: 1}} {
		x := open(t, o, rows...)
		for _, c := range []struct {
			q        string
			expected []string
		}{
			{"dream acres panathur", []string{"osm:way:1"}},
			{"dream acres pana", []string{"osm:way:1"}},                    // still typing
			{"dream acres panathur bengaluru", []string{"osm:way:1"}},      // every further word
			{"palm meadows whitefield", []string{"osm:way:3"}},             // near a place of that name
			{"dream acres panathur road bangalore", []string{"osm:way:1"}}, // Rd and Bengaluru in the address
			{"dream acres whitefield", nil},                                // neither says so
			{"dream acres panathur hubli", nil},
		} {
			want(t, name+": "+c.q, ids(t, x, Query{Text: c.q}), c.expected...)
		}
	}
	dir := buildBoth(t, Options{}, overtureRows()...)
	x, e := Open(ctx, pinned(t, dir))
	if e != nil {
		t.Fatal(e)
	}
	defer x.Close()
	found, e := x.Places(ctx, Query{Text: "truffles 5th block", Limit: 5})
	if e != nil || len(found) != 1 || found[0].ID != truffles2 {
		t.Errorf("a search with the locality: %v %+v", e, found)
	}
}

// A home comes before a place that is only named after it, unless the typed words ask for that place.
func TestHomeBeforeAPlaceInsideIt(t *testing.T) {
	row := func(id int64, name, category string, importance, lon float64, context ...string) Row {
		return Row{ID: fmt.Sprint("osm:node:", id), Category: category, Importance: importance, Lon: lon, Lat: 13, Names: map[string]string{"name": name}, Context: context}
	}
	gachibowli := row(9, "Gachibowli", "place:suburb", .5, 77.6)
	x := open(t, Options{},
		row(1, "Roast | My Home Bhooja", "amenity:cafe", .9, 77.627, "My Home Bhooja"), // 2.9 km from the suburb's point
		row(2, "My Home Bhooja", "landuse:residential", .01, 77.6295),                  // 3.2 km: beyond it
		row(3, "My Home Bhooja", "landuse:residential", .01, 77.9),                     // another, far from the cafe
		row(4, "Club Gym @Orange County", "overture:gym", .9, 77.7001),
		row(5, "Orange County", "landuse:residential", .01, 77.7),
		row(6, "Orange County Pharmacy", "amenity:pharmacy", .8, 77.75), // 5 km from that society
		gachibowli)
	want(t, "the society the cafe is in passes with it, and first", ids(t, x, Query{Text: "my home bhooja gachibowli"}), "osm:node:2", "osm:node:1")
	want(t, "no room is taken from the answer", ids(t, x, Query{Text: "my home bhooja gachibowli", Limit: 1}), "osm:node:2")
	want(t, "the name alone", ids(t, x, Query{Text: "orange county"}), "osm:node:6", "osm:node:5", "osm:node:4")

	// The full search orders its merged answer by the same rule.
	gym, society := Item{ID: "gym", Label: "Club Gym @Orange County", Category: "overture:gym", Point: [2]float64{77.7001, 13}},
		Item{ID: "society", Label: "Orange County", Category: "landuse:residential", Point: [2]float64{77.7, 13}}
	for typed, first := range map[string]string{"orange county": "society", "Orange County, Gachibowli": "society",
		"orange county gym": "gym", "orange county cl": "gym", "club gym orange county": "gym", "orange": "gym"} {
		list := []Item{gym, society}
		HomesFirst(list, func(i Item) Item { return i }, typed)
		if list[0].ID != first {
			t.Errorf("%q: %v", typed, list)
		}
	}
}

func TestOneHomeOnce(t *testing.T) {
	at := func(id int64, category string, lon float64) Row {
		r := place(id, "Green Park", .1-float64(id)/1000, lon, 13)
		r.Category, r.Context = category, []string{fmt.Sprint("context ", id)}
		return r
	}
	x := open(t, Options{},
		at(1, "landuse:residential", 77.6),
		at(2, "building:apartments", 77.601),          // the same society again, 100 m away
		at(3, "overture:real_estate_service", 77.604), // and 400 m away
		at(4, "railway:station", 77.6),                // another thing with the name
		at(5, "shop:supermarket", 77.6),
		at(6, "landuse:residential", 77.65)) // another society of the name, 5 km off
	want(t, "one row for the society", ids(t, x, Query{Text: "green park"}), "osm:node:1", "osm:node:4", "osm:node:5", "osm:node:6")
	want(t, "a repeat takes no place in a short list", ids(t, x, Query{Text: "green park", Limit: 2}), "osm:node:1", "osm:node:4")
}

func TestOneObjectIsOneItem(t *testing.T) {
	hotel, sight := place(1, "Palace Hotel", .1, 77.6, 13), place(1, "Palace Museum", .2, 77.6, 13)
	hotel.Category, sight.Category = "tourism:hotel", "historic:palace"
	x := open(t, Options{}, hotel, sight, place(2, "Palace Road", .05, 77.6, 13))
	want(t, "once", ids(t, x, Query{Text: "palace"}), "osm:node:1", "osm:node:2")
	want(t, "the dropped row's name still finds it", ids(t, x, Query{Text: "palace hotel"}), "osm:node:1")
}

func TestTablesKeepLocalPlaces(t *testing.T) {
	rows := []Row{}
	for i := range int64(40) { // far, important, one per 0.5° cell or closer
		rows = append(rows, place(100+i, fmt.Sprintf("Road %c%c", 'a'+i/26, 'a'+i%26), .5, 80+float64(i%8), 22+float64(i/8)))
	}
	rows = append(rows, place(1, "Road Local", .1, 77.51, 13.01)) // across a cell edge from the bias
	dir, m := build(t, Options{ScanLimit: 40}, rows...)
	d := decode(t, dir)
	// "r", "ro", "roa", "road", "road " and nothing else match more than 40 postings.
	prefixes := []string{}
	for p, one := range d.Tables {
		prefixes = append(prefixes, p)
		if len(one.National) != TopK || slices.Contains(one.National, 40<<1) {
			t.Errorf("%q national %v", p, one.National)
		}
		// lat 13.01 is row 16, lon 77.51 column 21; row 40 is the least important
		if !slices.Equal(one.Cells[16*64+21], []uint32{40 << 1}) {
			t.Errorf("%q cells %v", p, one.Cells)
		}
	}
	slices.Sort(prefixes)
	if !slices.Equal(prefixes, []string{"r", "ro", "roa", "road", "road "}) || m.Tables != 5 {
		t.Errorf("tables %q", prefixes)
	}
	x := open(t, Options{ScanLimit: 40}, rows...)
	if got := ids(t, x, Query{Text: "road", Bias: &[2]float64{77.49, 12.99}}); len(got) == 0 || got[0] != "osm:node:1" {
		t.Error("a national top list hid the local place", got)
	}
	want(t, "unbiased", ids(t, x, Query{Text: "road", Limit: 2}), "osm:node:100", "osm:node:101")
	want(t, "longer prefix is scanned", ids(t, x, Query{Text: "road l"}), "osm:node:1")
	// A table cut inside a character could never be asked for.
	kannada := []Row{}
	for i := range int64(5) {
		kannada = append(kannada, place(1+i, "ರಸ್ತೆ "+string(rune('ಅ'+i)), .1, 77.6, 13))
	}
	dir, _ = build(t, Options{ScanLimit: 4}, kannada...)
	for p := range decode(t, dir).Tables {
		if strings.ToValidUTF8(p, "?") != p {
			t.Errorf("table prefix %q splits a character", p)
		}
	}
}

func TestLabelsFallBackWithoutChangingIdentity(t *testing.T) {
	x := open(t, Options{},
		Row{ID: "osm:node:1", Category: "place:suburb", Importance: .1, Lon: 77.6, Lat: 13, Names: map[string]string{"name": "ಹಲಸೂರು", "name:en": "Halasuru", "name:hi": "हलसूरु", "old_name": "Ulsoor"}, Context: []string{"halasuru", "Bengaluru"}},
		Row{ID: "osm:node:2", Category: "place:suburb", Importance: .1, Lon: 77.6, Lat: 13, Names: map[string]string{"name:kn": "ದೊಮ್ಮಲೂರು", "name:ta": "டோம்லூர்"}})
	for _, c := range []struct {
		q, label string
		langs    []string
	}{
		{"ulsoor", "ಹಲಸೂರು", nil}, {"ulsoor", "Halasuru", []string{"en"}}, {"ಹಲ", "Halasuru", []string{"en"}},
		{"ulsoor", "हलसूरु", []string{"ta", "hi", "en"}}, {"ulsoor", "ಹಲಸೂರು", []string{"ta"}},
		{"ದೊಮ್ಮ", "ದೊಮ್ಮಲೂರು", []string{"en"}}, // no name tag: the first language in order
	} {
		items, e := x.Suggest(ctx, Query{Text: c.q, Limit: 1, Languages: c.langs}, nil)
		if e != nil || len(items) != 1 || items[0].Label != c.label || items[0].Kind != "place" || items[0].Category != "place:suburb" || items[0].Point != [2]float64{77.6, 13} {
			t.Errorf("%q %v: %v %+v", c.q, c.langs, e, items)
		} else if c.q != "ದೊಮ್ಮ" && (items[0].ID != "osm:node:1" || items[0].Secondary != "Bengaluru") {
			t.Errorf("identity or secondary changed with the language: %+v", items[0])
		}
	}
}

func TestPINCodesAndCoordinates(t *testing.T) {
	x := open(t, Options{}, place(1, "560001 Layout", .1, 77.6, 13), place(2, "12 Main 77", .1, 77.6, 13))
	pins := func(code string) (float64, float64, string, bool) {
		return 77.61, 12.98, "Bengaluru G.P.O.", code == "560001"
	}
	pin := Item{Kind: "pin_code", ID: "pin:560001", Label: "560001", Secondary: "Bengaluru G.P.O.", Point: [2]float64{77.61, 12.98}, Match: MatchExact}
	point := func(label string) Item {
		return Item{Kind: "coordinate", ID: "lonlat:77.6063,12.9752", Label: label, Point: [2]float64{77.6063, 12.9752}, Match: MatchExact}
	}
	for _, c := range []struct {
		q     string
		first *Item
		total int
	}{
		{"560001", &pin, 2}, {" ೫೬೦೦೦೧ ", &pin, 2}, {"560002", nil, 0}, {"56000", nil, 1},
		{"12.9752, 77.6063", ptr(point("12.9752, 77.6063")), 1},
		{"77.6063,12.9752", ptr(point("77.6063, 12.9752")), 1},
		{"12.9752 77.6063", ptr(point("12.9752, 77.6063")), 1},
		{"latlon:12.9752,77.6063", ptr(point("12.9752, 77.6063")), 1},
		{"lonlat:77.6063,12.9752", ptr(point("77.6063, 12.9752")), 1},
		{"12 77", nil, 0},            // two whole numbers without a comma are text
		{"51.5074, -0.1278", nil, 0}, // outside India
		{"latlon:51.5074,-0.1278", nil, 0},
		{"12.9752, 77.6063, 1", nil, 0},
		{"12.9752,", nil, 0},
	} {
		items, e := x.Suggest(ctx, Query{Text: c.q, Limit: 5}, pins)
		if e != nil || len(items) != c.total || c.first != nil && (len(items) == 0 || items[0] != *c.first) {
			t.Errorf("%q: %v %+v", c.q, e, items)
		}
	}
	if items, e := x.Suggest(ctx, Query{Text: "560001", Limit: 1}, pins); e != nil || len(items) != 1 || items[0] != pin {
		t.Error("the PIN code is not first within the limit", e, items)
	}
	if items, e := x.Suggest(ctx, Query{Text: "560001", Limit: 5}, nil); e != nil || len(items) != 1 || items[0].Kind != "place" {
		t.Error("a PIN code was invented without the directory", e, items)
	}
}

func ptr[T any](v T) *T { return &v }

func TestQueryLimits(t *testing.T) {
	x := open(t, Options{}, place(1, "Park", .1, 77.6, 13))
	for _, ok := range []string{strings.Repeat("a", 64), strings.Repeat(" ", 200) + "park", strings.Repeat("ಕ", 21)} {
		if items, e := x.Suggest(ctx, Query{Text: ok, Limit: 10}, nil); e != nil || items == nil {
			t.Errorf("refused %q: %v (no match must be an empty list)", ok, e)
		}
	}
	good := Query{Text: "park", Limit: 1}
	for name, change := range map[string]func(*Query){
		"empty":            func(q *Query) { q.Text = "" },
		"only punctuation": func(q *Query) { q.Text = " .-, " },
		"65 bytes":         func(q *Query) { q.Text = strings.Repeat("a", 65) },
		"22 Kannada runes": func(q *Query) { q.Text = strings.Repeat("ಕ", 22) },
		"257 raw bytes":    func(q *Query) { q.Text = strings.Repeat(" ", 253) + "park" },
		"grows by NFKC":    func(q *Query) { q.Text = strings.Repeat("\ufdfa", 10) },
		"invalid UTF-8":    func(q *Query) { q.Text = "par\xff" },
		"control":          func(q *Query) { q.Text = "par\x00k" },
		"limit 0":          func(q *Query) { q.Limit = 0 },
		"limit 11":         func(q *Query) { q.Limit = 11 },
		"NaN bias":         func(q *Query) { q.Bias = &[2]float64{math.NaN(), 13} },
		"infinite bias":    func(q *Query) { q.Bias = &[2]float64{77, math.Inf(1)} },
		"bias off the map": func(q *Query) { q.Bias = &[2]float64{77, 91} },
	} {
		q := good
		change(&q)
		if items, e := x.Suggest(ctx, q, nil); !errors.Is(e, ErrQuery) || items != nil {
			t.Errorf("%s: %v %v", name, e, items)
		}
	}
	for _, bias := range [][2]float64{{-0.1, 51.5}, {180, 90}, {-180, -90}, {99, 38}, {67, 5}} {
		if got := ids(t, x, Query{Text: "park", Bias: &bias}); len(got) != 1 {
			t.Error("a bias outside India must only rank", bias)
		}
	}
	stopped, cancel := context.WithCancel(ctx)
	cancel()
	if _, e := x.Suggest(stopped, good, nil); !errors.Is(e, context.Canceled) {
		t.Error("cancelled request", e)
	}
}

func TestOpenRefusesAnyOtherFile(t *testing.T) {
	refused := func(name string, damage func(dir string, c *Config)) {
		t.Helper()
		dir, _ := build(t, Options{}, formatRows()...)
		c := pinned(t, dir)
		for _, f := range []string{IndexFile, ManifestFile} {
			if e := os.Chmod(filepath.Join(dir, f), 0600); e != nil {
				t.Fatal(e)
			}
		}
		damage(dir, &c)
		if x, e := Open(ctx, c); !errors.Is(e, ErrUnavailable) || x != nil {
			t.Errorf("%s: opened (%v)", name, e)
		}
	}
	edit := func(dir, file string, change func([]byte) []byte) {
		t.Helper()
		path := filepath.Join(dir, file)
		raw, e := os.ReadFile(path)
		if e == nil {
			e = os.WriteFile(path, change(raw), 0600)
		}
		if e != nil {
			t.Fatal(e)
		}
	}
	// reseal makes every hash and size agree with a damaged index, so only its structure can refuse it.
	reseal := func(dir string, c *Config, change func([]byte) []byte) {
		t.Helper()
		edit(dir, IndexFile, change)
		raw, _ := os.ReadFile(filepath.Join(dir, IndexFile))
		edit(dir, ManifestFile, func(b []byte) []byte {
			var m Manifest
			if e := json.Unmarshal(b, &m); e != nil {
				t.Fatal(e)
			}
			m.IndexSHA, m.Bytes = digestOf(raw), int64(len(raw))
			b, _ = json.Marshal(m)
			return b
		})
		*c = pinned(t, dir)
	}
	last := func(b []byte) []byte { b[len(b)-1] ^= 1; return b }
	refused("one index bit", func(d string, c *Config) { edit(d, IndexFile, last) })
	refused("shorter index", func(d string, c *Config) { edit(d, IndexFile, func(b []byte) []byte { return b[:len(b)-1] }) })
	refused("longer index", func(d string, c *Config) { edit(d, IndexFile, func(b []byte) []byte { return append(b, 0) }) })
	refused("changed manifest", func(d string, c *Config) {
		edit(d, ManifestFile, func(b []byte) []byte { return append(b, ' ') })
	})
	refused("another pin", func(d string, c *Config) { c.ManifestSHA = strings.Repeat("0", 64) })
	refused("no pin", func(d string, c *Config) { c.ManifestSHA = "" })
	refused("relative directory", func(d string, c *Config) { c.Directory = "." })
	refused("missing index", func(d string, c *Config) { os.Remove(filepath.Join(d, IndexFile)) })
	refused("symlinked index", func(d string, c *Config) {
		os.Rename(filepath.Join(d, IndexFile), filepath.Join(d, "real"))
		os.Symlink(filepath.Join(d, "real"), filepath.Join(d, IndexFile))
	})
	refused("another index recipe", func(d string, c *Config) {
		edit(d, ManifestFile, func(b []byte) []byte {
			return bytes.Replace(b, []byte(Recipe()), []byte(strings.Repeat("c", 64)), 1)
		})
		*c = pinned(t, d)
	})
	refused("another format", func(d string, c *Config) {
		reseal(d, c, func(b []byte) []byte { b[7] = '2'; return b })
	})
	refused("only a header", func(d string, c *Config) { reseal(d, c, func(b []byte) []byte { return b[:112] }) })
	refused("section past the end", func(d string, c *Config) {
		reseal(d, c, func(b []byte) []byte { binary.LittleEndian.PutUint64(b[24+8*4:], 1<<40); return b })
	})
	refused("row count beyond its section", func(d string, c *Config) {
		reseal(d, c, func(b []byte) []byte { binary.LittleEndian.PutUint32(b[8:], 3); return b })
	})
}

// A hash proves the bytes, not that a buggy builder wrote sensible ones: damaged
// contents may give wrong answers or an error, but never a crash.
func TestDamagedContentsNeverPanic(t *testing.T) {
	dir := buildBoth(t, Options{ScanLimit: 1}, append(formatRows(), overtureRows()...)...)
	clean, _ := os.ReadFile(filepath.Join(dir, IndexFile))
	manifest, _ := os.ReadFile(filepath.Join(dir, ManifestFile))
	for at := 112; at < len(clean); at++ {
		other := directory(t)
		raw := bytes.Clone(clean)
		raw[at] = 0xff
		var m Manifest
		if e := json.Unmarshal(manifest, &m); e != nil {
			t.Fatal(e)
		}
		m.IndexSHA = digestOf(raw)
		text, _ := json.Marshal(m)
		if os.WriteFile(filepath.Join(other, IndexFile), raw, 0600) != nil || os.WriteFile(filepath.Join(other, ManifestFile), text, 0600) != nil {
			t.Fatal("write")
		}
		x, e := Open(ctx, pinned(t, other))
		if e != nil {
			continue
		}
		for _, q := range []string{"r", "road", "m", "ರ", "zz", "g road", "truffles", "trufles", "mahtma gandi"} {
			x.Suggest(ctx, Query{Text: q, Limit: 10, Bias: &[2]float64{77.6, 13}}, nil)
			x.Places(ctx, Query{Text: q, Limit: 10})
		}
		x.Place(truffles, nil)
		x.InView(ctx, Box{77.5, 12.9, 77.7, 13.1}, nil, 5, nil)
		x.Close()
	}
}

func TestChangedFileStopsAnswering(t *testing.T) {
	for name, damage := range map[string]func(path string) error{
		"same size, new contents": func(p string) error {
			f, e := os.OpenFile(p, os.O_WRONLY, 0)
			if e != nil {
				return e
			}
			defer f.Close()
			_, e = f.WriteAt([]byte{0}, 100)
			return errors.Join(e, os.Chtimes(p, time.Time{}, time.Now().Add(time.Second)))
		},
		"truncated": func(p string) error { return os.Truncate(p, 10) },
		"replaced": func(p string) error {
			raw, e := os.ReadFile(p)
			return errors.Join(e, os.WriteFile(p+".new", raw, 0600), os.Rename(p+".new", p))
		},
		"removed": os.Remove,
	} {
		for _, file := range []string{IndexFile, ManifestFile} {
			dir, _ := build(t, Options{}, formatRows()...)
			x, e := Open(ctx, pinned(t, dir))
			if e != nil {
				t.Fatal(e)
			}
			if x.Check() != nil {
				t.Fatal("unchanged file refused")
			}
			path := filepath.Join(dir, file)
			if e := errors.Join(os.Chmod(path, 0600), damage(path)); e != nil {
				t.Fatal(e)
			}
			if items, e := x.Suggest(ctx, Query{Text: "road", Limit: 1}, nil); !errors.Is(e, ErrUnavailable) || items != nil || !errors.Is(x.Check(), ErrUnavailable) {
				t.Errorf("%s %s still answers: %v %v", file, name, e, items)
			}
			x.Close()
		}
	}
	x := open(t, Options{}, formatRows()...)
	x.Close()
	x.Close()
	if _, e := x.Suggest(ctx, Query{Text: "road", Limit: 1}, nil); !errors.Is(e, ErrUnavailable) {
		t.Error("a closed index answered")
	}
}

func TestBuildRefusals(t *testing.T) {
	good := place(1, "Park", .1, 77.6, 13)
	for name, change := range map[string]func(*Row){
		"type":              func(r *Row) { r.ID = "osm:area:1" },
		"id":                func(r *Row) { r.ID = "osm:node:0" },
		"id spelling":       func(r *Row) { r.ID = "osm:node:01" },
		"short uuid":        func(r *Row) { r.ID = "overture:12" },
		"no Overture file":  func(r *Row) { r.ID = truffles },
		"details of OSM":    func(r *Row) { r.Details.City = "Bengaluru" },
		"NaN importance":    func(r *Row) { r.Importance = math.NaN() },
		"negative weight":   func(r *Row) { r.Importance = -.1 },
		"importance over 1": func(r *Row) { r.Importance = 1.1 },
		"NaN point":         func(r *Row) { r.Lat = math.NaN() },
		"category":          func(r *Row) { r.Category = "" },
		"invalid UTF-8":     func(r *Row) { r.Names = map[string]string{"name": "Par\xff"} },
	} {
		row := good
		change(&row)
		dir := directory(t)
		if _, e := Build(ctx, dir, identity, feed([]Row{row}), Options{}); !errors.Is(e, ErrInvalid) {
			t.Errorf("%s accepted: %v", name, e)
		}
		if _, e := os.Lstat(filepath.Join(dir, ManifestFile)); !errors.Is(e, os.ErrNotExist) {
			t.Errorf("%s left a manifest", name)
		}
	}
	london, unnamed, long := good, good, good
	london.ID, london.Lon, london.Lat = "osm:node:2", -.1, 51.5
	unnamed.ID, unnamed.Names = "osm:node:3", map[string]string{"alt_name": "Park Two", "ref": "7"}
	long.ID, long.Names = "osm:node:4", map[string]string{"name": strings.Repeat("park ", 60)}
	if _, m := build(t, Options{}, good, london, unnamed, long); m.RowsRead != 4 || m.RowsSkipped != 3 || m.Rows != 1 {
		t.Errorf("skipped rows not counted: %+v", m)
	}
	refuse := func(name string, want error, c context.Context, dir string, id Identity, rows func(func(Row) error) error) {
		t.Helper()
		if _, e := Build(c, dir, id, rows, Options{}); !errors.Is(e, want) {
			t.Errorf("%s: %v", name, e)
		}
	}
	refuse("no rows", ErrInvalid, ctx, directory(t), identity, feed(nil))
	refuse("no source identity", ErrInvalid, ctx, directory(t), Identity{}, feed([]Row{good}))
	refuse("missing directory", ErrInvalid, ctx, filepath.Join(directory(t), "none"), identity, feed([]Row{good}))
	lost := errors.New("connection lost")
	broken := directory(t)
	refuse("source failure", lost, ctx, broken, identity, func(yield func(Row) error) error { yield(good); return lost })
	stopped, cancel := context.WithCancel(ctx)
	cancel()
	refuse("cancelled", context.Canceled, stopped, broken, identity, feed([]Row{good}))
	if left, _ := os.ReadDir(broken); len(left) != 0 {
		t.Error("a failed build left files", left)
	}
	for _, file := range []string{IndexFile, ManifestFile} {
		dir := directory(t)
		if e := os.WriteFile(filepath.Join(dir, file), []byte("mine"), 0600); e != nil {
			t.Fatal(e)
		}
		refuse("existing "+file, ErrInvalid, ctx, dir, identity, feed([]Row{good}))
		if raw, _ := os.ReadFile(filepath.Join(dir, file)); string(raw) != "mine" {
			t.Error("overwrote", file)
		}
	}
}

func TestConcurrentQueries(t *testing.T) {
	x := open(t, Options{ScanLimit: 20}, fixture(t)...)
	expected := ids(t, x, Query{Text: "road"})
	var group sync.WaitGroup
	for range 8 {
		group.Go(func() {
			for range 50 {
				items, e := x.Suggest(ctx, Query{Text: "road", Limit: MaxLimit}, nil)
				if e != nil || len(items) != len(expected) || items[0].ID != expected[0] {
					t.Error("changed under load", e)
					return
				}
			}
		})
	}
	group.Wait()
}
