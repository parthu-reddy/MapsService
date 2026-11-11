package terrain

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"log/slog"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"time"

	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/runtimefile"
)

type RuntimeConfig struct {
	Version     int    `json:"version"`
	Mode        string `json:"mode"`
	ManifestSHA string `json:"manifest_sha256"`
}

// ConfiguredRuntime is an explicit operator composition, never source admission
// inferred from a browser or mutable request. This release accepts synthetic
// grids only; the existing independently approved real DEM fixture is separate.
func ConfiguredRuntime(ctx context.Context, path, origin string) (handler http.Handler, close func(), err error) {
	close = func() {}
	if path == "" {
		return nil, close, nil
	}
	started := time.Now()
	stage := "configuration"
	var entropy [16]byte
	_, _ = rand.Read(entropy[:])
	defer func() {
		if err != nil {
			close()
			handler = nil
			err = ErrUnavailable
			slog.New(slog.NewJSONHandler(os.Stderr, nil)).Error("terrain_startup_refused", "operation", "terrain_startup", "stage", stage, "run_id", hex.EncodeToString(entropy[:]), "elapsed_ms", time.Since(started).Milliseconds(), "cause", "configuration_or_source_unavailable")
		}
	}()
	raw, err := runtimefile.Read(path, 4096, false)
	var config RuntimeConfig
	if err != nil || httpapi.StrictObject(raw, &config) != nil || config.Version != 1 || config.Mode != "synthetic" || !hashPattern.MatchString(config.ManifestSHA) {
		return nil, close, ErrInput
	}
	u, e := url.Parse(origin)
	if e != nil || u.Scheme != "https" || u.Host == "" || u.Path != "" || u.User != nil || u.RawQuery != "" || u.Fragment != "" {
		return nil, close, ErrInput
	}
	configHash := digestManifest(raw)
	stage = "source"
	directory := filepath.Dir(path)
	root, err := os.OpenRoot(directory)
	if err != nil {
		return nil, close, err
	}
	close = func() { root.Close() }
	manifestPath := filepath.Join(directory, "manifest.json")
	raw, err = runtimefile.Read(manifestPath, 65536, false)
	if err != nil {
		return nil, close, err
	}
	raster, err := OpenRaster(ctx, root, raw, config.ManifestSHA)
	if err != nil {
		return nil, close, err
	}
	close = func() { raster.Close(); root.Close() }
	if !raster.Metadata().Synthetic || raster.Metadata().Model != "synthetic" {
		return nil, close, ErrInput
	}
	stage = "coverage"
	bounds, sampleBounds, err := raster.CoveredTileBounds(12)
	if err != nil {
		return nil, close, err
	}
	stage = "transport"
	current := func(ctx context.Context) error {
		if ctx.Err() != nil {
			return ctx.Err()
		}
		configRaw, configErr := runtimefile.Read(path, 4096, false)
		if configErr != nil || digestManifest(configRaw) != configHash {
			return ErrUnavailable
		}
		raw, err := runtimefile.Read(manifestPath, 65536, false)
		if err != nil || digestManifest(raw) != config.ManifestSHA || raster.Metadata().Release != "sha256:"+config.ManifestSHA {
			return ErrUnavailable
		}
		return nil
	}
	handler, err = NewHTTP(raster, HTTPConfig{PublicURL: origin + "/terrain/", Bounds: bounds, SampleBounds: &sampleBounds, MinZoom: 12, Check: current})
	return handler, close, err
}

func digestManifest(raw []byte) string { sum := sha256.Sum256(raw); return hex.EncodeToString(sum[:]) }
