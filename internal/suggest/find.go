package suggest

import (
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
}

// picked collects the hits of one answer, best first.
type picked struct {
	v       view
	q       Query
	limit   int
	places  bool // Overture places only
	hits    []hit
	already map[uint32]bool
}

// find answers a typed text: first the rows whose name starts with it, then, where that leaves room, those whose
// name is its first words and whose place its other words name ("dream acres panathur").
func (v view) find(ctx context.Context, text []byte, q Query, limit int, places bool) ([]hit, error) {
	p := &picked{v: v, q: q, limit: limit, places: places, already: map[uint32]bool{}}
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
	}
	return p.hits, ctx.Err()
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
			if len(p.hits) == p.limit || p.already[s.row] || p.places && s.rank.id.kind != overture || pass != nil && !pass(s) {
				continue
			}
			label, e := s.label(p.q.Languages)
			if e != nil {
				return e
			}
			h := hit{*s, label, Normalize(label)}
			if !slices.ContainsFunc(p.hits, h.repeats) {
				p.hits, p.already[s.row] = append(p.hits, h), true
			}
		}
	}
	return nil
}

// homeKinds are the ways the sources map one home or neighbourhood, often several at once: as an area, its
// buildings, and Overture places filed under whatever their supplier chose.
var homeKinds = map[string]bool{"landuse:residential": true, "overture:apartment": true, "overture:condominium": true, "overture:historic_site": true,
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

// said reports whether each typed word starts a word of the row's second line.
func said(typed []string, secondary string) bool {
	words := strings.Fields(Normalize(secondary))
	return !slices.ContainsFunc(typed, func(w string) bool {
		return !slices.ContainsFunc(words, func(have string) bool { return strings.HasPrefix(have, w) })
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
