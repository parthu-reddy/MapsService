package nationalrelease

import (
	"context"
	"encoding/json"
	"net/http"
	"slices"

	"mapsservice.local/maps/internal/discovery"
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
	f := discovery.Feature{ID: p.ID, Name: &p.Label, Category: &p.Category, Names: map[string]string{}, Address: map[string]string{},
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
	page, _ := s.geocoder.page(nil, nil, 0, 1)
	page.Features = []discovery.Feature{f}
	reply(w, page)
}

// withOverture adds the index's Overture places to the engine's answer. They fill what the engine left free, and at
// least overtureShare places; the engine comes first, and a place it already gave is not repeated.
func (s *searchService) withOverture(ctx context.Context, page discovery.Page, text, lang string, bias *[2]float64, limit int) discovery.Page {
	if s.suggest == nil {
		return page
	}
	languages, _ := discovery.Languages(language(lang))
	places, e := s.suggest.Places(ctx, suggest.Query{Text: text, Bias: bias, Limit: limit, Languages: languages})
	if e != nil {
		log.Warn("search_overture_unavailable", "operation", "search", "stage", "overture", "error_kind", "index_unavailable")
		return page
	}
	places = slices.DeleteFunc(places, func(p suggest.Place) bool {
		name := suggest.Normalize(p.Label)
		return slices.ContainsFunc(page.Features, func(f discovery.Feature) bool {
			var at struct{ Coordinates [2]float64 }
			return f.Name != nil && suggest.Normalize(*f.Name) == name && json.Unmarshal(f.Geometry, &at) == nil &&
				haversine(at.Coordinates[0], at.Coordinates[1], p.Point[0], p.Point[1]) <= samePlaceM
		})
	})
	page.Features = page.Features[:min(len(page.Features), limit-min(len(places), overtureShare, limit/2))]
	for _, p := range places[:min(len(places), limit-len(page.Features))] {
		page.Features = append(page.Features, overtureFeature(p))
	}
	return page
}
