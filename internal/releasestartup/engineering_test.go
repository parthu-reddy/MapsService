package releasestartup

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"log/slog"
	"net"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/releasepool"
	"mapsservice.local/maps/internal/releases"
)

// realDir is a temporary folder without a symbolic link in its path; private files are refused behind one.
func realDir(t *testing.T) string {
	t.Helper()
	dir, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	return dir
}

// logged runs f and returns the last line that it logged.
func logged(t *testing.T, f func()) map[string]any {
	t.Helper()
	var lines bytes.Buffer
	previous := log
	log = slog.New(slog.NewJSONHandler(&lines, nil))
	defer func() { log = previous }()
	f()
	all := strings.Split(strings.TrimSpace(lines.String()), "\n")
	var event map[string]any
	if err := json.Unmarshal([]byte(all[len(all)-1]), &event); err != nil {
		t.Fatal(err, lines.String())
	}
	return event
}

func TestAFailedStartupClosesInReverseAndNamesItsFirstCause(t *testing.T) {
	done, cancel := context.WithCancel(context.Background())
	cancel()
	for _, c := range []struct {
		ctx          context.Context
		stage, cause string
		err          error
	}{
		{context.Background(), "tiles", "dependency_unavailable", errors.New("private")},
		{context.Background(), "configuration", "configuration_invalid", errors.New("private")},
		{context.Background(), "tiles", "configuration_invalid", ErrConfiguration},
		{context.Background(), "database_pool", "schema_unsupported", fmt.Errorf("x: %w", database.ErrSchemaCompatibility)},
		{done, "tiles", "context_unavailable", ErrConfiguration},
	} {
		var order []int
		s := &startup{ctx: c.ctx, run: "r", started: time.Now(), stage: c.stage}
		for i := range 3 {
			s.onClose(func() { order = append(order, i) })
		}
		event := logged(t, func() { s.fail(c.err) })
		if event["error_kind"] != c.cause || event["stage"] != c.stage || event["run_id"] != "r" || strings.Contains(fmt.Sprint(event), "private") {
			t.Error(c.cause, event)
		}
		if s.close(); !slices.Equal(order, []int{2, 1, 0}) {
			t.Error("closed", order)
		}
	}
}

func TestStartupNamesTheDatabaseStageThatFailed(t *testing.T) {
	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	address := listener.Addr().(*net.TCPAddr)
	listener.Close() // nobody answers there any more
	c := configuration()
	c.DatabaseFile = filepath.Join(realDir(t), "dsn")
	for text, want := range map[string]string{
		"": "database_configuration", "host=127.0.0.1 port=none": "database_configuration",
		fmt.Sprintf("host=127.0.0.1 port=%d user=nobody dbname=none sslmode=disable", address.Port): "database_pool",
	} {
		_ = os.Remove(c.DatabaseFile)
		if text != "" {
			if err = os.WriteFile(c.DatabaseFile, []byte(text), 0600); err != nil {
				t.Fatal(err)
			}
		}
		event := logged(t, func() {
			if host, err := Start(context.Background(), c); host != nil || err != releasepool.ErrUnavailable {
				t.Error("started, or told the cause", err)
			}
		})
		if event["stage"] != want {
			t.Error(want, event)
		}
	}
}

func TestEveryKnownModeHasAStart(t *testing.T) {
	for mode := range modes {
		if starters[mode] == nil {
			t.Error(mode)
		}
	}
	if len(starters) != len(modes) {
		t.Error("a start without a check")
	}
	for _, mode := range []string{"production", "regional_development", "unknown"} {
		if host, err := Start(context.Background(), Config{Mode: mode}); host != nil || err == nil {
			t.Error(mode, "started without a configuration")
		}
	}
}

func TestAManagedPrimaryStaysAmongTheBundles(t *testing.T) {
	a, b := strings.Repeat("a", 64), strings.Repeat("b", 64)
	c := configuration()
	c.Retained = map[string]Config{a: configuration()}
	if got := c.bundles(); len(got) != 1 {
		t.Fatal(got)
	}
	c.ManagedGraph = &ManagedGraphConfig{Version: 1, ReleaseSetSHA256: b}
	if got := c.bundles(); len(got) != 1 {
		t.Fatal("a version 1 primary has no durable identity")
	}
	c.ManagedGraph.Version = 2
	if got := c.bundles(); len(got) != 2 || got[b].Retained != nil || got[b].ManagedGraph != c.ManagedGraph || len(c.Retained) != 1 {
		t.Fatal(got)
	}
}

func TestThePageAndItsHealth(t *testing.T) {
	web := t.TempDir()
	if err := os.MkdirAll(filepath.Join(web, "assets", "inner"), 0700); err != nil {
		t.Fatal(err)
	}
	for name, text := range map[string]string{"index.html": "page", "assets/a.js": "code", "private.txt": "secret"} {
		if err := os.WriteFile(filepath.Join(web, name), []byte(text), 0600); err != nil {
			t.Fatal(err)
		}
	}
	s := &startup{ctx: context.Background(), config: Config{WebDirectory: web}}
	defer s.close()
	ready := http.StatusOK
	public := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("X-Request-ID", "from-release")
		w.WriteHeader(ready)
	})
	handler, err := s.web("/maps/", "/maps/api/v1/release/", public)
	if err != nil {
		t.Fatal(err)
	}
	ask := func(method, target string) *httptest.ResponseRecorder {
		w := httptest.NewRecorder()
		handler.ServeHTTP(w, httptest.NewRequest(method, target, nil))
		return w
	}
	for _, c := range []struct {
		method, target string
		status         int
		body           string
	}{
		{"GET", "/healthz", 204, ""}, {"POST", "/healthz", 400, ""}, {"GET", "/healthz?x=1", 400, ""},
		{"GET", "/readyz", 204, ""}, {"HEAD", "/readyz", 400, ""},
		{"GET", "/maps/", 200, "page"}, {"HEAD", "/maps/", 200, ""}, {"GET", "/maps/assets/a.js", 200, "code"},
		{"POST", "/maps/", 405, ""}, {"GET", "/other/", 404, ""}, {"GET", "/maps/private.txt", 404, ""},
		{"GET", "/maps/assets/", 404, ""}, {"GET", "/maps/assets/inner/", 404, ""}, {"GET", "/maps/assets/a%2Ejs", 404, ""},
		{"GET", "/maps/assets%2Fa.js", 404, ""}, {"GET", "/maps/assets/..private", 404, ""},
		{"GET", "/maps/api/v1/release/v1/context", 200, ""},
	} {
		w := ask(c.method, c.target)
		if w.Code != c.status || c.body != "" && w.Body.String() != c.body || strings.Contains(w.Body.String(), "secret") {
			t.Error(c, w.Code, w.Body)
		}
		if !strings.Contains(c.target, "/api/") && w.Header().Get("Cache-Control") != "no-store" {
			t.Error(c, "may be cached")
		}
	}
	ready = http.StatusServiceUnavailable
	if w := ask("GET", "/readyz"); w.Code != 503 || w.Header().Get("X-Request-ID") != "from-release" {
		t.Error("ready without a release", w.Code)
	}
	if w := ask("GET", "/healthz"); w.Code != 204 {
		t.Error("alive depends on the release")
	}
	if err = os.Remove(filepath.Join(web, "index.html")); err != nil {
		t.Fatal(err)
	}
	if _, err = s.web("/maps/", "/maps/api/v1/release/", public); err != ErrConfiguration {
		t.Error("served without a page", err)
	}
}

func TestCountryOptionsAnswerOnlyTheExactRequest(t *testing.T) {
	public, _ := url.Parse("https://maps.example/")
	options := countryOptions{public, "https://maps.example/country/"}
	for target, status := range map[string]int{
		"https://maps.example/api/v1/release/map-options.json": 200, "https://other.example/api/v1/release/map-options.json": 400,
		"https://maps.example/api/v1/release/map-options.json?": 400, "https://maps.example/api/v1/release/map-options.json?x=1": 400,
		"https://maps.example/api/v1/release/map%2Doptions.json": 400,
	} {
		w := httptest.NewRecorder()
		event := logged(t, func() {
			options.ServeHTTP(w, httptest.NewRequest("GET", target, nil))
			log.Info("end")
		})
		if w.Code != status || w.Header().Get("Cache-Control") != "no-store" || len(w.Header().Get("X-Request-ID")) != 32 || event["msg"] != "end" {
			t.Error(target, w.Code)
		}
		if status == 200 && strings.TrimSpace(w.Body.String()) != `{"country_url":"https://maps.example/country/preview.json","version":1}` {
			t.Error(w.Body)
		}
	}
	w := httptest.NewRecorder()
	if options.ServeHTTP(w, httptest.NewRequest("POST", "https://maps.example/", nil)); w.Code != 400 {
		t.Error("POST", w.Code)
	}
}

func TestABundleTakesOnlyWhatItsManifestNames(t *testing.T) {
	dir := realDir(t)
	b := &bundle{startup: &startup{ctx: context.Background()}, config: Config{DescriptorsDirectory: dir, CursorKeyFile: filepath.Join(dir, "key")},
		descriptors: map[string][]byte{}, artifacts: map[string]releases.Artifact{}}
	b.manifest.Components = map[string]releases.Ref{"graph": {SHA256: strings.Repeat("a", 64)}}
	if b.describe() == nil || b.stage != "descriptors" {
		t.Error("a missing descriptor was accepted")
	}
	if err := os.WriteFile(filepath.Join(dir, "graph.json"), []byte(`{}`), 0600); err != nil {
		t.Fatal(err)
	}
	if b.describe() != ErrConfiguration || len(b.descriptors) != 0 {
		t.Error("another descriptor was accepted")
	}
	for size, ok := range map[int]bool{0: false, 31: false, 32: true, 33: false} {
		_ = os.Remove(b.config.CursorKeyFile)
		if err := os.WriteFile(b.config.CursorKeyFile, bytes.Repeat([]byte{7}, size), 0600); err != nil {
			t.Fatal(err)
		}
		if key, err := b.cursorKey(); (err == nil) != ok || ok && len(key) != 32 {
			t.Error(size, err)
		}
	}
	for body, want := range map[string]string{`{"coverage_snapshot":"c1"}`: "c1", `no`: ""} {
		got, err := b.coverageSnapshot(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { _, _ = w.Write([]byte(body)) }))
		if got != want || (err == nil) != (want != "") {
			t.Error(body, got, err)
		}
	}
	if _, err := b.coverageSnapshot(http.NotFoundHandler()); err != releasepool.ErrUnavailable {
		t.Error("a refusal was taken as an answer")
	}
	if analyses, err := b.analyses(routes{}); analyses != nil || err != nil {
		t.Error("analyses without a configuration")
	}
}
