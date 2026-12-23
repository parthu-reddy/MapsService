// Package delivery is the spatial representation boundary. Domain adapters
// project data only inside locked current-authority transactions. The edge and
// resolver must be in the same trusted process; no request identity headers.
package delivery

import (
	"context"
	"crypto/aes"
	"crypto/cipher"
	"crypto/rand"
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"regexp"
	"strconv"
	"strings"
	"time"
	"unicode/utf8"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
)

const MaxResponse = 1048576

type Payload struct {
	Type string
	Data []byte
}
type View struct {
	Name    string
	Z, X, Y int
	Query   string
}

// Domain is trusted application code, never an arbitrary SQL/function selector.
// Public=true requires an explicit safe field projection, including for exports
// and tiles. Summary returns only a bounded searchable display record or nil.
type Domain interface {
	Project(context.Context, pgx.Tx, access.Resource, View) (Payload, error)
	Summary(context.Context, pgx.Tx, access.Resource, string) (json.RawMessage, error)
}

// RoutingSearch holds the routing-owned store and bounded projections. It is
// used only for search. Resource and export job paths retain their own stores.
type RoutingSearch struct {
	Store      access.Store
	SavedRoute func(context.Context, pgx.Tx, access.Resource, string) (json.RawMessage, error)
	RoadNote   func(context.Context, pgx.Tx, access.Identity, access.Resource, string) (json.RawMessage, error)
}

type Resolve func(*http.Request) (access.Identity, error)
type Handler struct {
	Controls          *httpapi.Controls
	Store             access.Store
	Domain            Domain
	RoutingSearch     *RoutingSearch
	Resolve           Resolve
	Origin            string
	AuthorizeMutation func(*http.Request) bool
	// CurrentPersonJobs requires a fresh principal for person execution.
	CurrentPersonJobs bool
	// Delegated work must use the originating current Java relay. Legacy
	// delivery fixtures do not configure these callbacks.
	InitiatingRelay     func(*http.Request) string
	ResolveJobInitiator func(context.Context, string) (access.Identity, error)
	cursor              cipher.AEAD
}

var uuid = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)

// New is explicit dependency wiring for an owning domain integration. Default
// product binaries do not mount a resource adapter or activate data releases.
func New(store access.Store, domain Domain, resolve Resolve, origin string) (*Handler, error) {
	if store.DB == nil || domain == nil || resolve == nil || origin == "" {
		return nil, errors.New("delivery dependencies missing")
	}
	key := make([]byte, 32)
	if _, err := rand.Read(key); err != nil {
		return nil, err
	}
	block, err := aes.NewCipher(key)
	if err != nil {
		return nil, err
	}
	aead, err := cipher.NewGCM(block)
	if err != nil {
		return nil, err
	}
	return &Handler{Store: store, Domain: domain, Resolve: resolve, Origin: origin, cursor: aead, Controls: httpapi.NewControls(httpapi.DefaultControlPolicy(origin))}, nil
}
func fail(w http.ResponseWriter, r *http.Request, err error) {
	status, code := 503, "AUTHORITY_UNAVAILABLE"
	switch {
	case errors.Is(err, access.ErrNotFound):
		status, code = 404, "NOT_FOUND"
	case errors.Is(err, access.ErrUnauthenticated):
		status, code = 401, "AUTHENTICATION_REQUIRED"
	case errors.Is(err, access.ErrDenied):
		status, code = 403, "DENIED"
	case errors.Is(err, errRate):
		status, code = 429, "RATE_LIMITED"
		w.Header().Set("Retry-After", "60")
	}
	httpapi.Fail(w, r, status, code, "The requested operation is unavailable.")
}
func malformed(w http.ResponseWriter, r *http.Request) {
	httpapi.Fail(w, r, 400, "MALFORMED_REQUEST", "Provide supported path and query parameters.")
}
func safe(p Payload) bool {
	return len(p.Data) <= MaxResponse && (p.Type == "application/json" || p.Type == "application/geo+json" || p.Type == "application/vnd.mapbox-vector-tile")
}
func send(w http.ResponseWriter, r *http.Request, p Payload, err error) {
	if err != nil {
		fail(w, r, err)
		return
	}
	if !safe(p) {
		fail(w, r, access.ErrUnavailable)
		return
	}
	w.Header().Set("Content-Type", p.Type)
	w.WriteHeader(200)
	_, _ = w.Write(p.Data)
}
func (h *Handler) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	h.Controls.Wrap(http.HandlerFunc(h.serveHTTP)).ServeHTTP(w, r)
}
func (h *Handler) serveHTTP(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Cache-Control", "private, no-store")
	w.Header().Add("Vary", "Cookie, Authorization")
	w.Header().Set("Referrer-Policy", "no-referrer")
	w.Header().Set("X-Content-Type-Options", "nosniff")
	// Do not redirect malformed/encoded aliases through ServeMux. No alternate
	// internal catalogue or function dispatch is accepted at this boundary.
	path := r.URL.Path
	if r.URL.EscapedPath() != path || strings.Contains(path, "//") || strings.Contains(path, "/./") || strings.Contains(path, "/../") {
		malformed(w, r)
		return
	}
	ctx, cancel := context.WithTimeout(r.Context(), 8*time.Second)
	defer cancel()
	r = r.WithContext(ctx)
	if strings.HasPrefix(path, "/api/v1/machine/resource-jobs/") {
		if h.CurrentPersonJobs && h.ResolveJobInitiator == nil {
			fail(w, r, access.ErrNotFound)
			return
		}
		h.machine(w, r)
		return
	}
	// Bearer credentials are confined to the explicit machine route, and cannot
	// be combined with a user's cookie to manufacture a delegated private read.
	if r.Header.Get("Authorization") != "" {
		fail(w, r, access.ErrUnauthenticated)
		return
	}
	p, err := h.Resolve(r)
	if err != nil {
		fail(w, r, err)
		return
	}
	if p != nil {
		issuer, subject, _, _ := p.Authority()
		if !h.Controls.AdmitActor(w, r, issuer, subject) {
			return
		}
	}
	if path == "/api/v1/resources" || path == "/api/v1/search/resources" {
		h.page(w, r, p)
		return
	}
	if h.CurrentPersonJobs && strings.HasPrefix(path, "/api/v1/resource-grants/") {
		h.changeGrant(w, r, p)
		return
	}
	if h.CurrentPersonJobs && path == "/api/v1/resource-jobs" {
		h.listJobs(w, r, p)
		return
	}
	if strings.HasPrefix(path, "/api/v1/resource-jobs/") {
		h.job(w, r, p)
		return
	}
	parts := strings.Split(strings.TrimPrefix(path, "/api/v1/resources/"), "/")
	if !strings.HasPrefix(path, "/api/v1/resources/") || len(parts) == 0 || !uuid.MatchString(parts[0]) {
		fail(w, r, access.ErrNotFound)
		return
	}
	id := parts[0]
	view := View{Name: "document"}
	action := "read"
	switch {
	case len(parts) == 1:
	case len(parts) == 2 && parts[1] == "export":
		view.Name = "export"
		action = "export"
	case len(parts) == 2 && parts[1] == "history":
		view.Name = "history"
		action = "history"
	case len(parts) == 2 && parts[1] == "export-jobs":
		h.enqueue(w, r, p, id)
		return
	case len(parts) == 5 && parts[1] == "tiles" && strings.HasSuffix(parts[4], ".mvt"):
		view.Name = "tile"
		var e1, e2, e3 error
		view.Z, e1 = strconv.Atoi(parts[2])
		view.X, e2 = strconv.Atoi(parts[3])
		view.Y, e3 = strconv.Atoi(strings.TrimSuffix(parts[4], ".mvt"))
		if e1 != nil || e2 != nil || e3 != nil || view.Z < 0 || view.Z > 22 || view.X < 0 || view.Y < 0 || view.X >= 1<<view.Z || view.Y >= 1<<view.Z {
			malformed(w, r)
			return
		}
	default:
		fail(w, r, access.ErrNotFound)
		return
	}
	if !httpapi.Method(w, r, "GET") || httpapi.RejectQuery(w, r) {
		return
	}
	var issuer, subject string
	if p != nil {
		issuer, subject, _, _ = p.Authority()
	}
	var out Payload
	var key string
	unchanged := false
	err = h.Store.Apply(ctx, p, action, id, 0, func(ctx context.Context, tx pgx.Tx, res access.Resource) error {
		// Apply has rechecked current grants; nothing is projected or matched before.
		rel, e := activeRelease(ctx, tx)
		if e != nil {
			return e
		}
		key = cacheKey(rel, issuer, subject, res, view)
		if unchanged = notModified(r.Header.Get("If-None-Match"), key); unchanged {
			return nil
		}
		out, e = h.Domain.Project(ctx, tx, res, view)
		if e == nil && !safe(out) {
			return access.ErrUnavailable
		}
		return e
	})
	if err == nil {
		w.Header().Set("ETag", `"`+key+`"`)
		w.Header().Set("X-Maps-Cache-Key", key)
		if unchanged {
			w.WriteHeader(http.StatusNotModified)
			return
		}
	}
	send(w, r, out, err)
}

type cursor struct {
	After, Issuer, Subject, Query, Path, Kind, Release string
	Routing                                            bool
	Limit                                              int
	Until, ReleaseRevision                             int64
}

func (h *Handler) seal(c cursor) string {
	raw, _ := json.Marshal(c)
	nonce := make([]byte, h.cursor.NonceSize())
	if _, err := rand.Read(nonce); err != nil {
		return ""
	}
	return base64.RawURLEncoding.EncodeToString(h.cursor.Seal(nonce, nonce, raw, []byte("resource-page-v1")))
}
func (h *Handler) page(w http.ResponseWriter, r *http.Request, p access.Identity) {
	if !httpapi.Method(w, r, "GET") || httpapi.RejectQuery(w, r, "cursor", "limit", "q", "kind") {
		return
	}
	limit := 20
	var err error
	if s := r.URL.Query().Get("limit"); s != "" {
		limit, err = strconv.Atoi(s)
	}
	query := r.URL.Query().Get("q")
	kind := r.URL.Query().Get("kind")
	search := r.URL.Path == "/api/v1/search/resources"
	if err != nil || limit < 1 || limit > 50 || len(query) > 128 || !utf8.ValidString(query) ||
		strings.ContainsRune(query, 0) || !search && (query != "" || kind != "") {
		malformed(w, r)
		return
	}
	switch kind {
	case "", "area", "saved_route", "metadata":
	default:
		malformed(w, r)
		return
	}
	var issuer, subject string
	if p != nil {
		issuer, subject, _, _ = p.Authority()
	}
	// A cursor continues only under the release it was issued for; a switch or
	// rollback (a new pointer revision) starts the caller's listing again.
	rel, err := h.release(r.Context())
	if err != nil {
		fail(w, r, err)
		return
	}
	c := cursor{Issuer: issuer, Subject: subject, Query: query, Path: r.URL.Path, Kind: kind, Limit: limit, Release: rel.SHA256, ReleaseRevision: rel.Revision, Until: time.Now().Add(5 * time.Minute).Unix()}
	c.Routing = kind == "saved_route" || kind == "metadata"
	canSearchRouting := search && kind != "area" && h.RoutingSearch != nil && (kind != "metadata" || h.RoutingSearch.RoadNote != nil)
	after := ""
	if token := r.URL.Query().Get("cursor"); token != "" {
		raw, e := base64.RawURLEncoding.DecodeString(token)
		n := h.cursor.NonceSize()
		if e != nil || len(raw) < n || len(raw) > 4096 {
			malformed(w, r)
			return
		}
		raw, e = h.cursor.Open(nil, raw[:n], raw[n:], []byte("resource-page-v1"))
		var old cursor
		if e != nil || json.Unmarshal(raw, &old) != nil || !c.continues(old, time.Now().Unix()) {
			malformed(w, r)
			return
		}
		c.Routing = old.Routing
		after = old.After
	}
	items := []json.RawMessage{}
	next := ""
	// Search filters authorized summaries, without exposing raw offsets, counts,
	// private candidates or snippets. Bound the scan, and fail rather than silently
	// truncating. A final nonempty page may have one empty continuation page.
	for scan := 0; scan < 100; scan++ {
		last := ""
		count := 0
		// A saved place is private to its own resource and has no summary. Skipping
		// it here keeps an owner's places from using up the bounded scan.
		store, predicate := h.Store, "r.kind<>'place'"
		if kind == "area" {
			predicate = "r.kind='area'"
		}
		if c.Routing {
			if !canSearchRouting {
				break
			}
			store, predicate = h.RoutingSearch.Store, "r.kind='saved_route'"
			if kind == "metadata" {
				predicate = "r.kind='metadata'"
			} else if kind == "" && h.RoutingSearch.RoadNote != nil {
				predicate = "r.kind IN ('saved_route','metadata')"
			}
		}
		err = store.PageWhere(r.Context(), p, after, limit, predicate, nil, func(ctx context.Context, tx pgx.Tx, resources []access.Resource) error {
			count = len(resources)
			for _, res := range resources {
				var summary json.RawMessage
				var e error
				switch {
				case !c.Routing:
					summary, e = h.Domain.Summary(ctx, tx, res, query)
				case res.Kind == "saved_route":
					summary, e = h.RoutingSearch.SavedRoute(ctx, tx, res, query)
				case res.Kind == "metadata":
					summary, e = h.RoutingSearch.RoadNote(ctx, tx, p, res, query)
				}
				if e != nil {
					return e
				}
				last = res.ID
				if summary != nil {
					if !json.Valid(summary) || len(summary) > 16384 {
						return access.ErrUnavailable
					}
					items = append(items, summary)
				}
			}
			return nil
		})
		if err != nil {
			fail(w, r, err)
			return
		}
		if len(items) > 0 {
			c.After = last
			next = h.seal(c)
			break
		}
		if count == 0 && (c.Routing || !canSearchRouting) {
			break
		}
		if scan == 99 {
			httpapi.Fail(w, r, 422, "TOO_COMPLEX", "Narrow the search.")
			return
		}
		if count == 0 {
			c.Routing, after = true, ""
		} else {
			after = last
		}
	}
	raw, _ := json.Marshal(struct {
		Items []json.RawMessage `json:"items"`
		Next  string            `json:"next_cursor,omitempty"`
	}{items, next})
	send(w, r, Payload{"application/json", raw}, nil)
}

// release reads the active pointer in its own short transaction on the spatial
// authority store, which alone holds the platform.release_active grant.
func (h *Handler) release(ctx context.Context) (Release, error) {
	tx, err := h.Store.DB.Begin(ctx)
	if err != nil {
		return Release{}, access.ErrUnavailable
	}
	defer func() { _ = tx.Rollback(context.WithoutCancel(ctx)) }()
	rel, err := activeRelease(ctx, tx)
	if err != nil {
		return Release{}, err
	}
	if tx.Commit(ctx) != nil {
		return Release{}, access.ErrUnavailable
	}
	return rel, nil
}
func randomID() (string, error) {
	raw := make([]byte, 16)
	if _, e := rand.Read(raw); e != nil {
		return "", e
	}
	raw[6] = raw[6]&15 | 64
	raw[8] = raw[8]&63 | 128
	return fmt.Sprintf("%x-%x-%x-%x-%x", raw[:4], raw[4:6], raw[6:8], raw[8:10], raw[10:]), nil
}
