package discovery

import (
	"fmt"
	"strings"
	"testing"
)

func TestEnglishOneEditDoesNotInventPrefixesOrAddresses(t *testing.T) {
	for _, c := range []struct {
		a, b string
		want bool
	}{
		{"library", "library", false}, {"libary", "library", true},
		{"librarxy", "library", true}, {"librarz", "library", true},
		{"librayr", "library", false}, {"lib", "library", false},
		{"ab", "cab", true}, {"ab", "abc", true}, {"abc", "a", false},
	} {
		if oneEdit(c.a, c.b) != c.want {
			t.Fatal(c)
		}
	}
	for _, s := range []string{"7 meridian road", "cafe", ""} {
		if fuzzyName(s) {
			t.Fatal(s)
		}
	}
	if englishText("  MERIDIAN,  Test  Cafe  ") != "meridian test cafe" || englishText("ಪರೀಕ್ಷಾ") != "" {
		t.Fatal("normalization")
	}
}

func TestEnglishCandidateDedupAndDensityRefusal(t *testing.T) {
	x := &EnglishIndex{exact: map[string][]string{}, deletions: map[string][]englishTerm{}}
	x.exact["library"] = []string{"osm:node:1"}
	x.deletions["librar"] = []englishTerm{{"library", "osm:node:1"}, {"library", "osm:node:1"}, {"librarz", "osm:node:2"}}
	r, e := x.candidates("library")
	if e != nil || len(r) != 2 || r["osm:node:1"] != 0 || r["osm:node:2"] != 2 {
		t.Fatal(r, e)
	}
	for i := range 129 {
		x.exact["dense cafe"] = append(x.exact["dense cafe"], fmt.Sprintf("osm:node:%d", i+1))
	}
	_, e = x.candidates("dense cafe")
	if e == nil || !strings.Contains(e.Error(), "SEARCH_REFINEMENT_REQUIRED") {
		t.Fatal(e)
	}
}
