// Package businessplaces keeps a copy of the places of the Food Delivery platform that a visitor can go to and book, so
// that their pins come fast and moving the map does not reach that server. The platform owns the facts; a tap always asks
// it again. The copy never mixes with the open map data.
package businessplaces

import (
	"encoding/json"
	"regexp"
	"strings"
	"unicode"
	"unicode/utf8"
)

// Hours are one opening of a day, 1 for Monday to 7. A close at or before the open is on the next day.
type Hours struct {
	Day    int    `json:"day"`
	Opens  string `json:"opens"`
	Closes string `json:"closes"`
}

// Place is one of our places: public facts that change slowly, and nothing else.
type Place struct {
	ID         string     `json:"id"`
	Kind       string     `json:"kind"`
	Name       string     `json:"name"`
	Categories []string   `json:"categories"`
	Point      [2]float64 `json:"point"` // longitude, latitude
	TimeZone   string     `json:"time_zone"`
	Hours      []Hours    `json:"hours"`
	// OpenPlaceID is the same business in the open map data, confirmed by a reviewer.
	OpenPlaceID string `json:"open_place_id,omitempty"`
}

// line is one change as the platform tells it.
type line struct {
	Number      int64    `json:"number"`
	PlaceID     string   `json:"placeId"`
	Kind        string   `json:"kind"`
	Removed     bool     `json:"removed"`
	Name        string   `json:"name"`
	Categories  []string `json:"categories"`
	Lat         *float64 `json:"lat"`
	Lon         *float64 `json:"lon"`
	TimeZone    string   `json:"timeZone"`
	Hours       []Hours  `json:"hours"`
	OpenPlaceID string   `json:"openPlaceId"`
}

// page is one answer of the feed.
type page struct {
	Lines     []line `json:"lines"`
	UpTo      int64  `json:"upTo"`
	More      bool   `json:"more"`
	StartOver bool   `json:"startOver"`
}

var (
	placeID  = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)
	code     = regexp.MustCompile(`^[A-Z][A-Z0-9_]{0,39}$`)
	kindCode = regexp.MustCompile(`^[A-Z][A-Z_]{0,31}$`)
	clock    = regexp.MustCompile(`^([01][0-9]|2[0-3]):[0-5][0-9](:[0-5][0-9])?$`)
	zone     = regexp.MustCompile(`^[A-Za-z0-9_+/-]{1,64}$`)
	openID   = regexp.MustCompile(`^(osm:(node|way|relation):[1-9][0-9]{0,18}|overture:[0-9a-f-]{8,64})$`)
)

// place checks a line. One that does not fit is left out: a single odd line must not stop the others.
func (l line) place() (Place, bool) {
	name := strings.TrimSpace(l.Name)
	if !placeID.MatchString(l.PlaceID) || !kindCode.MatchString(l.Kind) || !utf8.ValidString(name) || name == "" || utf8.RuneCountInString(name) > 200 ||
		strings.ContainsFunc(name, unicode.IsControl) || l.Lat == nil || l.Lon == nil || !(*l.Lat >= -90 && *l.Lat <= 90 && *l.Lon >= -180 && *l.Lon <= 180) ||
		!zone.MatchString(l.TimeZone) || len(l.Categories) > 50 || len(l.Hours) > 100 || l.OpenPlaceID != "" && !openID.MatchString(l.OpenPlaceID) {
		return Place{}, false
	}
	for _, category := range l.Categories {
		if !code.MatchString(category) {
			return Place{}, false
		}
	}
	hours := make([]Hours, len(l.Hours))
	for i, h := range l.Hours {
		if h.Day < 1 || h.Day > 7 || !clock.MatchString(h.Opens) || !clock.MatchString(h.Closes) {
			return Place{}, false
		}
		hours[i] = Hours{h.Day, h.Opens[:5], h.Closes[:5]} // a time may come with its seconds
	}
	return Place{l.PlaceID, l.Kind, name, append([]string{}, l.Categories...), [2]float64{*l.Lon, *l.Lat}, l.TimeZone, hours, l.OpenPlaceID}, true
}

func (p Place) hoursJSON() []byte { raw, _ := json.Marshal(p.Hours); return raw }
