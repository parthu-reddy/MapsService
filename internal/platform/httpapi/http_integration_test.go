package httpapi_test

import (
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"sync/atomic"
	"testing"

	"mapsservice.local/maps/internal/edge"
	"mapsservice.local/maps/internal/platform/server"
	"mapsservice.local/maps/internal/routing"
	"mapsservice.local/maps/internal/spatial"
)

type readyFlag struct{ atomic.Bool }

func (f *readyFlag) Ready() bool { return f.Load() }

func TestInjectedReadinessTransportContract(t *testing.T) {
	// Only the process owner injects a checker. HTTP input cannot enable it.
	flag := &readyFlag{}
	h := server.HandlerWithReadiness("spatial", spatial.Handler(), flag)
	srv := httptest.NewServer(h)
	defer srv.Close()
	for _, ready := range []bool{false, true, false} {
		flag.Store(ready)
		request, _ := http.NewRequest("GET", srv.URL+"/readyz", nil)
		request.Header.Set("X-Ready", "true")
		request.Header.Set("X-Forwarded-Host", "secret-canary.invalid")
		response, err := srv.Client().Do(request)
		if err != nil {
			t.Fatal(err)
		}
		raw, _ := io.ReadAll(response.Body)
		response.Body.Close()
		want := 503
		if ready {
			want = 200
		}
		if response.StatusCode != want || response.Header.Get("Cache-Control") != "no-store" || strings.Contains(string(raw), "secret-canary") {
			t.Fatal("readiness contract violated")
		}
		var body map[string]any
		if json.Unmarshal(raw, &body) != nil {
			t.Fatal("invalid readiness JSON")
		}
		if ready && (body["service"] != "spatial" || body["status"] != "ready" || len(body) != 2) {
			t.Fatal("invalid ready envelope")
		}
		if path := os.Getenv("MAPS_HTTP_EVIDENCE"); path != "" {
			f, err := os.OpenFile(path, os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0600)
			if err != nil {
				t.Fatal(err)
			}
			err = json.NewEncoder(f).Encode(observation{"spatial", "GET", "/readyz", want, raw, response.Header.Get("X-Request-ID")})
			f.Close()
			if err != nil {
				t.Fatal(err)
			}
		}
	}
}

type observation struct {
	Service   string          `json:"service"`
	Method    string          `json:"method"`
	Path      string          `json:"path"`
	Status    int             `json:"status"`
	Body      json.RawMessage `json:"body"`
	RequestID string          `json:"request_id"`
}

func assertHTTP(t *testing.T, kind string, h http.Handler, method, path, body string, want int, code string) observation {
	t.Helper()
	srv := httptest.NewServer(server.Handler(kind, h))
	defer srv.Close()
	req, err := http.NewRequest(method, srv.URL+path, strings.NewReader(body))
	if err != nil {
		t.Fatal(err)
	}
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("X-Request-ID", "untrusted-client-value")
	req.Header.Set("X-Forwarded-Host", "private-database.invalid")
	response, err := srv.Client().Do(req)
	if err != nil {
		t.Fatal(err)
	}
	defer response.Body.Close()
	raw, err := io.ReadAll(response.Body)
	if err != nil {
		t.Fatal(err)
	}
	if response.StatusCode != want {
		t.Fatalf("%s %s got %d %s, want %d", method, path, response.StatusCode, raw, want)
	}
	if !strings.HasPrefix(response.Header.Get("Content-Type"), "application/json") || response.Header.Get("Cache-Control") != "no-store" || response.Header.Get("X-Content-Type-Options") != "nosniff" {
		t.Fatalf("Missing transport protections: %+v", response.Header)
	}
	id := response.Header.Get("X-Request-ID")
	if len(id) != 32 || strings.Contains(string(raw), "private-database.invalid") {
		t.Fatal("Invalid correlation or untrusted host leaked")
	}
	if !json.Valid(raw) {
		t.Fatal("Non-JSON response")
	}
	var value map[string]any
	if err = json.Unmarshal(raw, &value); err != nil {
		t.Fatal(err)
	}
	if code != "" {
		e, ok := value["error"].(map[string]any)
		if !ok || e["code"] != code || e["request_id"] != id || len(e) != 3 {
			t.Fatalf("Unexpected typed error: %s", raw)
		}
	}
	o := observation{kind, method, strings.Split(path, "?")[0], response.StatusCode, raw, id}
	if path := os.Getenv("MAPS_HTTP_EVIDENCE"); path != "" {
		f, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_APPEND, 0600)
		if err != nil {
			t.Fatal(err)
		}
		err = json.NewEncoder(f).Encode(o)
		f.Close()
		if err != nil {
			t.Fatal(err)
		}
	}
	return o
}
func TestLifecycleAndDomainIsolation(t *testing.T) {
	for _, service := range []struct {
		kind    string
		handler http.Handler
		foreign string
	}{{"edge", edge.Handler(), "/api/v1/routes/calculate"}, {"spatial", spatial.Handler(), "/api/v1/capabilities"}, {"routing", routing.Handler(), "/api/v1/postal-codes/at-point"}} {
		t.Run(service.kind, func(t *testing.T) {
			o := assertHTTP(t, service.kind, service.handler, "GET", "/healthz", "", 200, "")
			var v map[string]string
			_ = json.Unmarshal(o.Body, &v)
			if v["service"] != service.kind || v["status"] != "live" {
				t.Fatal("Wrong health identity")
			}
			assertHTTP(t, service.kind, service.handler, "GET", "/readyz", "", 503, "NOT_READY")
			assertHTTP(t, service.kind, service.handler, "GET", service.foreign, "", 404, "NOT_FOUND")
			assertHTTP(t, service.kind, service.handler, "POST", "/healthz", "", 405, "METHOD_NOT_ALLOWED")
		})
	}
}
func TestEdgeReportsUnavailableWithoutInventedRelease(t *testing.T) {
	o := assertHTTP(t, "edge", edge.Handler(), "GET", "/api/v1/capabilities", "", 200, "")
	var v edge.Capabilities
	if err := json.Unmarshal(o.Body, &v); err != nil {
		t.Fatal(err)
	}
	if v.Release != nil || v.CountryISO != "IN" || v.APIVersion != "v1" || len(v.Features) != 6 {
		t.Fatal("Incorrect capability envelope")
	}
	for _, feature := range v.Features {
		if feature.Available || feature.Reason != "DATA_RELEASE_UNAVAILABLE" {
			t.Fatal("Unavailable feature advertised as ready")
		}
	}
	assertHTTP(t, "edge", edge.Handler(), "GET", "/api/v1/capabilities?release=private", "", 400, "MALFORMED_REQUEST")
}
func TestSpatialPointValidationAndUnavailableData(t *testing.T) {
	for _, q := range []string{"", "lon=77", "lon=77&lat=x", "lon=NaN&lat=12", "lon=Inf&lat=12", "lon=181&lat=12", "lon=77&lat=-91", "lon=77&lat=12&lon=78", "lon=77&lat=12&sql=secret", "lon=%ZZ&lat=12"} {
		t.Run(q, func(t *testing.T) {
			assertHTTP(t, "spatial", spatial.Handler(), "GET", "/api/v1/postal-codes/at-point?"+q, "", 400, "MALFORMED_REQUEST")
		})
	}
	for _, q := range []string{"lon=77.59&lat=12.97", "lon=-180&lat=-90", "lon=180&lat=90"} {
		t.Run(q, func(t *testing.T) {
			assertHTTP(t, "spatial", spatial.Handler(), "GET", "/api/v1/postal-codes/at-point?"+q, "", 503, "DATA_RELEASE_UNAVAILABLE")
		})
	}
}
func TestRoutingRequestValidationAndUnavailableGraph(t *testing.T) {
	valid := `{"locations":[{"lon":77.59,"lat":12.97},{"lon":77.60,"lat":12.98}],"profile":"car"}`
	for _, profile := range []string{"car", "bicycle", "pedestrian"} {
		t.Run(profile, func(t *testing.T) {
			assertHTTP(t, "routing", routing.Handler(), "POST", "/api/v1/routes/calculate", strings.Replace(valid, `"car"`, `"`+profile+`"`, 1), 503, "GRAPH_UNAVAILABLE")
		})
	}
	for _, body := range []string{"", `null`, `[]`, `{}`, valid + `{}`, strings.Replace(valid, `"profile":"car"`, `"profile":"car","profile":"bicycle"`, 1), strings.Replace(valid, `"lon":77.59`, `"lon":77.59,"lon":78`, 1), strings.Replace(valid, `"lon":77.59`, `"lon":null`, 1), strings.Replace(valid, `"lon":77.59`, `"lon":"77"`, 1), strings.Replace(valid, `"lon":77.59`, `"lon":181`, 1), strings.Replace(valid, `"lon":77.59`, `"lon":NaN`, 1), strings.Replace(valid, `"car"`, `"truck"`, 1), strings.Replace(valid, `"profile":"car"`, `"profile":"car","costing":{"speed":1}`, 1)} {
		t.Run(body, func(t *testing.T) {
			assertHTTP(t, "routing", routing.Handler(), "POST", "/api/v1/routes/calculate", body, 400, "MALFORMED_REQUEST")
		})
	}
	assertHTTP(t, "routing", routing.Handler(), "POST", "/api/v1/routes/calculate", strings.Repeat(" ", 4097), 413, "PAYLOAD_TOO_LARGE")
	assertHTTP(t, "routing", routing.Handler(), "POST", "/api/v1/routes/calculate", strings.Replace(valid, `77.59`, `1e309`, 1), 422, "UNSAFE_NUMBER")
	assertHTTP(t, "routing", routing.Handler(), "POST", "/api/v1/routes/calculate", valid+strings.Repeat(" ", 4096-len(valid)), 503, "GRAPH_UNAVAILABLE")
	assertHTTP(t, "routing", routing.Handler(), "GET", "/api/v1/routes/calculate", "", 405, "METHOD_NOT_ALLOWED")
}

func TestDisabledIdentityTransportContract(t *testing.T) {
	observation := assertHTTP(t, "edge", edge.Handler(), "GET", "/api/v1/auth/session", "", 200, "")
	var body map[string]any
	if json.Unmarshal(observation.Body, &body) != nil || body["available"] != false || body["authenticated"] != false || body["mfa"] != false || len(body) != 3 {
		t.Fatal("disabled identity cannot advertise authority")
	}
	assertHTTP(t, "edge", edge.Handler(), "GET", "/api/v1/auth/session?role=publisher", "", 400, "MALFORMED_REQUEST")
	assertHTTP(t, "edge", edge.Handler(), "POST", "/api/v1/auth/session", "", 405, "METHOD_NOT_ALLOWED")
}
