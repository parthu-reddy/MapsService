package businessplaces

import (
	"fmt"
	"net/http/httptest"
	"reflect"
	"strings"
	"testing"
)

func TestAViewHoldsItsPlacesAndNoMoreThanAsked(t *testing.T) {
	f := newFixture(t)
	for i := 1; i <= 250; i++ {
		f.from.tell(i, number(i), fmt.Sprint("P", i), nil)
	}
	f.from.tell(251, number(900), "Far", map[string]any{"lat": 28.6, "lon": 77.2})
	f.round()
	_, a := f.get(t, here)
	if len(a.Places) != 200 || a.Total != 250 {
		t.Fatal("at most 200, and the true number", len(a.Places), a.Total)
	}
	_, again := f.get(t, here+"&limit=200")
	if !reflect.DeepEqual(a, again) {
		t.Fatal("the same view gives other places")
	}
	if _, few := f.get(t, here+"&limit=5"); len(few.Places) != 5 || few.Total != 250 {
		t.Fatal("limit", len(few.Places))
	}
	if got := f.names(t, "?bbox=77.1,28.5,77.3,28.7"); got != "Far" {
		t.Fatal(got)
	}
}

func TestS245OursAreFoundByNameTheNearestFirst(t *testing.T) {
	f := newFixture(t)
	f.from.tell(1, number(1), "Sri Ravi Repairs", nil)
	f.from.tell(2, number(2), "Ravi Repairs", map[string]any{"lat": 13.5})
	f.from.tell(3, number(3), "Ravi’s Repair Shop", map[string]any{"lat": 12.98})
	f.from.tell(4, number(4), "Clinic for all", nil)
	f.round()
	for query, want := range map[string]string{
		"?q=ravi+rep&lon=77.59&lat=12.97&limit=10": "Ravi Repairs,Sri Ravi Repairs,Ravi’s Repair Shop", // begins with the question, then the nearest
		"?q=RAVI&lon=77.59&lat=12.97":              "Ravi’s Repair Shop,Ravi Repairs,Sri Ravi Repairs",
		"?q=ravi&limit=1&lon=77.59&lat=13.5":       "Ravi Repairs",
		"?q=epair":                                 "",
		"?q=all+clinic":                            "Clinic for all",
	} {
		if got := f.names(t, query); got != want {
			t.Error(query, "gives", got, "not", want)
		}
	}
}

func TestS246AnOpenPlaceLeadsToOurs(t *testing.T) {
	f := newFixture(t)
	f.from.tell(1, number(1), "One", map[string]any{"openPlaceId": "osm:way:12"})
	f.round()
	if got := f.names(t, "?open=osm:way:12"); got != "One" {
		t.Fatal(got)
	}
	if got := f.names(t, "?open=osm:way:13"); got != "" {
		t.Fatal(got)
	}
}

func TestOddQuestionsAreRefused(t *testing.T) {
	f := newFixture(t)
	f.round()
	for query, want := range map[string]int{
		"": 400, "?bbox=1,2,3": 400, "?bbox=77.6,12.9,77.5,13": 400, "?bbox=NaN,12,78,13": 400, "?bbox=77,12,78,13": 422, "?q=a": 400, "?q=%2B%2B%2B": 400,
		"?q=" + strings.Repeat("a", 201): 400, "?q=ravi&bbox=77.5,12.9,77.7,13.1": 400, "?q=ravi&lon=77": 400, "?q=ravi&lon=NaN&lat=1": 400, "?q=ravi&limit=11": 400,
		here + "&limit=201": 400, here + "&limit=0": 400, here + "&lon=1&lat=1": 400, here + "&token=x": 400, here + "&limit=1&limit=2": 400, "?open=x": 400, "?%zz": 400,
		here: 200, "?q=ravi": 200,
	} {
		w := httptest.NewRecorder()
		f.ServeHTTP(w, httptest.NewRequest("GET", "/x"+query, nil))
		cache := map[bool]string{true: "public, max-age=30", false: "no-store"}[want == 200]
		if w.Code != want || w.Header().Get("Cache-Control") != cache {
			t.Error(query, w.Code, "not", want, w.Header().Get("Cache-Control"))
		}
	}
	w := httptest.NewRecorder()
	f.ServeHTTP(w, httptest.NewRequest("HEAD", "/x"+here, nil))
	if w.Code != 405 {
		t.Error("HEAD", w.Code)
	}
}

func TestTheAnswerHoldsTheseFactsOnly(t *testing.T) {
	f := newFixture(t)
	f.from.tell(1, number(1), "One", map[string]any{"openPlaceId": "osm:node:7", "hours": []map[string]any{{"day": 1, "opens": "09:00:00", "closes": "18:00:00"}}, "price": 500, "ownerPhone": "9999999999"})
	f.round()
	w := httptest.NewRecorder()
	f.ServeHTTP(w, httptest.NewRequest("GET", "/x"+here, nil))
	want := `{"places":[{"id":"` + number(1) + `","kind":"SERVICE","name":"One","categories":["PLUMBER"],"point":[77.59,12.97],"time_zone":"Asia/Kolkata","hours":[{"day":1,"opens":"09:00","closes":"18:00"}],"open_place_id":"osm:node:7"}],"total":1,"state":"current"}`
	if strings.TrimSpace(w.Body.String()) != want {
		t.Fatal(w.Body)
	}
}
