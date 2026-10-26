// Package releasestartup loads an explicitly configured public serving process.
// It never registers artifacts, changes admission, publishes, or migrates data.
package releasestartup

import (
	"bytes"
	"encoding/json"
	"errors"
	"io"
	"net"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"unicode/utf8"

	"mapsservice.local/maps/internal/releasepool"
)

var ErrConfiguration = errors.New("INVALID_PUBLIC_STARTUP_CONFIGURATION")

type Config struct {
	Version              int             `json:"version"`
	Mode                 string          `json:"mode"`
	Listen               string          `json:"listen"`
	PublicURL            string          `json:"public_url"`
	WebDirectory         string          `json:"web_directory"`
	DatabaseFile         string          `json:"database_file"`
	CursorKeyFile        string          `json:"cursor_key_file"`
	DescriptorsDirectory string          `json:"descriptors_directory"`
	GraphDirectory       string          `json:"graph_directory"`
	GraphEngineURL       string          `json:"graph_engine_url"`
	ProfileCorpusFile    string          `json:"profile_corpus_file"`
	CoverageRelease      string          `json:"coverage_release"`
	PostalRelease        string          `json:"postal_release"`
	MapDirectory         string          `json:"map_directory"`
	AssetsDirectory      string          `json:"assets_directory"`
	MartinURL            string          `json:"martin_url"`
	SearchDirectory      string          `json:"search_directory"`
	DiscoveryRelease     string          `json:"discovery_release"`
	Analysis             *AnalysisConfig `json:"analysis,omitempty"`
	Controls             *ControlsConfig `json:"controls,omitempty"`
}

type ControlsConfig struct {
	DatabaseFile    string `json:"database_file"`
	CatalogueFile   string `json:"catalogue_file"`
	CatalogueSHA256 string `json:"catalogue_sha256"`
	LegalityFile    string `json:"legality_file"`
	LegalitySHA256  string `json:"legality_sha256"`
}

// Each feature has a separately supervised process on the same sealed graph.
// URLs are trusted host configuration; public requests cannot select a worker.
type AnalysisConfig struct {
	MatrixURL    string `json:"matrix_url"`
	IsochroneURL string `json:"isochrone_url"`
	MatchURL     string `json:"match_url"`
	OptimiseURL  string `json:"optimise_url"`
}

// ReadFile rejects symlinks, non-regular files and oversized input before reading.
func ReadFile(name string, limit int64) ([]byte, error) {
	resolved, err := filepath.EvalSymlinks(name)
	if err != nil || !filepath.IsAbs(name) || resolved != name {
		return nil, ErrConfiguration
	}
	f, err := os.Open(name)
	if err != nil {
		return nil, ErrConfiguration
	}
	defer f.Close()
	stat, err := f.Stat()
	if err != nil || !stat.Mode().IsRegular() || stat.Size() > limit {
		return nil, ErrConfiguration
	}
	raw, err := io.ReadAll(io.LimitReader(f, limit+1))
	if err != nil || int64(len(raw)) > limit {
		return nil, ErrConfiguration
	}
	return raw, nil
}

// Load rejects ambiguous JSON as well as unknown fields. Current native adapters
// accept engineering fixtures only: no configuration can enable production mode.
func Load(name string) (Config, error) {
	raw, err := ReadFile(name, 32<<10)
	if err != nil {
		return Config{}, err
	}
	return decode(raw)
}

func decode(raw []byte) (Config, error) {
	c := Config{}
	if len(raw) == 0 || len(raw) > 32<<10 || !utf8.Valid(raw) {
		return c, ErrConfiguration
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	d.UseNumber()
	var unique func(int) error
	unique = func(depth int) error {
		if depth > 4 {
			return ErrConfiguration
		}
		tok, e := d.Token()
		if e != nil {
			return ErrConfiguration
		}
		if tok == json.Delim('{') {
			seen := map[string]bool{}
			for d.More() {
				k, e := d.Token()
				key, ok := k.(string)
				if e != nil || !ok || seen[key] {
					return ErrConfiguration
				}
				seen[key] = true
				if unique(depth+1) != nil {
					return ErrConfiguration
				}
			}
			_, e = d.Token()
			return e
		}
		if tok == json.Delim('[') {
			return ErrConfiguration
		}
		return nil
	}
	if unique(0) != nil {
		return c, ErrConfiguration
	}
	if _, err := d.Token(); err != io.EOF {
		return c, ErrConfiguration
	}
	d = json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(&c) != nil || c.validate() != nil {
		return Config{}, ErrConfiguration
	}
	return c, nil
}

func (c Config) validate() error {
	if c.Version != 1 || c.Mode != "engineering" {
		return ErrConfiguration
	}
	host, port, err := net.SplitHostPort(c.Listen)
	if err != nil || host == "" || port == "" || port == "0" {
		return ErrConfiguration
	}
	u, err := url.Parse(c.PublicURL)
	if err != nil || u.Host == "" || u.User != nil || u.RawQuery != "" || u.Fragment != "" || u.RawPath != "" || !strings.HasSuffix(u.Path, "/") {
		return ErrConfiguration
	}
	if u.Scheme != "https" && !(u.Scheme == "http" && (u.Hostname() == "localhost" || net.ParseIP(u.Hostname()).IsLoopback())) {
		return ErrConfiguration
	}
	if _, err := (&releasepool.Manager{}).Handler(u.Path); err != nil {
		return ErrConfiguration
	}
	for _, p := range []string{c.WebDirectory, c.DatabaseFile, c.CursorKeyFile, c.DescriptorsDirectory, c.GraphDirectory, c.ProfileCorpusFile, c.MapDirectory, c.AssetsDirectory, c.SearchDirectory} {
		if !filepath.IsAbs(p) || filepath.Clean(p) != p {
			return ErrConfiguration
		}
	}
	if c.CoverageRelease == "" || c.PostalRelease == "" || c.DiscoveryRelease == "" {
		return ErrConfiguration
	}
	if c.Analysis != nil {
		seen := map[string]bool{}
		for _, raw := range []string{c.GraphEngineURL, c.Analysis.MatrixURL, c.Analysis.IsochroneURL, c.Analysis.MatchURL, c.Analysis.OptimiseURL} {
			v, e := url.Parse(raw)
			if e != nil || v.Scheme != "http" || v.Host == "" || v.User != nil || v.RawQuery != "" || v.ForceQuery || v.Fragment != "" || v.RawPath != "" || (v.Path != "" && v.Path != "/") {
				return ErrConfiguration
			}
			endpoint := strings.ToLower(v.Host)
			if seen[endpoint] {
				return ErrConfiguration
			}
			seen[endpoint] = true
		}
	}
	if c.Controls != nil {
		for _, p := range []string{c.Controls.DatabaseFile, c.Controls.CatalogueFile, c.Controls.LegalityFile} {
			if !filepath.IsAbs(p) || filepath.Clean(p) != p {
				return ErrConfiguration
			}
		}
		for _, h := range []string{c.Controls.CatalogueSHA256, c.Controls.LegalitySHA256} {
			if len(h) != 64 || strings.Trim(h, "0123456789abcdef") != "" {
				return ErrConfiguration
			}
		}
	}
	return nil
}
