package releases

import (
	"strings"
	"testing"
)

// P13-T025: a release names its public map only through exact pinned payloads.
func TestPublicMapBindingIsExactPayloads(t *testing.T) {
	tiles := `{"version":1,"public_revision":"` + strings.Repeat("a", 64) + `"}`
	style := `{"version":1,"asset_revision":"` + strings.Repeat("b", 64) + `"}`
	got := DecodePublicMap([]byte(tiles), []byte(style))
	if got == nil || *got != (PublicMap{strings.Repeat("a", 64), strings.Repeat("b", 64)}) {
		t.Fatalf("public-map-binding: %+v", got)
	}
	for name, pair := range map[string][2]string{
		"public-map-swapped":       {style, tiles},
		"public-map-version":       {strings.Replace(tiles, `"version":1`, `"version":2`, 1), style},
		"public-map-unknown-field": {strings.Replace(tiles, `{"version":1`, `{"version":1,"url":"https://evil.example/"`, 1), style},
		"public-map-duplicate-key": {strings.Replace(tiles, `{"version":1`, `{"version":1,"version":1`, 1), style},
		"public-map-short-hash":    {tiles, strings.Replace(style, strings.Repeat("b", 64), strings.Repeat("b", 63), 1)},
		"public-map-path-hash":     {strings.Replace(tiles, strings.Repeat("a", 64), "../"+strings.Repeat("a", 61), 1), style},
		"public-map-trailing":      {tiles + `{}`, style},
		"public-map-opaque":        {"owned synthetic payload", style},
	} {
		if DecodePublicMap([]byte(pair[0]), []byte(pair[1])) != nil {
			t.Errorf("%s: accepted", name)
		}
	}
}
