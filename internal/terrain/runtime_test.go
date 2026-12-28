package terrain

import (
	"bytes"
	"context"
	"encoding/json"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/httpapi"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func runtimeFixture(t *testing.T, synthetic bool) (string, []byte) {
	t.Helper()
	root, raw, _ := rasterFixture(t, []float32{100, 200, 300, 500})
	var manifest RasterManifest
	if json.Unmarshal(raw, &manifest) != nil {
		t.Fatal("fixture manifest")
	}
	manifest.Metadata.Synthetic = synthetic
	if !synthetic {
		manifest.Metadata.Model = "surface"
	}
	raw, _ = json.Marshal(manifest)
	directory, e := filepath.EvalSymlinks(root.Name())
	if e != nil {
		t.Fatal(e)
	}
	if err := os.WriteFile(filepath.Join(directory, "manifest.json"), raw, 0600); err != nil {
		t.Fatal(err)
	}
	config, _ := json.Marshal(RuntimeConfig{Version: 1, Mode: "synthetic", ManifestSHA: digest.Hex(raw)})
	path := filepath.Join(directory, "config.json")
	if err := os.WriteFile(path, config, 0600); err != nil {
		t.Fatal(err)
	}
	return path, config
}
func TestRuntimeTerrainRequiresExplicitSyntheticPinsAndCurrentFiles(t *testing.T) {
	ctx := context.Background()
	handler, close, err := ConfiguredRuntime(ctx, "", "https://maps.test")
	close()
	if err != nil || handler != nil {
		t.Fatal("unconfigured terrain opened")
	}
	path, config := runtimeFixture(t, true)
	handler, close, err = ConfiguredRuntime(ctx, path, "https://maps.test")
	if err != nil {
		t.Fatal("configured synthetic runtime", err)
	}
	defer close()
	if got := runtimeRead(handler).Code; got != 200 {
		t.Fatal("synthetic capabilities", got)
	}
	if err := os.WriteFile(path, []byte(`{}`), 0600); err != nil {
		t.Fatal(err)
	}
	if got := runtimeRead(handler).Code; got != 503 {
		t.Fatal("Terrain configuration withdrawal remained available", got)
	}
	if err := os.WriteFile(path, config, 0600); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(filepath.Dir(path), "manifest.json"), []byte(`{}`), 0600); err != nil {
		t.Fatal(err)
	}
	if got := runtimeRead(handler).Code; got != 503 {
		t.Fatal("Terrain manifest drift remained available", got)
	}
	path, _ = runtimeFixture(t, false)
	handler, close, err = ConfiguredRuntime(ctx, path, "https://maps.test")
	close()
	if err == nil || handler != nil {
		t.Fatal("Terrain runtime admitted non-synthetic data")
	}
}

func runtimeRead(h http.Handler) *httptest.ResponseRecorder {
	w := httptest.NewRecorder()
	h.ServeHTTP(w, httptest.NewRequest("GET", "/terrain/capabilities.json", nil))
	return w
}

func TestMountedTerrainSharesServerCorrelationWithoutPrivateValues(t *testing.T) {
	path, _ := runtimeFixture(t, true)
	h, close, err := ConfiguredRuntime(context.Background(), path, "https://maps.test")
	if err != nil {
		t.Fatal(err)
	}
	defer close()
	var logs bytes.Buffer
	r := httptest.NewRequest("GET", "/terrain/config.json", nil)
	r.Header.Set("X-Request-ID", "untrusted-private-canary")
	w := httptest.NewRecorder()
	httpapi.NewTelemetry("edge", &logs).Wrap(h).ServeHTTP(w, r)
	id := w.Header().Get("X-Request-ID")
	if w.Code != 404 || len(id) != 32 || !strings.Contains(logs.String(), id) || strings.Contains(logs.String(), "untrusted-private-canary") {
		t.Fatal("Mounted terrain correlation or privacy mismatch")
	}
}
