package relations

import (
	"context"
	"crypto/hmac"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"errors"
	"sort"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/postal"
	"mapsservice.local/maps/internal/postalgraph"
)

type Analyzer struct {
	pool      *pgxpool.Pool
	key       []byte
	synthetic bool
}

func New(pool *pgxpool.Pool, key []byte, allowSynthetic bool) (*Analyzer, error) {
	if pool == nil || len(key) != 32 {
		return nil, errors.New("invalid relation configuration")
	}
	return &Analyzer{pool, append([]byte(nil), key...), allowSynthetic}, nil
}

type Result struct {
	ID            string   `json:"id"`
	Relation      string   `json:"relation"`
	SharedBorderM float64  `json:"shared_border_m"`
	DistanceM     *float64 `json:"distance_m"`
	DE9IM         string   `json:"de9im"`
	Within3M      bool     `json:"within_3m_diagnostic"`
}
type Page struct {
	CRS       string          `json:"crs"`
	Algorithm string          `json:"algorithm_version"`
	Context   string          `json:"analysis_sha256"`
	Release   *postal.Release `json:"release,omitempty"`
	Total     int             `json:"total_count"`
	Returned  int             `json:"returned_count"`
	Next      *string         `json:"next_cursor"`
	Results   []Result        `json:"results"`
	Geometry  json.RawMessage `json:"geometry,omitempty"`
}
type cursor struct {
	Context string `json:"context"`
	Offset  int    `json:"offset"`
	Expires int64  `json:"expires"`
}

func digest(raw []byte) string { v := sha256.Sum256(raw); return hex.EncodeToString(v[:]) }
func (a *Analyzer) seal(c cursor) string {
	raw, _ := json.Marshal(c)
	mac := hmac.New(sha256.New, a.key)
	mac.Write(raw)
	return base64.RawURLEncoding.EncodeToString(raw) + "." + base64.RawURLEncoding.EncodeToString(mac.Sum(nil))
}
func (a *Analyzer) open(raw string, expected string) (int, error) {
	parts := strings.Split(raw, ".")
	if len(parts) != 2 {
		return 0, problem(400, "INVALID_CURSOR")
	}
	b, e := base64.RawURLEncoding.DecodeString(parts[0])
	sig, e2 := base64.RawURLEncoding.DecodeString(parts[1])
	mac := hmac.New(sha256.New, a.key)
	mac.Write(b)
	var c cursor
	if e != nil || e2 != nil || !hmac.Equal(sig, mac.Sum(nil)) || strict(b, &c) != nil || c.Offset < 1 || c.Expires <= time.Now().Unix() {
		return 0, problem(400, "INVALID_CURSOR")
	}
	if c.Context != expected {
		return 0, problem(409, "RELEASE_MISMATCH")
	}
	return c.Offset, nil
}
func dbError(ctx context.Context, err error) error {
	if ctx.Err() != nil {
		return ctx.Err()
	}
	var p *pgconn.PgError
	if errors.As(err, &p) && (p.Code == "57014" || p.Code == "54000") {
		return problem(422, "TOO_COMPLEX")
	}
	return problem(503, "SPATIAL_UNAVAILABLE")
}

// Analyze admits trusted actor context, then freezes explicit geometries or a
// finite public postal selection. Its transaction and database capability are
// read-only; it has no cache, publication, grant or private-geometry adapter.
// AnalyzeIdentity is for the in-process Java guard. Maps approval is locked
// in the computation transaction, never inferred from the session's role.
func (a *Analyzer) AnalyzeIdentity(parent context.Context, principal access.Identity, q Request) (Page, error) {
	if principal == nil {
		return Page{}, problem(401, "AUTHENTICATION_REQUIRED")
	}
	principal, err := access.Current(parent, principal)
	if err != nil {
		return Page{}, authorityProblem(parent, err)
	}
	issuer, subject, _, _ := principal.Authority()
	if issuer == "" || subject == "" {
		return Page{}, problem(401, "AUTHENTICATION_REQUIRED")
	}
	scope, _ := json.Marshal([]string{issuer, subject})
	if q.Private != nil {
		return a.analyzePrivate(parent, principal, digest(scope), q)
	}
	return a.analyze(parent, Actor{ID: digest(scope), Approved: true}, q, func(ctx context.Context, tx pgx.Tx) error {
		var active, approved bool
		err := tx.QueryRow(ctx, `SELECT active,approved FROM spatial.actor_authorities WHERE issuer=$1 AND subject=$2 FOR SHARE`, issuer, subject).Scan(&active, &approved)
		if errors.Is(err, pgx.ErrNoRows) || err == nil && (!active || !approved) {
			return problem(403, "FORBIDDEN")
		}
		if err != nil {
			return dbError(ctx, err)
		}
		return nil
	}, func(ctx context.Context) error {
		_, err := access.Current(ctx, principal)
		return err
	})
}

// authorityProblem keeps an ended session as 401 and an unreachable identity
// authority as a dependency failure, never as a request for a new sign-in.
func authorityProblem(ctx context.Context, err error) error {
	if errors.Is(err, access.ErrUnauthenticated) {
		return problem(401, "AUTHENTICATION_REQUIRED")
	}
	return dbError(ctx, err)
}

func (a *Analyzer) Analyze(parent context.Context, actor Actor, q Request) (Page, error) {
	if q.Private != nil {
		return Page{}, problem(404, "SOURCE_UNAVAILABLE")
	}
	return a.analyze(parent, actor, q, nil, nil)
}

func (a *Analyzer) analyze(parent context.Context, actor Actor, q Request, authority func(context.Context, pgx.Tx) error, current func(context.Context) error) (Page, error) {
	page := Page{CRS: "EPSG:4326", Algorithm: postalgraph.Algorithm, Results: []Result{}}
	if actor.ID == "" {
		return page, problem(401, "AUTHENTICATION_REQUIRED")
	}
	if !actor.Approved {
		return page, problem(403, "FORBIDDEN")
	}
	if err := q.validate(); err != nil {
		return page, err
	}
	if err := parent.Err(); err != nil {
		return page, err
	}
	if a == nil || a.pool == nil {
		return page, problem(503, "SPATIAL_UNAVAILABLE")
	}
	ctx, cancel := context.WithTimeout(parent, 3*time.Second)
	defer cancel()
	// Sort copies: neither caller slices nor canonical geometries are mutated.
	q.Candidates = append([]Shape(nil), q.Candidates...)
	sort.Slice(q.Candidates, func(i, j int) bool { return q.Candidates[i].ID < q.Candidates[j].ID })
	if q.Selection != nil {
		s := *q.Selection
		s.Codes = append([]string(nil), s.Codes...)
		sort.Strings(s.Codes)
		q.Selection = &s
	}
	token := q.Cursor
	q.Cursor = ""
	body, _ := json.Marshal(q)
	page.Context = digest(append(append([]byte(actor.ID), 0), body...))
	// The original cursor is not part of the request identity.
	// Validation is repeated on every page, including source metadata/geometry.
	// Keep the token outside the canonical request used above.
	return a.run(ctx, q, page, token, authority, current)
}

func (a *Analyzer) run(ctx context.Context, q Request, page Page, token string, authority func(context.Context, pgx.Tx) error, current func(context.Context) error) (Page, error) {
	mode := pgx.ReadOnly
	if authority != nil {
		mode = pgx.ReadWrite
	} // PostgreSQL row locks require this mode.
	tx, err := a.pool.BeginTx(ctx, pgx.TxOptions{IsoLevel: pgx.RepeatableRead, AccessMode: mode})
	if err != nil {
		return page, dbError(ctx, err)
	}
	defer func() {
		c, stop := context.WithTimeout(context.Background(), time.Second)
		defer stop()
		_ = tx.Rollback(c)
	}()
	if _, err = tx.Exec(ctx, `SET LOCAL ROLE maps_spatial; SET LOCAL search_path=pg_catalog; SET LOCAL statement_timeout='2s'; SET LOCAL lock_timeout='500ms'; SET LOCAL idle_in_transaction_session_timeout='5s'; SET LOCAL jit=off`); err != nil {
		return page, dbError(ctx, err)
	}
	if authority != nil {
		if err := authority(ctx, tx); err != nil {
			return page, err
		}
	}
	page, err = a.compute(ctx, tx, q, page, token)
	if err != nil {
		return Page{}, err
	}
	if current != nil {
		if err = current(ctx); err != nil {
			return Page{}, authorityProblem(ctx, err)
		}
	}
	if err = tx.Commit(ctx); err != nil {
		return Page{}, dbError(ctx, err)
	}
	return page, nil
}

// compute uses its caller's transaction. No checkout or commit may occur here:
// private selections hold current actor, grant and resource locks through it.
func (a *Analyzer) compute(ctx context.Context, tx pgx.Tx, q Request, page Page, token string) (Page, error) {
	var err error
	shapes := q.Candidates
	if s := q.Selection; s != nil {
		var r postal.Release
		err = tx.QueryRow(ctx, `SELECT id::text,country_iso,source_kind,directory_release_id::text,boundary_release_id::text,coverage_release_id::text,directory_complete,boundary_complete FROM spatial.postal_releases WHERE id=$1`, s.Release).Scan(&r.ID, &r.Country, &r.Kind, &r.Directory, &r.Boundary, &r.Coverage, &r.DirectoryComplete, &r.BoundaryComplete)
		if errors.Is(err, pgx.ErrNoRows) {
			return page, problem(503, "DATA_RELEASE_UNAVAILABLE")
		}
		if err != nil {
			return page, dbError(ctx, err)
		}
		if r.Country != s.Country || r.Boundary != s.Boundary {
			return page, problem(409, "RELEASE_MISMATCH")
		}
		if r.Kind == "synthetic" && !a.synthetic {
			return page, problem(503, "DATA_RELEASE_UNAVAILABLE")
		}
		rows, e := tx.Query(ctx, `SELECT role,source_id,source_sha256,effective_at,acquired_at FROM spatial.postal_sources WHERE release_id=$1 ORDER BY role`, s.Release)
		if e != nil {
			return page, dbError(ctx, e)
		}
		r.Sources = []postal.Source{}
		for rows.Next() {
			var src postal.Source
			if e = rows.Scan(&src.Role, &src.ID, &src.SHA256, &src.EffectiveAt, &src.AcquiredAt); e != nil {
				break
			}
			r.Sources = append(r.Sources, src)
		}
		rows.Close()
		if e != nil {
			return page, dbError(ctx, e)
		}
		if rows.Err() != nil {
			return page, dbError(ctx, rows.Err())
		}
		if len(r.Sources) != 3 {
			return page, problem(503, "DATA_RELEASE_UNAVAILABLE")
		}
		page.Release = &r
		var count, vertices, size int
		err = tx.QueryRow(ctx, `SELECT count(*),coalesce(sum(public.ST_NPoints(canonical)),0),coalesce(sum(public.ST_MemSize(canonical)),0) FROM spatial.postal_boundaries WHERE release_id=$1 AND postal_code=ANY($2::text[])`, s.Release, s.Codes).Scan(&count, &vertices, &size)
		if err != nil {
			return page, dbError(ctx, err)
		}
		if count != len(s.Codes) {
			return page, problem(404, "GEOMETRY_UNAVAILABLE")
		}
		if vertices > VertexLimit || size > ByteLimit {
			return page, problem(422, "TOO_COMPLEX")
		}
		rows, e = tx.Query(ctx, `SELECT postal_code,public.ST_AsGeoJSON(canonical,17,0) FROM spatial.postal_boundaries WHERE release_id=$1 AND postal_code=ANY($2::text[]) ORDER BY postal_code`, s.Release, s.Codes)
		if e != nil {
			return page, dbError(ctx, e)
		}
		for rows.Next() {
			var shape Shape
			if e = rows.Scan(&shape.ID, &shape.Geometry); e != nil {
				break
			}
			shapes = append(shapes, shape)
		}
		rows.Close()
		if e != nil {
			return page, dbError(ctx, e)
		}
		if rows.Err() != nil {
			return page, dbError(ctx, rows.Err())
		}
		budget := complexity{}
		if e = geometry(q.Target.Geometry, &budget); e != nil {
			return page, e
		}
		for _, shape := range shapes {
			if e = geometry(shape.Geometry, &budget); e != nil {
				return page, e
			}
		}
	}
	// Bind pages to the actual admitted bytes and provenance, even if an
	// operator incorrectly edits an ostensibly immutable release in place.
	contextBytes, _ := json.Marshal(struct {
		Request string
		Target  Shape
		Shapes  []Shape
		Release *postal.Release
	}{page.Context, q.Target, shapes, page.Release})
	page.Context = digest(contextBytes)
	offset := 0
	if token != "" {
		offset, err = a.open(token, page.Context)
		if err != nil {
			return page, err
		}
	}
	page.Total = len(shapes)
	if offset >= len(shapes) {
		return page, problem(400, "INVALID_CURSOR")
	}
	end := min(offset+q.Limit, len(shapes))
	features := []any{}
	// Topology validity is checked for every admitted shape, not just the page.
	for _, shape := range append([]Shape{q.Target}, shapes...) {
		var valid bool
		if err = tx.QueryRow(ctx, `SELECT public.ST_IsValid(public.ST_GeomFromGeoJSON($1))`, string(shape.Geometry)).Scan(&valid); err != nil {
			return page, dbError(ctx, err)
		}
		if !valid {
			return page, problem(422, "INVALID_GEOMETRY")
		}
	}
	for _, shape := range shapes[offset:end] {
		var raw []byte
		var pair postalgraph.Pair
		if err = tx.QueryRow(ctx, `SELECT spatial.bounded_relation_v1(public.ST_SetSRID(public.ST_GeomFromGeoJSON($1),4326),public.ST_SetSRID(public.ST_GeomFromGeoJSON($2),4326))`, string(q.Target.Geometry), string(shape.Geometry)).Scan(&raw); err != nil {
			return page, dbError(ctx, err)
		}
		if json.Unmarshal(raw, &pair) != nil {
			return page, problem(503, "SPATIAL_UNAVAILABLE")
		}
		if pair.Relation == "INVALID_GEOMETRY" {
			return page, problem(422, "INVALID_GEOMETRY")
		}
		r := Result{shape.ID, pair.Relation, pair.SharedBorderM, pair.DistanceM, pair.DE9IM, false}
		if r.Relation == "PROXIMITY_DIAGNOSTIC" {
			r.Relation = "DISJOINT"
			r.Within3M = true
		}
		page.Results = append(page.Results, r)
		if q.Inline {
			features = append(features, map[string]any{"type": "Feature", "id": shape.ID, "properties": r, "geometry": shape.Geometry})
		}
	}
	page.Returned = len(page.Results)
	if end < len(shapes) {
		token := a.seal(cursor{page.Context, end, time.Now().Add(5 * time.Minute).Unix()})
		page.Next = &token
	}
	if q.Inline {
		page.Geometry, _ = json.Marshal(map[string]any{"type": "FeatureCollection", "features": features})
	}
	raw, _ := json.Marshal(page)
	if len(raw) > ByteLimit {
		return Page{}, problem(422, "TOO_COMPLEX")
	}
	return page, nil
}
