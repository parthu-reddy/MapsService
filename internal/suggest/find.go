package suggest

import (
	"bytes"
	"cmp"
	"context"
	"slices"
	"strings"
)

const (
	nameBytes  = 3   // the least of a query that can be a name with a locality after it
	nearKM     = 3.0 // how far a home may be from the place that was typed after its name
	nearPlaces = 8   // places of one typed name that are looked around
	nearRead   = 200 // rows read while looking for them
	// named is how many rows of the name, best first, are checked for the typed place: the score has the distance to
	// the map in it, so the near ones come first, and a common first word does not cost every row in the country.
	named = 4096
)

// hit is a row chosen for an answer.
type hit struct {
	scored
	label, name string // name is the label as it is matched
	near        bool   // a word of it was typed otherwise
}

// picked collects the hits of one answer, best first.
type picked struct {
	v         view
	q         Query
	limit     int
	noStreets bool // a street is mapped in many pieces, which the search engine groups and the index does not
	hits      []hit
	already   map[uint32]bool
}

// find answers a typed text: first the rows whose name starts with it, then, where that leaves room, those whose
// name is its first words and whose place its other words name ("dream acres panathur"). A home comes before a place
// that is only named after it. What room is then left goes to names spelled almost like that; one that has every typed word
// also goes before the second kind where its score is better ("sidharth apartment": the Siddhartha Apartment here, not
// a Sidharth in some apartment far away).
func (v view) find(ctx context.Context, text []byte, q Query, limit int, noStreets bool) ([]hit, error) {
	p := &picked{v: v, q: q, limit: limit, noStreets: noStreets, already: map[uint32]bool{}}
	ranked, e := v.matches(ctx, text, q.Bias)
	if e != nil {
		return nil, e
	}
	best(ranked)
	if e := p.take(ranked, nil); e != nil {
		return nil, e
	}
	words := strings.Fields(string(text))
	before := len(p.hits)
	// The longest name first: the first split that finds anything is the answer.
	for k := len(words) - 1; k >= 1 && len(p.hits) == before && len(p.hits) < limit; k-- {
		name := strings.Join(words[:k], " ")
		if len(name) < nameBytes {
			break
		}
		if ranked, e = v.matches(ctx, []byte(name), q.Bias); e != nil {
			return nil, e
		}
		if len(ranked) == 0 {
			continue
		}
		centres, e := v.centres(ctx, strings.Join(words[k:], " "), q.Bias)
		if e != nil {
			return nil, e
		}
		best(ranked)
		if e := p.take(ranked[:min(len(ranked), named)], func(s *scored) bool {
			return said(words[k:], string(s.secondary)) || slices.ContainsFunc(centres, func(c [2]float64) bool {
				return distanceKM(c, [2]float64{s.lon, s.lat}) <= nearKM
			})
		}); e != nil {
			return nil, e
		}
		if e := p.holders(ranked[:min(len(ranked), named)], name, p.hits[before:]); e != nil {
			return nil, e
		}
	}
	HomesFirst(p.hits, hit.item, string(text))
	if len(p.hits) < limit || len(p.hits) > before {
		if e := p.near(ctx, words, before); e != nil {
			return nil, e
		}
	}
	return p.hits[:min(len(p.hits), limit)], ctx.Err()
}

// holders adds the home of the typed name in which a found place lies, also where the home's own point is just too
// far from the typed place. It may take one row more than asked for, which the caller cuts off after ordering.
func (p *picked) holders(ranked []scored, name string, found []hit) error {
	inside := []Item{}
	for _, h := range found {
		if h.name != name && strings.Contains(" "+h.name+" ", " "+name+" ") {
			inside = append(inside, h.item())
		}
	}
	if len(inside) == 0 {
		return nil
	}
	limit, failed := p.limit, error(nil)
	p.limit = max(p.limit, len(p.hits)+1)
	e := p.take(ranked, func(s *scored) bool {
		if !home(s.category) {
			return false
		}
		label, e := s.label(p.q.Languages)
		if e != nil {
			failed = e
			return false
		}
		candidate := Item{Label: label, Category: string(s.category), Point: [2]float64{s.lon, s.lat}}
		return Normalize(label) == name && slices.ContainsFunc(inside, func(o Item) bool { return namedAfter(candidate, o, nil) })
	})
	p.limit = limit
	return cmp.Or(e, failed)
}

func (h hit) item() Item {
	return Item{Kind: "place", ID: h.rank.id.String(), Label: h.label, Secondary: string(h.secondary), Category: string(h.category), Group: Group(string(h.category)),
		Point: [2]float64{h.lon, h.lat}, Match: h.match()}
}

func (h hit) match() string {
	if h.near {
		return MatchNear
	}
	return MatchExact
}

// HomesFirst moves a home whose whole name was typed, at the start, before the first place that is only named after it
// ("Roast | My Home Bhooja" stands in "My Home Bhooja"), unless the further words ask for that place.
func HomesFirst[T any](list []T, item func(T) Item, typed string) {
	typed = Normalize(typed)
	for i := 1; i < len(list); i++ {
		h := item(list[i])
		name := Normalize(h.Label)
		if !home([]byte(h.Category)) || !strings.HasPrefix(typed+" ", name+" ") {
			continue
		}
		further := strings.Fields(typed[min(len(name), len(typed)):])
		if at := slices.IndexFunc(list[:i], func(o T) bool { return namedAfter(h, item(o), further) }); at >= 0 {
			moved := list[i]
			copy(list[at+1:i+1], list[at:i])
			list[at] = moved
		}
	}
}

// namedAfter reports that other stands at the home and carries its name among more words, none of which was typed.
func namedAfter(h, other Item, typed []string) bool {
	name, longer := " "+Normalize(h.Label)+" ", " "+Normalize(other.Label)+" "
	if name == longer || !strings.Contains(longer, name) || distanceKM(h.Point, other.Point) > sameHomeKM {
		return false
	}
	more := strings.Fields(strings.Replace(longer, name, " ", 1))
	return !slices.ContainsFunc(typed, func(w string) bool {
		return slices.ContainsFunc(more, func(have string) bool { return strings.HasPrefix(have, w) })
	})
}

// SameHome says that two results are one home mapped twice under one name.
func SameHome(a, b Item) bool {
	return Normalize(a.Label) == Normalize(b.Label) && home([]byte(a.Category)) && home([]byte(b.Category)) &&
		distanceKM(a.Point, b.Point) <= sameHomeKM
}

// best sorts rows by score; the row number makes equal scores repeatable.
func best(ranked []scored) {
	slices.SortFunc(ranked, func(a, b scored) int { return cmp.Or(cmp.Compare(b.score, a.score), cmp.Compare(a.row, b.row)) })
}

// take adds the rows that pass, reading only as far as the answer needs; ranked is in best order.
func (p *picked) take(ranked []scored, pass func(*scored) bool) error {
	for from := 0; from < len(ranked) && len(p.hits) < p.limit; {
		to := from + 1
		for to < len(ranked) && ranked[to].score == ranked[from].score {
			to++
		}
		tied := ranked[from:to]
		from = to
		for i := range tied {
			if e := p.v.record(&tied[i]); e != nil {
				return e
			}
		}
		slices.SortFunc(tied, func(a, b scored) int { return cmp.Or(a.rank.compare(b.rank), cmp.Compare(a.row, b.row)) })
		for i := range tied {
			s := &tied[i]
			if len(p.hits) >= p.limit || pass != nil && !pass(s) {
				continue
			}
			if e := p.add(s, false); e != nil {
				return e
			}
		}
	}
	return nil
}

// add takes a row that is not there yet, nor repeats a home that is.
func (p *picked) add(s *scored, near bool) error {
	if p.already[s.row] || p.noStreets && bytes.HasPrefix(s.category, []byte("highway:")) {
		return nil
	}
	label, e := s.label(p.q.Languages)
	if e != nil {
		return e
	}
	h := hit{*s, label, Normalize(label), near}
	if !slices.ContainsFunc(p.hits, h.repeats) {
		p.hits, p.already[s.row] = append(p.hits, h), true
	}
	return nil
}

// homeKinds are the ways the sources map one home or neighbourhood, often several at once: as an area, its
// buildings, and Overture places filed under whatever their supplier chose.
var homeKinds = map[string]bool{"landuse:residential": true, "overture:apartment": true, "overture:likely_home": true, "overture:condominium": true, "overture:historic_site": true,
	"overture:real_estate_service": true, "overture:lodging": true, "overture:place": true}

func home(category []byte) bool {
	c := string(category)
	return homeKinds[c] || strings.HasPrefix(c, "building:") || strings.HasPrefix(c, "place:")
}

// sameHomeKM is how far apart two such rows of one name may be and still be one.
const sameHomeKM = 0.6

// repeats says that other is the same home under the same name. Anything else of that name (a station, a shop, a
// park) stays: it is another thing to go to.
func (h hit) repeats(other hit) bool {
	return h.name == other.name && home(h.category) && home(other.category) &&
		distanceKM([2]float64{h.lon, h.lat}, [2]float64{other.lon, other.lat}) <= sameHomeKM
}

// spelled gives the one spelling of words that addresses and typing write in two ways.
var spelled = map[string]string{"rd": "road", "bangalore": "bengaluru"}

// said reports whether each typed word starts a word of the row's second line.
func said(typed []string, secondary string) bool {
	words := strings.Fields(Normalize(secondary))
	return !slices.ContainsFunc(typed, func(w string) bool {
		return !slices.ContainsFunc(words, func(have string) bool {
			return strings.HasPrefix(have, w) || spelled[w] != "" && spelled[w] == cmp.Or(spelled[have], have) ||
				spelled[have] != "" && spelled[have] == w
		})
	})
}

// centres are the points of the places (suburbs, neighbourhoods, towns) whose name starts with text.
func (v view) centres(ctx context.Context, text string, bias *[2]float64) ([][2]float64, error) {
	if len(text) < nameBytes {
		return nil, nil
	}
	ranked, e := v.matches(ctx, []byte(text), bias)
	if e != nil {
		return nil, e
	}
	best(ranked)
	out := [][2]float64{}
	for i := range ranked[:min(len(ranked), nearRead)] {
		if len(out) == nearPlaces {
			break
		}
		if e := v.record(&ranked[i]); e != nil {
			return nil, e
		}
		if strings.HasPrefix(string(ranked[i].category), "place:") {
			out = append(out, [2]float64{ranked[i].lon, ranked[i].lat})
		}
	}
	return out, nil
}
