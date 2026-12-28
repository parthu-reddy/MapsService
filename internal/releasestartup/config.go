// Package releasestartup loads an explicitly configured public serving process.
// It never registers artifacts, changes admission, publishes, or migrates data.
package releasestartup

import (
	"errors"
	"io"
	"net"
	"net/url"
	"os"
	"path/filepath"
	"reflect"
	"strings"

	"mapsservice.local/maps/internal/countrymap"
	"mapsservice.local/maps/internal/nationalrelease"
	"mapsservice.local/maps/internal/platform/strictjson"
	"mapsservice.local/maps/internal/regionalmap"
	"mapsservice.local/maps/internal/releasepool"
)

var ErrConfiguration = errors.New("INVALID_PUBLIC_STARTUP_CONFIGURATION")

type Config struct {
	DatabasePoolConnections int `json:"database_pool_connections,omitempty"`
	// Up to three complete previous bundles; private host fields must match the
	// current host. Nested retention and browser-supplied bundle selection refuse.
	Retained map[string]Config   `json:"retained,omitempty"`
	Regional *regionalmap.Config `json:"regional,omitempty"`
	Country  *countrymap.Config  `json:"country,omitempty"`
	// National is the production mode's whole input: the admitted all-India
	// routing graph, postal boundaries and named places. Caddy serves the web.
	National             *nationalrelease.Config `json:"national,omitempty"`
	Version              int                     `json:"version"`
	Mode                 string                  `json:"mode"`
	Listen               string                  `json:"listen"`
	PublicURL            string                  `json:"public_url"`
	WebDirectory         string                  `json:"web_directory"`
	DatabaseFile         string                  `json:"database_file"`
	CursorKeyFile        string                  `json:"cursor_key_file"`
	DescriptorsDirectory string                  `json:"descriptors_directory"`
	GraphDirectory       string                  `json:"graph_directory"`
	GraphEngineURL       string                  `json:"graph_engine_url"`
	ProfileCorpusFile    string                  `json:"profile_corpus_file"`
	CoverageRelease      string                  `json:"coverage_release"`
	PostalRelease        string                  `json:"postal_release"`
	MapDirectory         string                  `json:"map_directory"`
	AssetsDirectory      string                  `json:"assets_directory"`
	MartinURL            string                  `json:"martin_url"`
	SearchDirectory      string                  `json:"search_directory"`
	DiscoveryRelease     string                  `json:"discovery_release"`
	Analysis             *AnalysisConfig         `json:"analysis,omitempty"`
	Controls             *ControlsConfig         `json:"controls,omitempty"`
	ManagedGraph         *ManagedGraphConfig     `json:"managed_graph,omitempty"`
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
// accept engineering fixtures; production mode serves only the national set.
func Load(name string) (Config, error) {
	raw, err := ReadFile(name, 32<<10)
	if err != nil {
		return Config{}, err
	}
	return decode(raw)
}

func decode(raw []byte) (Config, error) {
	c := Config{}
	if strictjson.Decode(raw, &c, strictjson.Rules{Bytes: 32 << 10, Depth: 6}) != nil || c.validate() != nil {
		return Config{}, ErrConfiguration
	}
	return c, nil
}

func (c Config) databaseConnections() int32 {
	if c.DatabasePoolConnections == 0 {
		return 4
	}
	return int32(c.DatabasePoolConnections)
}

// modes says what each mode needs. A mode refuses every field that it does not use, so a new mode is one entry and its check.
var modes = map[string]func(Config) error{
	"production":           Config.validateProduction,
	"regional_development": Config.validateRegional,
	"engineering":          Config.validateEngineering,
}

func (c Config) validate() error {
	check, known := modes[c.Mode]
	if !known || c.Version != 1 {
		return ErrConfiguration
	}
	return check(c)
}

// uses holds when c has no field but those of allowed, which copies the ones its mode reads.
func (c Config) uses(allowed Config) bool {
	allowed.Version, allowed.Mode, allowed.Listen = c.Version, c.Mode, c.Listen
	return reflect.DeepEqual(c, allowed)
}

// validateProduction admits the national set and nothing else.
func (c Config) validateProduction() error {
	host, port, err := net.SplitHostPort(c.Listen)
	if err != nil || net.ParseIP(host) == nil || port == "" || port == "0" {
		return ErrConfiguration
	}
	if c.National == nil || !nationalrelease.Valid(*c.National) || !c.uses(Config{National: c.National}) {
		return ErrConfiguration
	}
	return nil
}

// validateRegional admits one local map, with the country map on the same address.
func (c Config) validateRegional() error {
	if c.Regional == nil || !regionalmap.Valid(*c.Regional) || !c.uses(Config{Regional: c.Regional, Country: c.Country, PublicURL: c.PublicURL, WebDirectory: c.WebDirectory}) {
		return ErrConfiguration
	}
	host, port, err := net.SplitHostPort(c.Listen)
	if err != nil || host != "127.0.0.1" || port == "" || port == "0" || !cleanPath(c.WebDirectory) {
		return ErrConfiguration
	}
	u, err := url.Parse(c.PublicURL)
	if err != nil || !regionalmap.ValidPublicURL(c.PublicURL) || u.Scheme == "http" && u.Host != c.Listen || !servablePath(u) {
		return ErrConfiguration
	}
	if c.Country != nil && (u.Scheme != "http" || c.Country.PublicURL != "http://"+c.Listen+"/") {
		return ErrConfiguration
	}
	return nil
}

func (c Config) validateEngineering() error {
	if c.National != nil || c.Regional != nil || c.Country != nil || c.DatabasePoolConnections < 0 || c.DatabasePoolConnections > 8 {
		return ErrConfiguration
	}
	for _, check := range []func(Config) error{Config.validateRetained, Config.validateManagedTopology, Config.validateAddresses, Config.validateInputs, Config.validateAnalysis, Config.validateControls} {
		if check(c) != nil {
			return ErrConfiguration
		}
	}
	if c.ManagedGraph != nil {
		return c.validateManagedGraph()
	}
	return nil
}

// validateRetained admits earlier bundles of this same host, without any of their own.
func (c Config) validateRetained() error {
	if len(c.Retained) >= releasepool.MaxSets {
		return ErrConfiguration
	}
	for hash, previous := range c.Retained {
		sameHost := previous.DatabaseFile == c.DatabaseFile && previous.databaseConnections() == c.databaseConnections() && previous.CursorKeyFile == c.CursorKeyFile &&
			previous.PublicURL == c.PublicURL && previous.Listen == c.Listen && previous.WebDirectory == c.WebDirectory
		if !lowerSHA256(hash) || !sameHost || previous.Retained != nil || previous.Mode != "engineering" || previous.Version != 1 || previous.validateEngineering() != nil {
			return ErrConfiguration
		}
	}
	return nil
}

func (c Config) validateAddresses() error {
	host, port, err := net.SplitHostPort(c.Listen)
	if err != nil || host == "" || port == "" || port == "0" {
		return ErrConfiguration
	}
	u, err := url.Parse(c.PublicURL)
	if err != nil || u.Host == "" || u.User != nil || u.RawQuery != "" || u.Fragment != "" || u.RawPath != "" || !strings.HasSuffix(u.Path, "/") || !servablePath(u) {
		return ErrConfiguration
	}
	local := u.Hostname() == "localhost" || net.ParseIP(u.Hostname()).IsLoopback()
	if u.Scheme != "https" && !(u.Scheme == "http" && local) {
		return ErrConfiguration
	}
	return nil
}

func (c Config) validateInputs() error {
	for _, path := range []string{c.WebDirectory, c.DatabaseFile, c.CursorKeyFile, c.DescriptorsDirectory, c.GraphDirectory, c.ProfileCorpusFile, c.MapDirectory, c.AssetsDirectory, c.SearchDirectory} {
		if !cleanPath(path) {
			return ErrConfiguration
		}
	}
	if c.CoverageRelease == "" || c.PostalRelease == "" || c.DiscoveryRelease == "" {
		return ErrConfiguration
	}
	return nil
}

// validateAnalysis wants a plain HTTP address of its own for every worker.
func (c Config) validateAnalysis() error {
	if c.Analysis == nil {
		return nil
	}
	seen := map[string]bool{}
	for _, raw := range []string{c.GraphEngineURL, c.Analysis.MatrixURL, c.Analysis.IsochroneURL, c.Analysis.MatchURL, c.Analysis.OptimiseURL} {
		v, err := url.Parse(raw)
		if err != nil || v.Scheme != "http" || v.Host == "" || v.User != nil || v.RawQuery != "" || v.ForceQuery || v.Fragment != "" || v.RawPath != "" || (v.Path != "" && v.Path != "/") {
			return ErrConfiguration
		}
		endpoint := strings.ToLower(v.Host)
		if seen[endpoint] {
			return ErrConfiguration
		}
		seen[endpoint] = true
	}
	return nil
}

func (c Config) validateControls() error {
	if c.Controls == nil {
		return nil
	}
	if !cleanPath(c.Controls.DatabaseFile) || !cleanPath(c.Controls.CatalogueFile) || !cleanPath(c.Controls.LegalityFile) ||
		!lowerSHA256(c.Controls.CatalogueSHA256) || !lowerSHA256(c.Controls.LegalitySHA256) {
		return ErrConfiguration
	}
	return nil
}

func cleanPath(path string) bool { return filepath.IsAbs(path) && filepath.Clean(path) == path }

func lowerSHA256(hash string) bool {
	return len(hash) == 64 && strings.Trim(hash, "0123456789abcdef") == ""
}

// servablePath says whether the release pool can mount the public address.
func servablePath(u *url.URL) bool {
	_, err := (&releasepool.Manager{}).Handler(u.Path)
	return err == nil
}
