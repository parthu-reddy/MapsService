package edge

import (
	"context"
	"encoding/json"
	"errors"
	"net/http/httptest"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/releases"
)

// P13-T025: the advertised public map follows the active release pointer. Each
// release names its own immutable URLs; a rollback re-advertises the earlier
// URLs under a new pointer revision, and nothing is cacheable.
func TestCapabilitiesFollowTheActiveRelease(t *testing.T) {
	s1, s2 := strings.Repeat("1", 64), strings.Repeat("2", 64)
	t1, a1 := strings.Repeat("a", 64), strings.Repeat("b", 64)
	t2, a2 := strings.Repeat("c", 64), strings.Repeat("d", 64)
	snapshot := releases.Snapshot{}
	var failure error
	current := func(context.Context) (releases.Snapshot, error) { return snapshot, failure }
	h := capabilities(current, "https://maps.example/base/")
	get := func(path string) (int, map[string]any, string) {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("GET", path, nil))
		var body map[string]any
		_ = json.Unmarshal(w.Body.Bytes(), &body)
		return w.Code, body, w.Header().Get("Cache-Control")
	}
	mapOf := func(body map[string]any) (any, any) {
		return body["features"].(map[string]any)["map"], body["map"]
	}
	code, body, cache := get("/api/v1/capabilities")
	feature, urls := mapOf(body)
	if code != 200 || body["release"] != nil || body["release_revision"] != float64(0) || urls != nil || feature.(map[string]any)["reason"] != ReasonUnavailable || cache != "no-store" {
		t.Errorf("capabilities-no-release: %d %v %q", code, body, cache)
	}
	for _, step := range []struct {
		name          string
		sha           string
		revision      int64
		tiles, assets string
	}{{"capabilities-s1", s1, 1, t1, a1}, {"capabilities-s2", s2, 2, t2, a2}, {"capabilities-rollback", s1, 3, t1, a1}} {
		snapshot = releases.Snapshot{Revision: step.revision, SHA256: step.sha, Public: &releases.PublicMap{TilesRevision: step.tiles, AssetsRevision: step.assets}}
		code, body, cache = get("/api/v1/capabilities")
		feature, urls = mapOf(body)
		want := map[string]any{"tilejson": "https://maps.example/base/public/" + step.tiles + "/basemap.json", "styles": map[string]any{
			"streets": "https://maps.example/base/assets/" + step.assets + "/styles/streets.json", "dark": "https://maps.example/base/assets/" + step.assets + "/styles/dark.json"}}
		got, _ := json.Marshal(urls)
		expected, _ := json.Marshal(want)
		if code != 200 || body["release"] != step.sha || body["release_revision"] != float64(step.revision) || string(got) != string(expected) || feature.(map[string]any)["available"] != true || cache != "no-store" {
			t.Errorf("%s: %d %v %q", step.name, code, body, cache)
		}
		for name, f := range body["features"].(map[string]any) {
			if name != "map" && f.(map[string]any)["available"] != false {
				t.Errorf("%s: %s advertised without a binding", step.name, name)
			}
		}
	}
	snapshot = releases.Snapshot{Revision: 4, SHA256: s2}
	code, body, _ = get("/api/v1/capabilities")
	feature, urls = mapOf(body)
	if code != 200 || body["release"] != s2 || urls != nil || feature.(map[string]any)["available"] != false || feature.(map[string]any)["reason"] != ReasonPublicUnbound {
		t.Errorf("capabilities-unbound-release: %d %v", code, body)
	}
	failure = errors.New("database unavailable")
	code, body, cache = get("/api/v1/capabilities")
	if code != 503 || body["error"].(map[string]any)["code"] != "RELEASE_UNAVAILABLE" || cache != "no-store" {
		t.Errorf("capabilities-release-unavailable: %d %v %q", code, body, cache)
	}
	failure = nil
	if code, _, _ = get("/api/v1/capabilities?release=" + s1); code != 400 {
		t.Errorf("capabilities-query-refused: %d", code)
	}
}
