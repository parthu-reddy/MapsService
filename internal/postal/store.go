// Package postal serves explicit immutable public postal release snapshots.
// It never promotes inactive ingestion candidates or chooses a latest release.
package postal

import (
	"context"
	"crypto/rand"
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"regexp"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"golang.org/x/sync/singleflight"
)

const OutputLimit = 1 << 20
const CandidateLimit = 128

var releasePattern = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)

// Six ASCII digits are preserved verbatim, including leading zeroes, matching
// the acquired-directory adapter. This is format validation, not existence.
func ValidCode(code string) bool {
	if len(code) != 6 {
		return false
	}
	for _, c := range code {
		if c < '0' || c > '9' {
			return false
		}
	}
	return true
}

type Issue struct {
	Status int
	Code   string
}

func (e *Issue) Error() string            { return e.Code }
func issue(status int, code string) error { return &Issue{status, code} }

type Store struct {
	pool      *pgxpool.Pool
	release   string
	synthetic bool
	cache     Cache
	key       []byte
	sf        singleflight.Group
}

func New(pool *pgxpool.Pool, release string, allowSynthetic bool) (*Store, error) {
	if pool == nil || !releasePattern.MatchString(release) {
		return nil, errors.New("invalid postal configuration")
	}
	key := make([]byte, 32)
	if _, err := rand.Read(key); err != nil {
		return nil, err
	}
	return &Store{pool: pool, release: release, synthetic: allowSynthetic, key: key}, nil
}

type Source struct {
	Role        string     `json:"role"`
	ID          string     `json:"source_id"`
	SHA256      string     `json:"sha256"`
	EffectiveAt *time.Time `json:"effective_at"`
	AcquiredAt  *time.Time `json:"acquired_at"`
}
type Release struct {
	ID                string   `json:"release_id"`
	Country           string   `json:"country_iso"`
	Kind              string   `json:"source_kind"`
	Directory         string   `json:"directory_release_id"`
	Boundary          string   `json:"boundary_release_id"`
	Coverage          string   `json:"coverage_release_id"`
	DirectoryComplete bool     `json:"directory_complete"`
	BoundaryComplete  bool     `json:"boundary_complete"`
	Sources           []Source `json:"sources"`
}
type Code struct {
	Country           string            `json:"country_iso"`
	Code              string            `json:"postal_code"`
	Status            string            `json:"status"`
	DirectoryPresent  bool              `json:"directory_present"`
	GeometryAvailable bool              `json:"geometry_available"`
	DatasetComplete   bool              `json:"dataset_complete"`
	State             string            `json:"state"`
	Offices           []json.RawMessage `json:"offices"`
	Release           Release           `json:"release"`
}
type Neighbor struct {
	Code          string  `json:"postal_code"`
	Relation      string  `json:"relation"`
	SharedBorderM float64 `json:"shared_border_m"`
}
type Neighborhood struct {
	Target           Code       `json:"target"`
	State            string     `json:"state"`
	Complete         bool       `json:"complete"`
	AdjacencyRelease string     `json:"adjacency_release_id"`
	Algorithm        string     `json:"algorithm_version"`
	Neighbors        []Neighbor `json:"neighbors"`
	TotalCount       int        `json:"total_count"`
	ReturnedCount    int        `json:"returned_count"`
	NextCursor       *string    `json:"next_cursor"`
}
type Match struct {
	Country    string `json:"country_iso"`
	Code       string `json:"postal_code"`
	OnBoundary bool   `json:"on_boundary"`
}
type PointResult struct {
	State     string  `json:"state"`
	Supported bool    `json:"supported_coverage"`
	Complete  bool    `json:"dataset_complete"`
	Ambiguous bool    `json:"ambiguous"`
	Matches   []Match `json:"matches"`
	Release   Release `json:"release"`
}

// read pins one repeatable-read transaction for metadata, entity and geometry.
// The login must be separately provisioned with only maps_spatial capability.
func (s *Store) read(ctx context.Context, f func(context.Context, pgx.Tx, Release) (any, error)) (any, error) {
	ctx, cancel := context.WithTimeout(ctx, 3*time.Second)
	defer cancel()
	tx, err := s.pool.BeginTx(ctx, pgx.TxOptions{IsoLevel: pgx.RepeatableRead, AccessMode: pgx.ReadOnly})
	if err != nil {
		return nil, issue(503, "POSTAL_UNAVAILABLE")
	}
	defer func() {
		c, stop := context.WithTimeout(context.Background(), time.Second)
		defer stop()
		_ = tx.Rollback(c)
	}()
	if _, err = tx.Exec(ctx, `SET LOCAL statement_timeout='2s'; SET LOCAL lock_timeout='500ms'; SET LOCAL search_path=pg_catalog; SET LOCAL ROLE maps_spatial`); err != nil {
		return nil, issue(503, "POSTAL_UNAVAILABLE")
	}
	var r Release
	err = tx.QueryRow(ctx, `SELECT id::text,country_iso,source_kind,directory_release_id::text,boundary_release_id::text,coverage_release_id::text,directory_complete,boundary_complete FROM spatial.postal_releases WHERE id=$1`, s.release).Scan(&r.ID, &r.Country, &r.Kind, &r.Directory, &r.Boundary, &r.Coverage, &r.DirectoryComplete, &r.BoundaryComplete)
	if errors.Is(err, pgx.ErrNoRows) {
		return nil, issue(503, "DATA_RELEASE_UNAVAILABLE")
	}
	if err != nil {
		return nil, issue(503, "POSTAL_UNAVAILABLE")
	}
	if r.Kind == "synthetic" && !s.synthetic {
		return nil, issue(503, "DATA_RELEASE_UNAVAILABLE")
	}
	r.Sources = []Source{}
	rows, err := tx.Query(ctx, `SELECT role,source_id,source_sha256,effective_at,acquired_at FROM spatial.postal_sources WHERE release_id=$1 ORDER BY role`, s.release)
	if err != nil {
		return nil, issue(503, "POSTAL_UNAVAILABLE")
	}
	for rows.Next() {
		var p Source
		if err = rows.Scan(&p.Role, &p.ID, &p.SHA256, &p.EffectiveAt, &p.AcquiredAt); err != nil {
			break
		}
		r.Sources = append(r.Sources, p)
	}
	rows.Close()
	if err != nil || rows.Err() != nil {
		return nil, issue(503, "POSTAL_UNAVAILABLE")
	}
	if len(r.Sources) != 3 {
		return nil, issue(503, "DATA_RELEASE_UNAVAILABLE")
	}
	value, err := f(ctx, tx, r)
	if err != nil {
		return nil, err
	}
	if err = tx.Commit(ctx); err != nil {
		return nil, issue(503, "POSTAL_UNAVAILABLE")
	}
	return value, nil
}
func loadCode(ctx context.Context, tx pgx.Tx, r Release, code string) (Code, error) {
	c := Code{Country: r.Country, Code: code, Release: r, Offices: []json.RawMessage{}}
	err := tx.QueryRow(ctx, `SELECT status,directory_present,dataset_complete,EXISTS(SELECT FROM spatial.postal_boundaries b WHERE b.release_id=c.release_id AND b.postal_code=c.postal_code) FROM spatial.postal_codes c WHERE release_id=$1 AND postal_code=$2`, r.ID, code).Scan(&c.Status, &c.DirectoryPresent, &c.DatasetComplete, &c.GeometryAvailable)
	if errors.Is(err, pgx.ErrNoRows) {
		if !r.DirectoryComplete {
			return c, issue(409, "INCOMPLETE_DATASET")
		}
		return c, issue(404, "UNKNOWN_POSTAL_CODE")
	}
	if err != nil {
		return c, issue(503, "POSTAL_UNAVAILABLE")
	}
	c.DatasetComplete = c.DatasetComplete && r.BoundaryComplete
	c.State = "AVAILABLE"
	if !c.GeometryAvailable {
		c.State = "GEOMETRY_UNAVAILABLE"
	} else if !c.DatasetComplete {
		c.State = "INCOMPLETE_DATASET"
	}
	var officeBytes int
	if err := tx.QueryRow(ctx, `SELECT coalesce(sum(octet_length(original_record::text)),0) FROM spatial.postal_offices WHERE release_id=$1 AND postal_code=$2`, r.ID, code).Scan(&officeBytes); err != nil {
		return c, issue(503, "POSTAL_UNAVAILABLE")
	}
	if officeBytes > OutputLimit {
		return c, issue(422, "TOO_COMPLEX")
	}
	rows, err := tx.Query(ctx, `SELECT original_record FROM spatial.postal_offices WHERE release_id=$1 AND postal_code=$2 ORDER BY source_office_id LIMIT 129`, r.ID, code)
	if err != nil {
		return c, issue(503, "POSTAL_UNAVAILABLE")
	}
	defer rows.Close()
	for rows.Next() {
		var raw json.RawMessage
		if err = rows.Scan(&raw); err != nil {
			return c, issue(503, "POSTAL_UNAVAILABLE")
		}
		c.Offices = append(c.Offices, raw)
	}
	if rows.Err() != nil {
		return c, issue(503, "POSTAL_UNAVAILABLE")
	}
	if len(c.Offices) > CandidateLimit {
		return c, issue(422, "TOO_COMPLEX")
	}
	return c, nil
}
func (s *Store) Lookup(ctx context.Context, code string) (any, error) {
	if !ValidCode(code) {
		return nil, issue(400, "MALFORMED_REQUEST")
	}
	sfKey := fmt.Sprintf("lookup:%s:%s", s.release, code)
	return s.coalesce(ctx, sfKey, func(workCtx context.Context) (any, error) {
		return s.read(workCtx, func(ctx context.Context, tx pgx.Tx, r Release) (any, error) { return loadCode(ctx, tx, r, code) })
	})
}
func (s *Store) Geometry(ctx context.Context, code string) (any, error) {
	if !ValidCode(code) {
		return nil, issue(400, "MALFORMED_REQUEST")
	}
	sfKey := fmt.Sprintf("geometry:%s:%s", s.release, code)
	return s.coalesce(ctx, sfKey, func(workCtx context.Context) (any, error) {
		return s.read(workCtx, func(ctx context.Context, tx pgx.Tx, r Release) (any, error) {
			c, err := loadCode(ctx, tx, r, code)
			if err != nil {
				return nil, err
			}
			if !c.GeometryAvailable {
				return nil, issue(404, "GEOMETRY_UNAVAILABLE")
			}
			var geom json.RawMessage
			var ids []string
			// 17 decimal places preserve binary64 coordinate precision. Never use MVT,
			// source geometry in another CRS, ST_Simplify or ST_AsGeoJSON's 9-digit default.
			err = tx.QueryRow(ctx, `SELECT public.ST_AsGeoJSON(canonical,17,0)::json,source_feature_ids FROM spatial.postal_boundaries WHERE release_id=$1 AND postal_code=$2`, r.ID, code).Scan(&geom, &ids)
			if err != nil {
				return nil, issue(503, "POSTAL_UNAVAILABLE")
			}
			return map[string]any{"type": "Feature", "id": r.Country + ":" + code, "geometry": geom, "properties": map[string]any{"country_iso": r.Country, "postal_code": code, "source_feature_ids": ids, "dataset_complete": c.DatasetComplete, "boundary_release_id": r.Boundary}, "release": r}, nil
		})
	})
}
func (s *Store) Neighbors(ctx context.Context, code string, corners bool) (any, error) {
	return s.NeighborPage(ctx, code, PageOptions{Corners: corners, Limit: CandidateLimit})
}

func (s *Store) coalesce(ctx context.Context, key string, fn func(context.Context) (any, error)) (any, error) {
	if ctx.Err() != nil {
		return nil, issue(503, "POSTAL_UNAVAILABLE")
	}
	ch := s.sf.DoChan(key, func() (any, error) {
		bgCtx, cancel := context.WithTimeout(context.WithoutCancel(ctx), 3*time.Second)
		defer cancel()
		return fn(bgCtx)
	})
	select {
	case <-ctx.Done():
		return nil, issue(503, "POSTAL_UNAVAILABLE")
	case res := <-ch:
		return res.Val, res.Err
	}
}

func (s *Store) NeighborPage(ctx context.Context, code string, options PageOptions) (any, error) {
	if !ValidCode(code) || options.Limit < 1 || options.Limit > CandidateLimit {
		return nil, issue(400, "MALFORMED_REQUEST")
	}
	var cursor pageCursor
	if options.Cursor != "" {
		if err := s.decodeCursor(options.Cursor, &cursor); err != nil {
			return nil, err
		}
	}
	sfKey := s.neighborFlightKey(code, options, cursor)
	return s.coalesce(ctx, sfKey, func(workCtx context.Context) (any, error) {
		return s.neighborPageRead(workCtx, code, options, cursor)
	})
}

func (s *Store) neighborFlightKey(code string, options PageOptions, cursor pageCursor) string {
	// A cursor bound to another page context must still reach the release
	// mismatch check, even if a valid request is already loading the same page.
	return fmt.Sprintf("neighbor:%s:%s:%t:%t:%d:%s:%s", s.release, code, options.Corners, options.Inline, options.Limit, cursor.Context, cursor.After)
}

func (s *Store) neighborPageRead(ctx context.Context, code string, options PageOptions, cursor pageCursor) (any, error) {
	return s.read(ctx, func(ctx context.Context, tx pgx.Tx, r Release) (any, error) {
		c, err := loadCode(ctx, tx, r, code)
		if err != nil {
			return nil, err
		}
		if !c.GeometryAvailable {
			return nil, issue(409, "GEOMETRY_UNAVAILABLE")
		}
		if !c.DatasetComplete {
			return nil, issue(409, "INCOMPLETE_DATASET")
		}
		n := Neighborhood{Target: c, Neighbors: []Neighbor{}, Complete: true}
		var boundary string
		err = tx.QueryRow(ctx, `SELECT adjacency_release_id::text,boundary_release_id::text,algorithm_version FROM spatial.postal_graphs WHERE release_id=$1`, r.ID).Scan(&n.AdjacencyRelease, &boundary, &n.Algorithm)
		if errors.Is(err, pgx.ErrNoRows) {
			return nil, issue(503, "ADJACENCY_UNAVAILABLE")
		}
		if err != nil {
			return nil, issue(503, "POSTAL_UNAVAILABLE")
		}
		if boundary != r.Boundary {
			return nil, issue(409, "RELEASE_MISMATCH")
		}
		context := pageContext{Release: r, Adjacency: n.AdjacencyRelease, Algorithm: n.Algorithm, Code: code, Corners: options.Corners, Inline: options.Inline, Limit: options.Limit}
		contextID := digest(context)
		if options.Cursor != "" && cursor.Context != contextID {
			return nil, issue(409, "RELEASE_MISMATCH")
		}
		cacheKey := "postal:v1:" + contextID + ":" + cursor.After
		// Metadata and graph compatibility are checked in the pinned database
		// snapshot even on a hit. The disposable cache can never admit a release.
		if body := s.cached(ctx, cacheKey); body != nil {
			return json.RawMessage(body), nil
		}
		rows, err := tx.Query(ctx, `SELECT CASE WHEN code_low=$2 THEN code_high ELSE code_low END,relation,shared_border_m FROM spatial.postal_relationships WHERE release_id=$1 AND (code_low=$2 OR code_high=$2) AND ($3 OR relation='EDGE_NEIGHBOUR') ORDER BY 1 LIMIT 129`, r.ID, code, options.Corners)
		if err != nil {
			return nil, issue(503, "POSTAL_UNAVAILABLE")
		}
		defer rows.Close()
		for rows.Next() {
			var v Neighbor
			if rows.Scan(&v.Code, &v.Relation, &v.SharedBorderM) != nil {
				return nil, issue(503, "POSTAL_UNAVAILABLE")
			}
			n.Neighbors = append(n.Neighbors, v)
		}
		if rows.Err() != nil {
			return nil, issue(503, "POSTAL_UNAVAILABLE")
		}
		if len(n.Neighbors) > CandidateLimit {
			return nil, issue(422, "TOO_COMPLEX")
		}
		n.TotalCount = len(n.Neighbors)
		n.State = "COMPLETE"
		if len(n.Neighbors) == 0 {
			n.State = "COMPLETE_EMPTY"
		}
		start := 0
		if cursor.After != "" {
			for start < len(n.Neighbors) && n.Neighbors[start].Code != cursor.After {
				start++
			}
			if start == len(n.Neighbors) {
				return nil, issue(400, "MALFORMED_REQUEST")
			}
			start++
		}
		end := min(start+options.Limit, len(n.Neighbors))
		n.Neighbors = n.Neighbors[start:end]
		n.ReturnedCount = len(n.Neighbors)
		if end < n.TotalCount {
			next := s.encodeCursor(pageCursor{Context: contextID, After: n.Neighbors[len(n.Neighbors)-1].Code, Expires: time.Now().Add(5 * time.Minute).Unix()})
			n.NextCursor = &next
		}
		var result any = n
		if options.Inline {
			features := []any{}
			codes := []string{}
			for _, neighbor := range n.Neighbors {
				codes = append(codes, neighbor.Code)
			}
			var vertices int
			if err := tx.QueryRow(ctx, `SELECT coalesce(sum(public.ST_NPoints(canonical)),0) FROM spatial.postal_boundaries WHERE release_id=$1 AND postal_code=ANY($2::text[])`, r.ID, codes).Scan(&vertices); err != nil {
				return nil, issue(503, "POSTAL_UNAVAILABLE")
			}
			if vertices > InlineVertexLimit {
				return nil, issue(422, "TOO_COMPLEX")
			}
			for _, neighbor := range n.Neighbors {
				var geometry json.RawMessage
				if err := tx.QueryRow(ctx, `SELECT public.ST_AsGeoJSON(canonical,17,0)::json FROM spatial.postal_boundaries WHERE release_id=$1 AND postal_code=$2`, r.ID, neighbor.Code).Scan(&geometry); err != nil {
					return nil, issue(503, "POSTAL_UNAVAILABLE")
				}
				features = append(features, map[string]any{"type": "Feature", "id": r.Country + ":" + neighbor.Code, "geometry": geometry, "properties": map[string]any{"country_iso": r.Country, "postal_code": neighbor.Code, "relation": neighbor.Relation, "shared_border_m": neighbor.SharedBorderM, "boundary_release_id": r.Boundary}})
			}
			result = map[string]any{"type": "FeatureCollection", "target": n.Target, "state": n.State, "complete": n.Complete, "adjacency_release_id": n.AdjacencyRelease, "algorithm_version": n.Algorithm, "total_count": n.TotalCount, "returned_count": n.ReturnedCount, "next_cursor": n.NextCursor, "features": features}
		}
		body, err := json.Marshal(result)
		if err != nil {
			return nil, issue(503, "POSTAL_UNAVAILABLE")
		}
		budget := SummaryLimit
		if options.Inline {
			budget = OutputLimit
		}
		if len(body) > budget {
			return nil, issue(422, "TOO_COMPLEX")
		}
		// Cursors expire; a short TTL cannot outlive any cursor already embedded
		// in a cached page. Complete-empty is the only cached negative result.
		s.cacheResult(ctx, cacheKey, body)
		return result, nil
	})
}
func (s *Store) pointFlightKey(lon, lat float64) string {
	// PostGIS evaluates exact binary64 coordinates. Rounding here could merge
	// requests on opposite sides of a postal or product coverage boundary.
	return fmt.Sprintf("atpoint:%s:%x:%x", s.release, math.Float64bits(lon), math.Float64bits(lat))
}

func (s *Store) AtPoint(ctx context.Context, lon, lat float64) (any, error) {
	sfKey := s.pointFlightKey(lon, lat)
	return s.coalesce(ctx, sfKey, func(workCtx context.Context) (any, error) {
		return s.read(workCtx, func(ctx context.Context, tx pgx.Tx, r Release) (any, error) {
			p := PointResult{Release: r, Complete: r.BoundaryComplete, Matches: []Match{}}
			var hasCoverage, codesComplete bool
			err := tx.QueryRow(ctx, `WITH c AS(SELECT public.ST_UnaryUnion(public.ST_Collect(canonical)) g FROM spatial.postal_coverage WHERE release_id=$1 AND purpose='product_supported') SELECT g IS NOT NULL,coalesce(public.ST_Covers(g,public.ST_SetSRID(public.ST_MakePoint($2,$3),4326)),false),NOT EXISTS(SELECT FROM spatial.postal_codes WHERE release_id=$1 AND NOT dataset_complete) FROM c`, r.ID, lon, lat).Scan(&hasCoverage, &p.Supported, &codesComplete)
			if err != nil {
				return nil, issue(503, "POSTAL_UNAVAILABLE")
			}
			if !hasCoverage {
				return nil, issue(503, "COVERAGE_UNAVAILABLE")
			}
			p.Complete = p.Complete && codesComplete
			if !p.Supported {
				p.State = "OUT_OF_COVERAGE"
				p.Complete = false
				return p, nil
			}
			rows, err := tx.Query(ctx, `WITH p AS(SELECT public.ST_SetSRID(public.ST_MakePoint($2,$3),4326) g) SELECT b.postal_code,NOT public.ST_Contains(b.canonical,p.g),c.dataset_complete FROM spatial.postal_boundaries b JOIN spatial.postal_codes c USING(release_id,postal_code),p WHERE b.release_id=$1 AND public.ST_Covers(b.canonical,p.g) ORDER BY b.postal_code LIMIT 129`, r.ID, lon, lat)
			if err != nil {
				return nil, issue(503, "POSTAL_UNAVAILABLE")
			}
			defer rows.Close()
			for rows.Next() {
				m := Match{Country: r.Country}
				var complete bool
				if rows.Scan(&m.Code, &m.OnBoundary, &complete) != nil {
					return nil, issue(503, "POSTAL_UNAVAILABLE")
				}
				p.Complete = p.Complete && complete
				p.Matches = append(p.Matches, m)
			}
			if rows.Err() != nil {
				return nil, issue(503, "POSTAL_UNAVAILABLE")
			}
			if len(p.Matches) > CandidateLimit {
				return nil, issue(422, "TOO_COMPLEX")
			}
			p.Ambiguous = len(p.Matches) > 1
			p.State = "MATCH"
			if p.Ambiguous {
				p.State = "AMBIGUOUS_MATCH"
			} else if len(p.Matches) == 0 {
				p.State = "COMPLETE_EMPTY"
			}
			if !p.Complete {
				p.State = "INCOMPLETE_DATASET"
			}
			return p, nil
		})
	})
}
