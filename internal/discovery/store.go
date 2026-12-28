package discovery

import (
	"context"
	"crypto/aes"
	"crypto/cipher"
	"crypto/rand"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"errors"
	"os"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/searchindex"
)

type Release struct {
	ID                 string     `json:"release_id"`
	Index              string     `json:"index_release"`
	SourceID           string     `json:"source_id"`
	SourceSHA          string     `json:"source_sha256"`
	PreparedSHA        string     `json:"prepared_sha256"`
	Coverage           string     `json:"coverage_release_id"`
	EffectiveAt        *time.Time `json:"source_effective_at"`
	ProductionAdmitted bool       `json:"production_admitted"`
}

// Feature is one place. OSMType and OSMID are empty for a place that is not from OpenStreetMap.
type Feature struct {
	Label          *Label            `json:"label,omitempty"`
	ID             string            `json:"id"`
	OSMType        string            `json:"osm_type,omitempty"`
	OSMID          string            `json:"osm_id,omitempty"`
	Name           *string           `json:"name"`
	Category       *string           `json:"category"`
	Group          string            `json:"group,omitempty"` // the map filter that shows it; only the national search fills it
	Names          map[string]string `json:"names"`
	Address        map[string]string `json:"address"`
	Geometry       json.RawMessage   `json:"geometry"`
	GeometryStatus string            `json:"geometry_status"`
	Supported      bool              `json:"supported_coverage"`
	Match          string            `json:"match,omitempty"` // "near" when a word of the name is spelled otherwise than typed
	Distance       *float64          `json:"distance_m"`
	// Details are a few checked facts about one place; only the national lookup fills them.
	Details map[string]string `json:"details,omitempty"`
}
type Page struct {
	RankingPolicy  string          `json:"ranking_policy,omitempty"`
	Interpretation *Interpretation `json:"interpretation,omitempty"`
	Release        Release         `json:"release"`
	Features       []Feature       `json:"features"`
	Next           *string         `json:"next_cursor"`
	Exhaustive     bool            `json:"exhaustive"`
}
type Store struct {
	pool           *pgxpool.Pool
	release, index string
	aead           cipher.AEAD
	now            func() time.Time
	pinned         *Binding
}

func New(pool *pgxpool.Pool, release, index string, key []byte) (*Store, error) {
	if pool == nil || !releaseID.MatchString(release) || len(index) != 71 || index[:7] != "sha256:" || !digestPattern.MatchString(index[7:]) || len(key) != 32 {
		return nil, problem(503, "SEARCH_UNAVAILABLE")
	}
	b, e := aes.NewCipher(key)
	if e != nil {
		return nil, e
	}
	a, e := cipher.NewGCM(b)
	if e != nil {
		return nil, e
	}
	return &Store{pool: pool, release: release, index: index, aead: a, now: time.Now}, nil
}

// BuildCandidate is operator-only and has no activation operation. It copies
// an exactly matched P04 projection and sealed W01 source into independent
// read models. Only tiny synthetic adapters are accepted at this stage.
func BuildCandidate(parent context.Context, conn *pgx.Conn, release, coverage string, input *ingestion.OSM, indexRoot *os.Root) error {
	if conn == nil || input == nil || indexRoot == nil || !input.Source.Synthetic || !releaseID.MatchString(release) || !releaseID.MatchString(coverage) {
		return problem(400, "INVALID_SEARCH_CANDIDATE")
	}
	projectionBytes, err := json.Marshal(input.Public)
	if err != nil || digest.Hex(projectionBytes) != input.PreparedSHA || digest.Hex(input.XML) != input.Source.SHA256 {
		return problem(409, "SOURCE_CONTEXT_MISMATCH")
	}
	m, e := searchindex.Verify(parent, indexRoot)
	if e != nil || m.Files["source.osm"] != input.Source.SHA256 || m.Files["osm-config.json"] != input.ConfigSHA {
		return problem(409, "SOURCE_CONTEXT_MISMATCH")
	}
	ctx, cancel := context.WithTimeout(parent, 10*time.Second)
	defer cancel()
	tx, e := conn.BeginTx(ctx, pgx.TxOptions{IsoLevel: pgx.Serializable})
	if e != nil {
		return problem(503, "SEARCH_UNAVAILABLE")
	}
	defer tx.Rollback(context.Background())
	if _, e = tx.Exec(ctx, `SET LOCAL ROLE maps_migrator; SET LOCAL search_path=pg_catalog; SET LOCAL statement_timeout='5s'; SET LOCAL lock_timeout='500ms'`); e != nil {
		return problem(503, "SEARCH_UNAVAILABLE")
	}
	var regions, vertices int
	e = tx.QueryRow(ctx, `SELECT count(*),coalesce(sum(public.ST_NPoints(canonical)),0) FROM spatial.postal_coverage WHERE release_id=$1 AND purpose='product_supported'`, coverage).Scan(&regions, &vertices)
	if e != nil || regions == 0 {
		return problem(503, "COVERAGE_UNAVAILABLE")
	}
	if regions > 64 || vertices > 10000 {
		return problem(422, "TOO_COMPLEX")
	}
	_, e = tx.Exec(ctx, `INSERT INTO spatial.discovery_releases(id,index_release,source_id,source_sha256,prepared_sha256,coverage_release_id,coverage) SELECT $1,$2,$3,$4,$5,$6,public.ST_Multi(public.ST_UnaryUnion(public.ST_Collect(canonical))) FROM spatial.postal_coverage WHERE release_id=$6 AND purpose='product_supported'`, release, m.Release, input.Source.SourceID, input.Source.SHA256, input.PreparedSHA, coverage)
	if e != nil {
		return problem(409, "CANDIDATE_CONFLICT")
	}
	for _, f := range input.Public {
		names, _ := json.Marshal(f.Names)
		address, _ := json.Marshal(f.Address)
		_, e = tx.Exec(ctx, `INSERT INTO spatial.discovery_features(release_id,feature_id,osm_type,osm_id,name,category,names,address,poi,geometry_status,canonical) VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,CASE WHEN $11::text='null' THEN NULL ELSE public.ST_SetSRID(public.ST_GeomFromGeoJSON($11::text),4326) END)`, release, f.ID, f.Type, f.OSMID, f.Name, f.Category, string(names), string(address), f.POI, f.GeometryStatus, string(f.Geometry))
		if e != nil {
			return problem(422, "INVALID_FEATURE")
		}
	}
	if e = tx.Commit(ctx); e != nil {
		return problem(503, "SEARCH_UNAVAILABLE")
	}
	return nil
}
func (s *Store) read(parent context.Context, fn func(context.Context, pgx.Tx, Release) (any, error)) (any, error) {
	if s == nil {
		return nil, problem(503, "SEARCH_UNAVAILABLE")
	}
	ctx, cancel := context.WithTimeout(parent, 3*time.Second)
	defer cancel()
	tx, e := s.pool.BeginTx(ctx, pgx.TxOptions{IsoLevel: pgx.RepeatableRead, AccessMode: pgx.ReadOnly})
	if e != nil {
		return nil, problem(503, "SEARCH_UNAVAILABLE")
	}
	defer func() {
		c, cancel := context.WithTimeout(context.Background(), time.Second)
		defer cancel()
		_ = tx.Rollback(c)
	}()
	if _, e = tx.Exec(ctx, `SET LOCAL ROLE maps_spatial; SET LOCAL search_path=pg_catalog; SET LOCAL statement_timeout='2s'; SET LOCAL lock_timeout='500ms'`); e != nil {
		return nil, problem(503, "SEARCH_UNAVAILABLE")
	}
	var r Release
	e = tx.QueryRow(ctx, `SELECT id::text,index_release,source_id,source_sha256,prepared_sha256,coverage_release_id::text,source_effective_at,production_admitted FROM spatial.discovery_releases WHERE id=$1`, s.release).Scan(&r.ID, &r.Index, &r.SourceID, &r.SourceSHA, &r.PreparedSHA, &r.Coverage, &r.EffectiveAt, &r.ProductionAdmitted)
	if e != nil {
		return nil, problem(503, "SEARCH_UNAVAILABLE")
	}
	if r.Index != s.index {
		return nil, problem(409, "STALE_SEARCH_CONTEXT")
	}
	if s.pinned != nil {
		binding, err := bindingTx(ctx, tx, r)
		if err != nil {
			return nil, err
		}
		if binding.SHA256 != s.pinned.SHA256 || binding.Rows != s.pinned.Rows {
			return nil, problem(409, "STALE_SEARCH_CONTEXT")
		}
	}
	v, e := fn(ctx, tx, r)
	if e != nil {
		return nil, e
	}
	if e = tx.Commit(ctx); e != nil {
		return nil, problem(503, "SEARCH_UNAVAILABLE")
	}
	return v, nil
}

const projection = `f.feature_id,f.osm_type,f.osm_id,f.name,f.category,f.names,f.address,coalesce(public.ST_AsGeoJSON(f.canonical,17,0)::json,'null'::json),f.geometry_status,coalesce(public.ST_Covers(r.coverage,f.canonical),false)`

func scan(row pgx.Row, distance bool) (Feature, error) {
	var f Feature
	args := []any{&f.ID, &f.OSMType, &f.OSMID, &f.Name, &f.Category, &f.Names, &f.Address, &f.Geometry, &f.GeometryStatus, &f.Supported}
	if distance {
		args = append(args, &f.Distance)
	}
	e := row.Scan(args...)
	return f, e
}
func (s *Store) Detail(ctx context.Context, id string) (any, error) {
	if !featureID.MatchString(id) {
		return nil, problem(400, "INVALID_FEATURE_ID")
	}
	return s.read(ctx, func(ctx context.Context, tx pgx.Tx, r Release) (any, error) {
		f, e := scan(tx.QueryRow(ctx, `SELECT `+projection+` FROM spatial.discovery_features f JOIN spatial.discovery_releases r ON r.id=f.release_id WHERE f.release_id=$1 AND f.feature_id=$2`, r.ID, id), false)
		if errors.Is(e, pgx.ErrNoRows) {
			return nil, problem(404, "FEATURE_NOT_FOUND")
		}
		if e != nil {
			return nil, problem(503, "SEARCH_UNAVAILABLE")
		}
		if f.GeometryStatus == "available" && !f.Supported {
			return nil, problem(422, "OUT_OF_COVERAGE")
		}
		return Page{Release: r, Features: []Feature{f}}, nil
	})
}

type cursor struct {
	Query, Release, Index, After string
	Expires                      int64
}

func queryHash(q POIQuery) string { d := sha256.Sum256(q.identity()); return hex.EncodeToString(d[:]) }
func (s *Store) after(q POIQuery) (string, error) {
	if q.Cursor == "" {
		return "", nil
	}
	raw, e := base64.RawURLEncoding.DecodeString(q.Cursor)
	if e != nil || len(raw) < s.aead.NonceSize() {
		return "", problem(400, "INVALID_CURSOR")
	}
	p, e := s.aead.Open(nil, raw[:s.aead.NonceSize()], raw[s.aead.NonceSize():], []byte("public-discovery-v1"))
	if e != nil {
		return "", problem(400, "INVALID_CURSOR")
	}
	var c cursor
	if json.Unmarshal(p, &c) != nil || c.Query != queryHash(q) || c.Release != s.release || c.Index != s.index || c.Expires <= s.now().Unix() || !featureID.MatchString(c.After) {
		return "", problem(409, "STALE_SEARCH_CONTEXT")
	}
	return c.After, nil
}
func (s *Store) next(q POIQuery, after string) (*string, error) {
	b, _ := json.Marshal(cursor{Query: queryHash(q), Release: s.release, Index: s.index, After: after, Expires: s.now().Add(5 * time.Minute).Unix()})
	n := make([]byte, s.aead.NonceSize())
	if _, e := rand.Read(n); e != nil {
		return nil, problem(503, "SEARCH_UNAVAILABLE")
	}
	raw := s.aead.Seal(n, n, b, []byte("public-discovery-v1"))
	v := base64.RawURLEncoding.EncodeToString(raw)
	return &v, nil
}
func (s *Store) POIs(ctx context.Context, q POIQuery) (any, error) {
	if e := q.validate(); e != nil {
		return nil, e
	}
	if s == nil {
		return nil, problem(503, "SEARCH_UNAVAILABLE")
	}
	after, e := s.after(q)
	if e != nil {
		return nil, e
	}
	return s.read(ctx, func(ctx context.Context, tx pgx.Tx, r Release) (any, error) {
		args := []any{r.ID, q.Category, after, q.Limit + 1}
		var predicate, metric string
		if q.BBox != nil {
			b := q.BBox
			args = append(args, b[0], b[1], b[2], b[3])
			predicate = `f.canonical OPERATOR(public.&&) public.ST_MakeEnvelope($5,$6,$7,$8,4326) AND public.ST_Intersects(f.canonical,public.ST_MakeEnvelope($5,$6,$7,$8,4326))`
			metric = `NULL::float8`
			var area float64
			if e := tx.QueryRow(ctx, `SELECT public.ST_Area(public.ST_MakeEnvelope($1,$2,$3,$4,4326)::public.geography)`, b[0], b[1], b[2], b[3]).Scan(&area); e != nil {
				return nil, problem(503, "SEARCH_UNAVAILABLE")
			}
			if area > 2500e6 {
				return nil, problem(422, "TOO_COMPLEX")
			}
		} else {
			args = append(args, q.Center[0], q.Center[1], q.Radius)
			// One millimetre is the explicit inclusive-boundary numerical allowance;
			// the returned spheroidal distance remains the native, unaltered value.
			predicate = `public.ST_DWithin(f.canonical::public.geography,public.ST_SetSRID(public.ST_MakePoint($5,$6),4326)::public.geography,$7+0.001)`
			metric = `public.ST_Distance(f.canonical::public.geography,public.ST_SetSRID(public.ST_MakePoint($5,$6),4326)::public.geography)`
		}
		var covered bool
		if q.Center != nil {
			e = tx.QueryRow(ctx, `SELECT public.ST_Covers(coverage,public.ST_SetSRID(public.ST_MakePoint($2,$3),4326)) FROM spatial.discovery_releases WHERE id=$1`, r.ID, q.Center[0], q.Center[1]).Scan(&covered)
		} else {
			b := q.BBox
			e = tx.QueryRow(ctx, `SELECT public.ST_Intersects(coverage,public.ST_MakeEnvelope($2,$3,$4,$5,4326)) FROM spatial.discovery_releases WHERE id=$1`, r.ID, b[0], b[1], b[2], b[3]).Scan(&covered)
		}
		if e != nil {
			return nil, problem(503, "COVERAGE_UNAVAILABLE")
		}
		if !covered {
			return nil, problem(422, "OUT_OF_COVERAGE")
		}
		rows, e := tx.Query(ctx, `SELECT `+projection+`,`+metric+` FROM spatial.discovery_features f JOIN spatial.discovery_releases r ON r.id=f.release_id WHERE f.release_id=$1 AND f.poi AND f.category=$2 AND f.feature_id>$3 AND public.ST_Covers(r.coverage,f.canonical) AND `+predicate+` ORDER BY f.feature_id COLLATE "C" LIMIT $4`, args...)
		if e != nil {
			return nil, problem(503, "SEARCH_UNAVAILABLE")
		}
		defer rows.Close()
		p := Page{Release: r, Features: []Feature{}}
		for rows.Next() {
			f, e := scan(rows, true)
			if e != nil {
				return nil, problem(503, "SEARCH_UNAVAILABLE")
			}
			p.Features = append(p.Features, f)
		}
		if rows.Err() != nil {
			return nil, problem(503, "SEARCH_UNAVAILABLE")
		}
		if len(p.Features) > q.Limit {
			p.Features = p.Features[:q.Limit]
			p.Next, e = s.next(q, p.Features[len(p.Features)-1].ID)
			if e != nil {
				return nil, e
			}
		}
		b, _ := json.Marshal(p)
		if len(b) > ResponseBytes {
			return nil, problem(422, "TOO_COMPLEX")
		}
		return p, nil
	})
}
