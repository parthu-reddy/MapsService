package releasestartup

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"sort"
	"strings"
	"sync"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/releasebootstrap"
	"mapsservice.local/maps/internal/releasepool"
	"mapsservice.local/maps/internal/releases"
)

// startup is one engineering start: what it opened so far, and the stage that a failure is logged with.
type startup struct {
	ctx      context.Context
	config   Config
	run      string
	started  time.Time
	stage    string
	db       *pgxpool.Pool
	registry releases.Store
	managed  []*managedGraph
	cleanups []func()
	once     sync.Once
}

// startEngineering verifies the durable active set and warms every actual backend before
// returning a handler. Failure closes all resources and never changes publication.
func startEngineering(parent context.Context, c Config) (*Host, error) {
	ctx, cancel := context.WithTimeout(parent, 90*time.Second)
	defer cancel()
	var entropy [16]byte
	_, _ = rand.Read(entropy[:])
	s := &startup{ctx: ctx, config: c, run: hex.EncodeToString(entropy[:]), started: time.Now(), stage: "configuration"}
	handler, err := s.open()
	if err != nil {
		s.fail(err)
		return nil, releasepool.ErrUnavailable
	}
	pool := s.db.Config()
	log.Info("public_startup_ready", "operation", "public_startup", "stage", "ready", "run_id", s.run, "duration_seconds", time.Since(s.started).Seconds(), "mode", "engineering", "database_pool_connections", s.db.Stat().TotalConns(), "database_pool_minimum", pool.MinConns, "database_pool_maximum", pool.MaxConns)
	return &Host{Handler: handler, close: s.close, drain: s.drain}, nil
}

func (s *startup) onClose(f func()) { s.cleanups = append(s.cleanups, f) }

func (s *startup) close() {
	s.once.Do(func() {
		for i := len(s.cleanups) - 1; i >= 0; i-- {
			s.cleanups[i]()
		}
	})
}

func (s *startup) drain(ctx context.Context) error {
	stops := make([]func(context.Context) error, 0, len(s.managed))
	for _, child := range s.managed {
		stops = append(stops, child.stop)
	}
	return drainManaged(ctx, stops)
}

// fail releases what was opened and logs the first cause; the caller only learns that the release is unavailable.
func (s *startup) fail(err error) {
	cleanup, done := context.WithTimeout(context.Background(), 40*time.Second)
	defer done()
	if e := s.drain(cleanup); e != nil {
		err = errors.Join(err, e)
		// Preserve the initial refusal; Stop has killed only its child.
		// Confirm reap before releasing the remaining resources.
		if s.drain(cleanup) == nil {
			s.close()
		}
	} else {
		s.close()
	}
	cause := "dependency_unavailable"
	if s.stage == "configuration" || errors.Is(err, ErrConfiguration) {
		cause = "configuration_invalid"
	}
	if errors.Is(err, database.ErrSchemaCompatibility) {
		cause = "schema_unsupported"
	}
	if s.ctx.Err() != nil {
		cause = "context_unavailable"
	}
	log.Error("public_startup_failed", "operation", "public_startup", "stage", s.stage, "run_id", s.run, "duration_seconds", time.Since(s.started).Seconds(), "error_kind", cause)
}

func (s *startup) open() (http.Handler, error) {
	if s.config.validate() != nil {
		return nil, ErrConfiguration
	}
	if err := s.connect(); err != nil {
		return nil, err
	}
	s.stage = "publication"
	s.registry = releases.Store{DB: s.db, Engineering: true}
	snapshot, err := s.registry.Current(s.ctx)
	if err != nil || snapshot.Manifest == nil || !snapshot.Synthetic {
		return nil, releasepool.ErrUnavailable
	}
	manager, err := s.warm(snapshot)
	if err != nil {
		return nil, err
	}
	u, _ := url.Parse(s.config.PublicURL)
	base := u.Path + "api/v1/release/"
	public, err := manager.Handler(base)
	if err != nil {
		return nil, err
	}
	// Final live readiness/admission/publication fence. A switch during startup
	// cannot silently select another release or expose a partly warmed set.
	s.stage = "activation"
	current, err := s.registry.Current(s.ctx)
	if err != nil || current.SHA256 != snapshot.SHA256 || current.Revision != snapshot.Revision {
		return nil, releasepool.ErrUnavailable
	}
	if releaseContext(s.ctx, public, base).Code != http.StatusOK {
		return nil, releasepool.ErrUnavailable
	}
	handler, err := s.web(u.Path, base, public)
	if err != nil {
		return nil, err
	}
	if s.ctx.Err() != nil {
		return nil, releasepool.ErrUnavailable
	}
	return handler, nil
}

// connect opens the database pool and proves every connection of it.
func (s *startup) connect() error {
	s.stage = "database_configuration"
	dsn, err := ReadFile(s.config.DatabaseFile, 16<<10)
	if err != nil {
		return err
	}
	pc, err := pgxpool.ParseConfig(strings.TrimSpace(string(dsn)))
	if err != nil {
		return ErrConfiguration
	}
	pc.MaxConns = s.config.databaseConnections()
	pc.MinConns = pc.MaxConns
	pc.ConnConfig.ConnectTimeout = 3 * time.Second
	database.ProtectPool(pc)
	if s.db, err = pgxpool.NewWithConfig(s.ctx, pc); err != nil {
		return err
	}
	s.onClose(s.db.Close)
	s.stage = "database_pool"
	if err = s.fillPool(pc.MaxConns); err != nil {
		return err
	}
	s.stage = "schema_compatibility"
	_, err = database.CheckSchema(s.ctx, s.db)
	return err
}

// Readiness includes the entire existing connection budget. Acquire all at
// once so every connection completes its own schema fence; release before
// any subsequent database call to preserve single-pool composition.
func (s *startup) fillPool(count int32) error {
	held := make([]*pgxpool.Conn, 0, count)
	defer func() {
		for _, connection := range held {
			connection.Release()
		}
	}()
	for range count {
		connection, err := s.db.Acquire(s.ctx)
		if errors.Is(err, database.ErrSchemaCompatibility) {
			s.stage = "schema_compatibility"
			return err
		}
		if err != nil {
			return releasepool.ErrUnavailable
		}
		held = append(held, connection)
		if connection.Ping(s.ctx) != nil {
			return releasepool.ErrUnavailable
		}
	}
	return nil
}

// warm builds the active release and every retained one, and checks each against its own durable manifest.
func (s *startup) warm(active releases.Snapshot) (*releasepool.Manager, error) {
	config := s.config
	if configured, ok := s.config.Retained[active.SHA256]; ok {
		config = configured
	}
	backends, err := s.backends(config, active)
	if err != nil {
		return nil, err
	}
	s.stage = "warm"
	manager, err := releasepool.New(s.registry, 10*time.Minute, 20*time.Second)
	if err != nil {
		return nil, err
	}
	if err = manager.Warm(s.ctx, active.SHA256, backends); err != nil {
		return nil, err
	}
	return manager, s.retain(manager, active.SHA256)
}

// Every retained bundle is trusted configuration, independently reconstructed
// and checked against its own durable manifest. Prepared candidates can warm
// before an explicit switch, but only the durable journal permits serving.
// Missing/outage bytes never fall back to the current bundle; listing a
// bundle cannot revive an expired or superseded publication generation.
func (s *startup) retain(manager *releasepool.Manager, active string) error {
	s.stage = "retention"
	bundles := s.config.bundles()
	hashes := make([]string, 0, len(bundles))
	for hash := range bundles {
		if hash != active {
			hashes = append(hashes, hash)
		}
	}
	sort.Strings(hashes)
	for _, hash := range hashes {
		retained, err := s.registry.Lookup(s.ctx, hash)
		if errors.Is(err, releases.ErrNativeRetired) {
			continue
		}
		if err != nil {
			return err
		}
		previous, err := s.backends(bundles[hash], retained)
		if err != nil {
			return err
		}
		s.stage = "retention"
		if err = manager.Warm(s.ctx, hash, previous); err != nil {
			return err
		}
	}
	return nil
}

// bundles are the releases that this host may serve after a switch, by the hash of their release set.
func (c Config) bundles() map[string]Config {
	all := make(map[string]Config, len(c.Retained)+1)
	for hash, previous := range c.Retained {
		all[hash] = previous
	}
	// A v2 primary has an explicit durable identity. Retain it after a switch,
	// even when it is no longer the active bundle chosen from Retained.
	if c.ManagedGraph != nil && c.ManagedGraph.Version == 2 {
		primary := c
		primary.Retained = nil
		all[c.ManagedGraph.ReleaseSetSHA256] = primary
	}
	return all
}

func (s *startup) openRoot(path string) (*os.Root, error) {
	r, err := os.OpenRoot(path)
	if err == nil {
		s.onClose(func() { _ = r.Close() })
	}
	return r, err
}

// releaseContext asks the release itself whether it can serve.
func releaseContext(ctx context.Context, public http.Handler, base string) *httptest.ResponseRecorder {
	w := httptest.NewRecorder()
	request, _ := http.NewRequestWithContext(ctx, http.MethodGet, "http://localhost"+base+"v1/context", nil)
	public.ServeHTTP(w, request)
	return w
}

// web joins the release, its start document, the health answers and the page files.
func (s *startup) web(path, base string, public http.Handler) (http.Handler, error) {
	s.stage = "web"
	web, err := s.openRoot(s.config.WebDirectory)
	if err != nil {
		return nil, err
	}
	if index, e := web.Stat("index.html"); e != nil || !index.Mode().IsRegular() {
		return nil, ErrConfiguration
	}
	bootstrap, err := releasebootstrap.New(releasebootstrap.Config{Base: base, Public: public})
	if err != nil {
		return nil, err
	}
	mux := http.NewServeMux()
	mux.Handle(base+"v1/", public)
	mux.Handle(base+"bootstrap", bootstrap)
	mux.HandleFunc("/healthz", healthAnswer(func(http.ResponseWriter, *http.Request) int { return http.StatusNoContent }))
	mux.HandleFunc("/readyz", healthAnswer(func(w http.ResponseWriter, r *http.Request) int {
		check := releaseContext(r.Context(), public, base)
		w.Header().Set("X-Request-ID", check.Header().Get("X-Request-ID"))
		if check.Code != http.StatusOK {
			return http.StatusServiceUnavailable
		}
		return http.StatusNoContent
	}))
	mux.Handle("/", pageFiles(path, http.FileServer(http.FS(web.FS()))))
	return mux, nil
}

func healthAnswer(status func(http.ResponseWriter, *http.Request) int) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "no-store")
		if r.Method != "GET" || r.URL.RawQuery != "" {
			w.WriteHeader(400)
			return
		}
		w.WriteHeader(status(w, r))
	}
}

// pageFiles serves the page and its assets below path, and no folder listing.
func pageFiles(path string, files http.Handler) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("X-Content-Type-Options", "nosniff")
		w.Header().Set("Cache-Control", "no-store")
		if r.Method != "GET" && r.Method != "HEAD" {
			w.WriteHeader(405)
			return
		}
		if r.URL.RawPath != "" || !strings.HasPrefix(r.URL.Path, path) {
			http.NotFound(w, r)
			return
		}
		name := strings.TrimPrefix(r.URL.Path, path)
		if name != "" && (!strings.HasPrefix(name, "assets/") || strings.Contains(name, "..") || strings.HasSuffix(name, "/")) {
			http.NotFound(w, r)
			return
		}
		cloned := r.Clone(r.Context())
		v := *r.URL
		v.Path = "/" + name
		cloned.URL = &v
		files.ServeHTTP(w, cloned)
	}
}
