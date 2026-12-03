package mapsource

import "testing"

func TestAdmitIsExact(t *testing.T) {
	rows := []struct {
		name             string
		synthetic, admit bool
		source           string
		wantReal, wantOK bool
	}{
		{"synthetic fixture", true, false, "", false, true},
		{"admitted OSM India", false, true, OSMIndiaSHA256, true, true},
		{"admitted with another source", false, true, "0000000000000000000000000000000000000000000000000000000000000000", false, false},
		{"admitted naming no source", false, true, "", false, false},
		{"synthetic claiming admission", true, true, "", false, false},
		{"synthetic naming the real source", true, false, OSMIndiaSHA256, false, false},
		{"neither synthetic nor admitted", false, false, OSMIndiaSHA256, false, false},
		{"both flags with the real source", true, true, OSMIndiaSHA256, false, false},
	}
	for _, r := range rows {
		real, ok := Admit(r.synthetic, r.admit, r.source)
		if real != r.wantReal || ok != r.wantOK {
			t.Errorf("%s: got real=%v ok=%v", r.name, real, ok)
		}
	}
}
