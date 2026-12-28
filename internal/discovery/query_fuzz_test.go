package discovery

import (
	"errors"
	"strings"
	"testing"
	"unicode"
	"unicode/utf8"

	"mapsservice.local/maps/internal/postal"
)

// FuzzParse: the search box, as typed by anyone. A query is refused with a declared code or becomes one plain kind of search.
func FuzzParse(f *testing.F) {
	for _, raw := range []string{"560001", "pin: 560001", "pin:", "०६०००१", "12345678", "lonlat:77.59,12.97", "latlon: 12.97 , 77.59", "latlon:1e999,0", "lonlat:NaN,0", "lonlat:181,0",
		"12.97,77.59", "place:MG Road", "content: ", "address:12, MG Road", "lat:12", "x\x00y", "\xff", "  ", "ಬೆಂಗಳೂರು", strings.Repeat("a", QueryBytes+1)} {
		f.Add(raw)
	}
	f.Fuzz(func(t *testing.T, raw string) {
		got, err := Parse(raw)
		if err != nil {
			var refused *Issue
			if !errors.As(err, &refused) || refused.Status < 400 || refused.Status > 499 || refused.Code == "" {
				t.Fatalf("refused without a declared code: %v", err)
			}
			return
		}
		switch got.Kind {
		case "coordinate":
			if !point(got.Lon, got.Lat) || got.Text != "" {
				t.Fatalf("%q gave %+v", raw, got)
			}
		case "pin":
			if !postal.ValidCode(got.Text) {
				t.Fatalf("%q gave the PIN %q", raw, got.Text)
			}
		case "place", "content", "address":
			if got.Text == "" || strings.TrimSpace(got.Text) != got.Text || !utf8.ValidString(got.Text) || strings.ContainsFunc(got.Text, unicode.IsControl) || !strings.Contains(raw, got.Text) {
				t.Fatalf("%q gave the text %q", raw, got.Text)
			}
		default:
			t.Fatalf("%q gave the kind %q", raw, got.Kind)
		}
	})
}
