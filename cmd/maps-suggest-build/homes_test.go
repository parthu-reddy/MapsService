package main

import (
	"os"
	"strings"
	"testing"
)

func TestKindOf(t *testing.T) {
	for _, c := range []struct{ category, name, address, website, want string }{
		{historic, "Vars Silver Spring Apartment", "16E Cross", "", housing},
		{agent, "SR Residency", "", "https://sr.example/", housing},
		{agent, "Keerthi Redezvour", "16th Cross, 7th Main, Pai Layout", "", likelyHome},
		{historic, "Samhita Vintage", "Samhita Vintage, D Cross", "", likelyHome},
		{historic, "Samhita Vintage", "D Cross", "", historic}, // nothing says that it is a building
		{agent, "Keerthi Redezvour", "16th Cross", "https://keerthi.example/", agent},
		{agent, "Prestige Heights Realtors", "4th Main", "", agent},
		{agent, "Heights Housing Pvt Ltd", "4th Main", "", agent},
		{historic, "Sagar Heights CHS Ltd", "", "", housing}, // a cooperative society is a company too
		{historic, "Clock Tower", "", "", historic},
		{historic, "Bhatner Fort", "1 Fort Rd", "", historic},
		{historic, "Kadappoor", "Kadappoor 670592", "", historic}, // one word: a village as often
		{historic, "मुठा खोरे", "1 Road", "", historic},
		{"overture:restaurant", "Paradise Residency", "1st Main", "", "overture:restaurant"},
	} {
		if got := kindOf(overturePlace{Category: c.category, Name: c.name, Address: c.address, Website: c.website}); got != c.want {
			t.Errorf("%s: %s, want %s", c.name, got, c.want)
		}
	}
}

func TestBuildingKind(t *testing.T) {
	for _, c := range []struct{ category, name, want string }{
		{"building:yes", "Matoshree Apartments", housing}, {"building:yes", "Nilambar CHS", housing},
		{"building:yes", "Mahindra Towers", "building:yes"}, {"building:yes", "Vijayapuri Colony Community Hall", "building:yes"},
		{"building:yes", "Residency Properties", "building:yes"}, {"building:school", "Residency School", "building:school"},
	} {
		if got := buildingKind(osmPlace{Category: c.category, Names: map[string]string{"name": c.name}}); got != c.want {
			t.Errorf("%s: %s, want %s", c.name, got, c.want)
		}
	}
}

// The reviewed sample: a sure home is right in at least 95 of 100, a likely one in at least 80.
func TestHomesOnTheReviewedSample(t *testing.T) {
	raw, e := os.ReadFile("testdata/homes.tsv")
	if e != nil {
		t.Fatal(e)
	}
	right, total := map[string]int{}, map[string]int{}
	for line := range strings.Lines(string(raw)) {
		f := strings.Split(strings.TrimSuffix(line, "\n"), "\t")
		if strings.HasPrefix(line, "#") {
			continue
		}
		if len(f) != 6 {
			t.Fatal("columns", line)
		}
		p := overturePlace{Category: f[1], Name: f[2], Address: f[3]}
		if f[4] == "yes" {
			p.Website = "https://there.example/"
		}
		kind := kindOf(p)
		if kind == p.Category {
			kind = "kept"
		}
		total[kind]++
		if (f[5] == "home") == (kind != "kept") {
			right[kind]++
		}
	}
	total[likelyHome] += 4 // the four names of people, left out of the file
	t.Log(right, total)
	for kind, least := range map[string]float64{housing: .95, likelyHome: .80, "kept": .80} {
		if total[kind] < 90 || float64(right[kind]) < least*float64(total[kind]) {
			t.Errorf("%s: %d of %d right, at least %.2f wanted", kind, right[kind], total[kind], least)
		}
	}
}
