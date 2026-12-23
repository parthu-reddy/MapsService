package suggest

import (
	"errors"
	"math"
	"reflect"
	"testing"
)

func TestProjectPlace(t *testing.T) {
	admin := map[int64]string{1: "Far Ward", 2: "Near Ward", 3: "Suburb", 4: "Bengaluru", 5: "Urban District", 6: "Karnataka", 7: "India", 8: ""}
	scanned := func() scannedPlace {
		importance := 0.3
		return scannedPlace{osmType: "W", osmID: 9, class: "amenity", kind: "cafe", names: `{"name":"Cafe","name:kn":"ಕೆಫೆ"}`,
			importance: &importance, rankSearch: 30, lon: 77.6, lat: 13,
			lines: []int64{3, 2, 1, 8, 5, 4, 6, 7}, ranks: []int16{20, 22, 22, 24, 12, 16, 8, 4}}
	}
	got, e := projectPlace(scanned(), admin)
	want := Row{OSMType: "way", OSMID: 9, Category: "amenity:cafe", Importance: 0.3, Lon: 77.6, Lat: 13,
		Names: map[string]string{"name": "Cafe", "name:kn": "ಕೆಫೆ"}, Context: []string{"Near Ward", "Bengaluru", "Karnataka"}}
	if e != nil || !reflect.DeepEqual(got, want) {
		t.Errorf("%v\n got %+v\nwant %+v", e, got, want)
	}

	district := scanned()
	district.lines, district.ranks = []int64{5, 99}, []int16{12, 16}
	district.importance = nil
	for letter, kind := range map[string]string{"N": "node", "R": "relation"} {
		district.osmType = letter
		got, e = projectPlace(district, admin)
		if e != nil || got.OSMType != kind || !reflect.DeepEqual(got.Context, []string{"", "Urban District", ""}) || math.Abs(got.Importance-0.00001) > 1e-9 {
			t.Errorf("district stands in for an unnamed city: %v %+v", e, got)
		}
	}

	for name, change := range map[string]func(*scannedPlace){
		"type":  func(p *scannedPlace) { p.osmType = "P" },
		"names": func(p *scannedPlace) { p.names = "[]" },
		"lines": func(p *scannedPlace) { p.ranks = nil },
	} {
		bad := scanned()
		change(&bad)
		if _, e := projectPlace(bad, admin); !errors.Is(e, ErrInvalid) {
			t.Error("accepted bad", name, e)
		}
	}
}
