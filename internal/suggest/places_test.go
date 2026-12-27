package suggest

import (
	"errors"
	"fmt"
	"math"
	"math/rand"
	"os"
	"reflect"
	"slices"
	"strconv"
	"strings"
	"testing"
)

// Every kind that many places have is in a group, or is named as left out.
func TestKindsHaveAGroup(t *testing.T) {
	raw, e := os.ReadFile("testdata/kinds.tsv")
	if e != nil {
		t.Fatal(e)
	}
	out, common := LeftOut(), 0
	for line := range strings.Lines(string(raw)) {
		kind, count, ok := strings.Cut(strings.TrimSpace(line), "\t")
		if strings.HasPrefix(line, "#") {
			continue
		}
		if n, e := strconv.Atoi(count); !ok || e != nil || n <= 1000 {
			t.Fatal("line", line)
		}
		common++
		if (Group(kind) == "") != slices.Contains(out, kind) {
			t.Errorf("%s (%s places): group %q, left out %v", kind, count, Group(kind), slices.Contains(out, kind))
		}
	}
	if common < 250 {
		t.Error("kinds", common)
	}
	for kind, want := range map[string]string{"building:apartments": "homes", "overture:likely_home": "homes", "shop:bakery": "shops", "shop:optician": "health",
		"shop:anything_new": "shops", "office:ngo": "offices", "building:yes": "", "highway:residential": "", "": "", "*": ""} {
		if got := Group(kind); got != want {
			t.Errorf("%q: %q, want %q", kind, got, want)
		}
	}
	if len(groups) > keyGroups || len(Groups()) != 12 {
		t.Error("groups", groups)
	}
}

// The reader finds exactly what looking at every place finds: in number, in order, for any box and any groups.
func TestInViewAgainstEveryPlace(t *testing.T) {
	random := rand.New(rand.NewSource(20261227))
	kinds := []string{"building:apartments", "amenity:cafe", "shop:tea", "tourism:hotel", "place:suburb", "office:it"}
	rows := []Row{}
	for i := range 3000 {
		// Many points lie exactly on the edges of cells and boxes.
		lon, lat := 77.4+float64(random.Intn(3000))/10000, 12.8+float64(random.Intn(3000))/10000
		if i%3 == 0 {
			lon, lat = math.Round(lon*100)/100, math.Round(lat*100)/100
		}
		r := place(int64(i+1), fmt.Sprint("Place ", i), float64(3000-i)/4000, lon, lat)
		r.Category = kinds[random.Intn(len(kinds))]
		rows = append(rows, r)
	}
	x := open(t, Options{}, rows...)
	for n := range 300 {
		west, south := 77.39+float64(random.Intn(30))/100, 12.79+float64(random.Intn(30))/100
		box := Box{west, south, west + float64(1+random.Intn(25))/100, south + float64(1+random.Intn(25))/100}
		if n%2 == 0 {
			box.West, box.North = box.West+random.Float64()/200, box.North-random.Float64()/200
		}
		wanted, limit := [][]string{nil, {"homes"}, {"food", "shops"}, {"hotels"}, {"parks"}}[n%5], 1+random.Intn(MaxShown)
		expected, total := []string{}, 0
		for _, r := range rows { // best first already
			if g := Group(r.Category); g == "" || len(wanted) > 0 && !slices.Contains(wanted, g) ||
				r.Lon < box.West-1e-9 || r.Lon > box.East+1e-9 || r.Lat < box.South-1e-9 || r.Lat > box.North+1e-9 {
				continue
			}
			if total++; total <= limit {
				expected = append(expected, r.ID)
			}
		}
		got, count, e := x.InView(ctx, box, wanted, limit, nil)
		have := []string{}
		for _, p := range got {
			have = append(have, p.ID)
		}
		if e != nil || count != total || !slices.Equal(have, expected) {
			t.Fatalf("box %v groups %v limit %d: %d of %d, want %d of %d (%v)", box, wanted, limit, len(have), count, len(expected), total, e)
		}
	}
}

func TestInView(t *testing.T) {
	home := func(id int64, name, category string, lon float64) Row {
		r := place(id, name, .01, lon, 13.005)
		r.Category, r.Context = category, []string{"Pai Layout", "Bengaluru"}
		return r
	}
	hindi := home(4, "Lake View", "building:apartments", 77.625)
	hindi.Names["name:hi"] = "लेक व्यू"
	// The same home, from another source with another address.
	twice := home(2, "silver spring", "building:apartments", 77.6055)
	twice.Context[0] = "4th Cross"
	other := home(3, "Silver Spring", "building:apartments", 77.62)
	other.Context[0] = "Hoodi"
	x := open(t, Options{}, home(1, "Silver Spring", "landuse:residential", 77.605), twice,
		other, hindi, home(5, "Silver Spring", "shop:tea", 77.605))
	box := Box{77.6, 13, 77.63, 13.01}
	got, total, e := x.InView(ctx, box, []string{"homes"}, 1, []string{"hi"})
	if e != nil || total != 3 || len(got) != 1 || got[0].ID != "osm:node:1" {
		t.Error("a home mapped twice counts once", e, total, got)
	}
	got, total, e = x.InView(ctx, Box{77.62, 13, 77.63, 13.01}, nil, 5, []string{"hi"})
	want := []Shown{{"osm:node:3", "Silver Spring", "Hoodi, Bengaluru", "building:apartments", "homes", [2]float64{77.62, 13.005}},
		{"osm:node:4", "लेक व्यू", "Pai Layout, Bengaluru", "building:apartments", "homes", [2]float64{77.625, 13.005}}}
	if e != nil || total != 2 || !reflect.DeepEqual(got, want) {
		t.Error("places", e, total, got)
	}
	for name, c := range map[string]struct {
		box    Box
		groups []string
		limit  int
	}{
		"too wide":      {Box{77, 13, 77.26, 13.01}, nil, 1},
		"too high":      {Box{77, 13, 77.1, 13.26}, nil, 1},
		"turned round":  {Box{77.7, 13, 77.6, 13.01}, nil, 1},
		"not a number":  {Box{math.NaN(), 13, 77.6, 13.01}, nil, 1},
		"unknown group": {box, []string{"homes", "castles"}, 1},
		"no name":       {box, []string{""}, 1},
		"no room":       {box, nil, 0},
		"too many":      {box, nil, MaxShown + 1},
	} {
		if got, _, e := x.InView(ctx, c.box, c.groups, c.limit, nil); !errors.Is(e, ErrQuery) || got != nil {
			t.Error(name, e, got)
		}
	}
	if got, total, e := x.InView(ctx, Box{10, 10, 10.2, 10.2}, nil, 5, nil); e != nil || total != 0 || len(got) != 0 {
		t.Error("outside India", e, total, got)
	}
	x.Close()
	if _, _, e := x.InView(ctx, box, nil, 5, nil); !errors.Is(e, ErrUnavailable) {
		t.Error("a closed index", e)
	}
}
