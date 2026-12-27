package suggest

import (
	"math/rand/v2"
	"slices"
	"strings"
	"testing"
)

func TestSound(t *testing.T) {
	for word, want := range map[string]string{"keerthi": "kirti", "kirthi": "kirti", "kirti": "kirti", "pooja": "puja", "bhooja": "bhuja",
		"aadhya": "adhya", "shantiniketan": "shantiniketan", "appartment": "apartment", "tthe": "te", "a": "a"} {
		if got := sound(word); got != want {
			t.Errorf("%s: %s, want %s", word, got, want)
		}
	}
}

func TestMistakes(t *testing.T) {
	for _, c := range []struct {
		typed, word string
		wrong       int
		prefix      bool
	}{
		{"residency", "residency", 0, false}, {"residancy", "residency", 1, false}, {"residncy", "residency", 1, false}, {"ressidency", "residency", 1, false},
		{"resdiency", "residency", 1, false}, // two swapped neighbours are one mistake
		{"rendezvous", "redezvour", 2, false},
		{"rendez", "redezvour", 1, true}, {"rendez", "redezvour", 5, false},
	} {
		got, ok := mistakes(c.typed, c.word, 9, c.prefix)
		if !ok || got != c.wrong {
			t.Errorf("%s in %s: %d %v, want %d", c.typed, c.word, got, ok, c.wrong)
		}
		if _, ok := mistakes(c.typed, c.word, c.wrong-1, c.prefix); ok {
			t.Errorf("%s in %s passed with one mistake too many", c.typed, c.word)
		}
	}
	// It agrees with the plain definition, written without shortcuts.
	r := rand.New(rand.NewPCG(1, 2))
	random := func() string {
		b := make([]byte, 1+r.IntN(7))
		for i := range b {
			b[i] = byte('a' + r.IntN(3))
		}
		return string(b)
	}
	for range 5000 {
		a, b, most := random(), random(), r.IntN(3)
		full := plainMistakes(a, b)
		if got, ok := mistakes(a, b, most, false); ok != (full <= most) || ok && got != full {
			t.Fatalf("%s %s within %d: %d %v, want %d", a, b, most, got, ok, full)
		}
		least := len(a)
		for i := range len(b) + 1 {
			least = min(least, plainMistakes(a, b[:i]))
		}
		if got, ok := mistakes(a, b, most, true); ok != (least <= most) || ok && got != least {
			t.Fatalf("%s begins %s within %d: %d %v, want %d", a, b, most, got, ok, least)
		}
	}
}

func plainMistakes(a, b string) int {
	if a == "" || b == "" {
		return len(a) + len(b)
	}
	i, j := len(a)-1, len(b)-1
	change := 1
	if a[i] == b[j] {
		change = 0
	}
	d := min(plainMistakes(a[:i], b[:j])+change, plainMistakes(a[:i], b)+1, plainMistakes(a, b[:j])+1)
	if i > 0 && j > 0 && a[i] == b[j-1] && a[i-1] == b[j] {
		d = min(d, plainMistakes(a[:i-1], b[:j-1])+1)
	}
	return d
}

func TestPlainNormalizeIsTheWholeOne(t *testing.T) {
	r := rand.New(rand.NewPCG(3, 4))
	for range 20000 {
		b := make([]byte, r.IntN(12))
		for i := range b {
			b[i] = byte(r.IntN(128))
		}
		fast, ok := plain(string(b))
		// A letter of another script at the end takes the long way.
		slow := strings.TrimSuffix(normalise(string(b)+" ಕ"), "ಕ")
		if slow = strings.TrimSuffix(slow, " "); !ok || fast != slow {
			t.Fatalf("%q: %q, want %q", b, fast, slow)
		}
	}
}

func TestMisspeltNames(t *testing.T) {
	home := func(id int64, name string, lon float64, context ...string) Row {
		r := place(id, name, .01, lon, 13)
		r.Category, r.Context = "building:apartments", context
		return r
	}
	kannada := home(9, "ಕೀರ್ತಿ ನಿವಾಸ", 77.6)
	kannada.Names["name:en"] = "Kasturi Nivas"
	x := open(t, Options{},
		home(1, "Keerthi Redezvour", 77.67, "Pai Layout", "Bengaluru"),
		home(2, "Keerthi Residency", 77.9, "Hoskote"),
		home(3, "Prestige Shantiniketan", 77.7, "Whitefield"),
		home(4, "Tower 3 Orchid Greens", 77.6), home(5, "Tower 8 Orchid Greens", 77.6),
		home(6, "Silver Spring Apartment", 77.5), home(7, "Silver Springs Apartment", 77.8),
		home(8, "My Home Bhooja", 77.4), kannada,
		home(10, "Siddhartha Apartment", 77.6), home(11, "Siddharth Apartment", 88), home(12, "Sidharth Library", 80, "Gandhi Apartment"),
		home(13, "Chamundeshwari Temple", 77.6), home(14, "Chamundeshwari", 77.61),
		home(15, "Golden Valley Royal Homes", 77.6))
	bias := &[2]float64{77.6, 13}
	for _, c := range []struct {
		name, q  string
		expected []string
	}{
		{"wrong letters", "keerthi rendezvous", []string{"osm:node:1"}},
		{"the sound", "kirthi rendezvous", []string{"osm:node:1"}},
		{"still typing", "kirthi rendez", []string{"osm:node:1"}},
		{"a locality after it", "kirthi rendezvous pai layout", []string{"osm:node:1"}},
		{"another locality", "kirthi rendezvous hoskote", nil},
		{"one long word", "shantinikethan", []string{"osm:node:3"}},
		{"swapped neighbours", "presitge shantiniketan", []string{"osm:node:3"}},
		{"a short word may have one mistake", "my home booja", []string{"osm:node:8"}},
		{"but not two", "my home bojo", nil},
		{"words of three letters have none", "mx home bhooja", nil},
		{"another first letter", "neerthi rendezvous", nil},
		{"nor in a word that is only checked", "golden valley royal gomes", nil},
		{"numbers are exact", "towar 3 orchid", []string{"osm:node:4"}},
		{"every word counts", "kirthi rendezvous annexe", nil},
		{"a name in another language", "kasthuri nivaas", []string{"osm:node:9"}},
		{"exact before near, and nearer first", "silver spring apartment", []string{"osm:node:6", "osm:node:7"}},
		{"fewer mistakes before nearness", "silver springss apartment", []string{"osm:node:7", "osm:node:6"}},
		{"nearly the whole name here before a far one of the word", "sidharth apartment", []string{"osm:node:10", "osm:node:12", "osm:node:11"}},
		{"nearly the whole name before a longer one", "chamundeshwary", []string{"osm:node:14", "osm:node:13"}},
	} {
		want(t, c.name, ids(t, x, Query{Text: c.q, Bias: bias}), c.expected...)
	}
	items, e := x.Suggest(ctx, Query{Text: "silver spring apartment", Limit: 8}, nil)
	if e != nil || len(items) != 2 || items[0].Match != MatchExact || items[1].Match != MatchNear {
		t.Error("which one is near", e, items)
	}
	// The full search uses the same pass, and room is only used where there is some.
	places, e := x.Places(ctx, Query{Text: "kirthi rendezvous", Limit: 5})
	if e != nil || len(places) != 1 || places[0].ID != "osm:node:1" || places[0].Match != MatchNear {
		t.Error("full search", e, places)
	}
	want(t, "no room", ids(t, x, Query{Text: "silver spring apartment", Limit: 1}), "osm:node:6")
}

// Whatever the word section skips must be something a slow comparison skips too.
func TestNeighboursMissNothing(t *testing.T) {
	words := strings.Fields("kirti keerthi keerti kirthi kirtana girthi kerthi keerthy keerthan krithi kiran kite ooty uttar uthara residency residancy residence president")
	rows := []Row{}
	for i, w := range words {
		rows = append(rows, place(int64(i+1), w, .1, 77.6, 13))
	}
	x := open(t, Options{}, rows...)
	for _, typed := range append(slices.Clone(words), "keerthiii", "kitri", "residncy", "uty") {
		for _, open := range []bool{false, true} {
			w, slow := newTypedWord(typed, open), []string{}
			if w.most == 0 {
				continue
			}
			for _, other := range words {
				if _, ok := w.against(other); ok && sound(other)[0] == w.sound[0] {
					slow = append(slow, other)
				}
			}
			got, few, e := x.view.neighbours(w)
			slices.Sort(got)
			slices.Sort(slow)
			if e != nil || !few || !slices.Equal(got, slow) {
				t.Errorf("%s (open %v): %v %v, want %v", typed, open, got, e, slow)
			}
		}
	}
}
