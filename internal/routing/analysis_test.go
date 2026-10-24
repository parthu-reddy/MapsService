package routing

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http/httptest"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/routinggraph"
)

func TestAnalysisMatrixOrderNullProofAndRepeatedOccurrences(t *testing.T) {
	a, b, c := routinggraph.Point{Lon: 1}, routinggraph.Point{Lon: 2}, routinggraph.Point{Lon: 3}
	calls := 0
	route := func(_ context.Context, p []routinggraph.Point) (routinggraph.Route, error) {
		calls++
		if p[1] == c {
			return routinggraph.Route{}, routinggraph.ErrNoRoute
		}
		value := p[0].Lon*10 + p[1].Lon
		return routinggraph.Route{ID: fmt.Sprint(value), Distance: value * 3, Duration: value}, nil
	}
	m, e := buildAnalysisMatrix(context.Background(), []routinggraph.Point{a, b, a}, []routinggraph.Point{b, a, c}, route)
	if e != nil || calls != 4 || len(m.Cells) != 3 || *m.Cells[0][0].Duration != 12 || *m.Cells[1][1].Duration != 21 || m.Cells[0][2].Duration != nil || m.Cells[0][2].Distance != nil || m.Cells[0][2].Status != "UNREACHABLE" || m.Cells[2][0].Source != 2 || m.Cells[1][1].Target != 1 || *m.Cells[1][0].Distance != 0 {
		t.Fatal(m, calls, e)
	}
	outside := func(context.Context, []routinggraph.Point) (routinggraph.Route, error) {
		return routinggraph.Route{}, ErrOutsideCoverage
	}
	m, e = buildAnalysisMatrix(context.Background(), []routinggraph.Point{a}, []routinggraph.Point{b}, outside)
	if e != nil || m.Cells[0][0].Duration != nil || m.Cells[0][0].Status != "OUT_OF_COVERAGE_PATH" {
		t.Fatal(m, e)
	}
	fault := func(context.Context, []routinggraph.Point) (routinggraph.Route, error) {
		return routinggraph.Route{}, routinggraph.ErrResponse
	}
	if _, e = buildAnalysisMatrix(context.Background(), []routinggraph.Point{a}, []routinggraph.Point{b}, fault); !errors.Is(e, routinggraph.ErrResponse) {
		t.Fatal("empty success", e)
	}
}
func TestAnalysisStrictRequestsAndBudgetBeforeDependencyWork(t *testing.T) {
	valid := `{"profile":"car","sources":[{"lon":1,"lat":2}],"targets":[{"lon":2,"lat":3}]}`
	for _, raw := range []string{strings.Replace(valid, `"profile"`, `"Profile"`, 1), strings.Replace(valid, `"lon":1`, `"Lon":1`, 1), strings.Replace(valid, `"lat":2`, `"lat":null`, 1), strings.Replace(valid, `"profile":"car"`, `"profile":null`, 1), strings.Replace(valid, `"profile":"car"`, `"profile":"car","fleet":3`, 1), strings.Replace(valid, `"profile":"car"`, `"profile":"car","cutoffs":[60]`, 1)} {
		var q analysisRequest
		e := json.Unmarshal([]byte(raw), &q)
		if e == nil {
			e = q.validate("matrix")
		}
		if e == nil {
			t.Fatal("accepted", raw)
		}
	}
	var q analysisRequest
	if e := json.Unmarshal([]byte(valid), &q); e != nil || q.validate("matrix") != nil {
		t.Fatal(q, e)
	}
	q.Sources = make([]httpapi.Coordinate, 26)
	if q.validate("matrix") == nil {
		t.Fatal("26 sources")
	}
	for _, raw := range []string{`{"geometry":[[1,2,3],[2,3]],"spacing_m":10,"elevation_unit":"m","interpolation":"none","graph_release":"sha256:` + strings.Repeat("a", 64) + `"}`, `{"profile":"car","trace":[{"lon":1,"lat":2,"time":1},{"lon":1,"lat":2,"time":1}]}`} {
		var q analysisRequest
		e := json.Unmarshal([]byte(raw), &q)
		if e == nil {
			e = q.validate("match")
		}
		if e == nil {
			t.Fatal(raw)
		}
	}
	for _, raw := range []string{strings.Replace(valid, `"profile":"car"`, `"profile":"car","profile":"car"`, 1), strings.Replace(valid, `"lon":1`, `"lon":1,"lon":2`, 1), valid + ` {}`} {
		r := httptest.NewRequest("POST", "/api/v1/routes/matrix", strings.NewReader(raw))
		r.Header.Set("Content-Type", "application/json")
		w := httptest.NewRecorder()
		if httpapi.DecodeAnalysisObject(w, r, &q) || w.Code != 400 {
			t.Fatal(w.Code, raw)
		}
	}
}
