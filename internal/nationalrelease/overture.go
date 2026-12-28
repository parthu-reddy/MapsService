package nationalrelease

import (
	"context"
	"encoding/json"
	"net/http"
	"slices"
	"strings"

	"mapsservice.local/maps/internal/discovery"
	"mapsservice.local/maps/internal/platform/geodesy"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/suggest"
)

// samePlaceM is how near an Overture place of the same name must be to a result of the search engine to be the same.
const samePlaceM = 300

// overtureShare is how many places of a full page the engine gives up for Overture places, at most half of the page.
const overtureShare = 5

// overtureFeature shapes one Overture place of the type-ahead index like the engine's own results.
func overtureFeature(p suggest.Place) discovery.Feature {
	label := p.Label
	if p.Secondary != "" {
		label += ", " + p.Secondary
	}
	f := discovery.Feature{ID: p.ID, Name: &p.Label, Category: &p.Category, Group: p.Group, Names: map[string]string{}, Address: map[string]string{},
		Label: &discovery.Label{Text: label, Basis: "overture_places"}, GeometryStatus: "available", Supported: true}
	f.Geometry, _ = json.Marshal(map[string]any{"type": "Point", "coordinates": p.Point})
	for key, value := range map[string]string{"addr:street": p.Street, "addr:city": p.City, "addr:state": p.State, "addr:postcode": p.Postcode} {
		if value != "" {
			f.Address[key] = value
		}
	}
	return f
}

// overturePlace answers for one Overture place from the index, which holds all that is known about it.
func (s *searchService) overturePlace(w http.ResponseWriter, id, lang string) {
	languages, _ := discovery.Languages(language(lang))
	p, found, e := s.suggest.Place(id, languages)
	if e != nil {
		issue(w, 503, "SEARCH_UNAVAILABLE")
		return
	}
	if !found {
		issue(w, 404, "FEATURE_UNAVAILABLE")
		return
	}
	f := overtureFeature(p)
	if site, ok := website(p.Website); ok {
		f.Details = map[string]string{"website": site}
	}
	page, _ := s.geocoder.page(nil, 1)
	page.Features = []discovery.Feature{f}
	httpapi.Reply(w, page)
}

// withIndex adds to the engine's answer the places of the index that it lacks: Overture places, and OpenStreetMap
// places its search missed. They fill what the engine left free, and at least overtureShare places; the engine comes
// first, a place it already gave is not repeated, and a home comes before a place that is only named after it. Names
// spelled otherwise than typed come last.
func (s *searchService) withIndex(ctx context.Context, page discovery.Page, text, lang string, bias *[2]float64, limit int) discovery.Page {
	if s.suggest == nil {
		return page
	}
	languages, _ := discovery.Languages(language(lang))
	// More are asked for than are shown: the engine already has many of the OpenStreetMap ones.
	places, e := s.suggest.Places(ctx, suggest.Query{Text: text, Bias: bias, Limit: min(2*limit, discovery.PageLimit), Languages: languages})
	if e != nil {
		log.Warn("search_index_unavailable", "operation", "search", "stage", "index", "error_kind", "index_unavailable")
		return page
	}
	missed := []string{}
	for _, p := range places {
		// The index knows a home by its name where the engine only knows a building.
		if i := slices.IndexFunc(page.Features, func(f discovery.Feature) bool { return f.ID == p.ID }); i >= 0 {
			page.Features[i].Category, page.Features[i].Group = &p.Category, p.Group
		} else if strings.HasPrefix(p.ID, "osm:") {
			missed = append(missed, p.ID)
		}
	}
	// An OpenStreetMap place is shown as the engine's lookup gives it, which is also what opening it asks for.
	cards := map[string]discovery.Feature{}
	if len(missed) > 0 {
		found, e := s.geocoder.lookupAll(ctx, missed, lang)
		if e != nil {
			log.Warn("search_index_lookup_unavailable", "operation", "search", "stage", "lookup", "error_kind", "engine_unavailable")
		}
		for _, f := range found {
			cards[f.ID] = f
		}
	}
	// A place whose name is spelled otherwise than typed takes no other one's room.
	added, nearly := []discovery.Feature{}, []discovery.Feature{}
	for _, p := range places {
		f, held := cards[p.ID]
		if strings.HasPrefix(p.ID, "overture:") {
			f, held = overtureFeature(p), true
		}
		f.Category, f.Group = &p.Category, p.Group
		name := suggest.Normalize(p.Label)
		if !held || slices.ContainsFunc(page.Features, func(have discovery.Feature) bool {
			at := item(have)
			return have.Name != nil && (suggest.SameHome(at, p.Item) || suggest.Normalize(at.Label) == name && geodesy.Metres([2]float64{at.Point[0], at.Point[1]}, [2]float64{p.Point[0], p.Point[1]}) <= samePlaceM)
		}) {
			continue
		}
		if p.Match == suggest.MatchNear {
			f.Match = p.Match
			nearly = append(nearly, f)
			continue
		}
		added = append(added, f)
	}
	page.Features = page.Features[:min(len(page.Features), limit-min(len(added), overtureShare, limit/2))]
	page.Features = append(page.Features, added[:min(len(added), limit-len(page.Features))]...)
	page.Features = append(page.Features, nearly[:min(len(nearly), limit-len(page.Features))]...)
	suggest.HomesFirst(page.Features, item, text)
	return page
}

// item is what the ordering rules of the index read of a result.
func item(f discovery.Feature) suggest.Item {
	var at struct{ Coordinates [2]float64 }
	_ = json.Unmarshal(f.Geometry, &at)
	out := suggest.Item{ID: f.ID, Point: at.Coordinates}
	if f.Name != nil {
		out.Label = *f.Name
	}
	if f.Category != nil {
		out.Category = *f.Category
	}
	return out
}
