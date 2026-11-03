// Package postalgraph builds bounded, immutable postal snapshots.
// Source admission and active release publication are deliberately separate.
package postalgraph

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"regexp"
	"time"

	"github.com/jackc/pgx/v5"
)

const Algorithm = "postal-exact-wgs84-v1"
const CodeLimit = 128
const VertexLimit = 20000
const PairLimit = 2048

var releaseID = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)

func ValidRelease(id string) bool { return releaseID.MatchString(id) }

type Issue string

func (e Issue) Error() string { return string(e) }

type Pair struct {
	Low           string   `json:"code_low"`
	High          string   `json:"code_high"`
	Relation      string   `json:"relation"`
	SharedBorderM float64  `json:"shared_border_m"`
	DistanceM     *float64 `json:"distance_m"`
	DE9IM         string   `json:"de9im"`
}
type Report struct {
	Release                string `json:"release_id"`
	Boundary               string `json:"boundary_release_id"`
	Adjacency              string `json:"adjacency_release_id"`
	Algorithm              string `json:"algorithm_version"`
	Engine                 string `json:"engine_version"`
	CanonicalSHA256        string `json:"canonical_sha256"`
	ResultSHA256           string `json:"result_sha256"`
	Status                 string `json:"status"`
	Codes                  int    `json:"codes"`
	Vertices               int    `json:"vertices"`
	CandidatePairs         int    `json:"candidate_pairs"`
	Relationships          []Pair `json:"relationships"`
	Diagnostics            []Pair `json:"diagnostics"`
	SourceAcceptanceSHA256 string `json:"source_acceptance_sha256,omitempty"`
}

func digest(v []byte) string { h := sha256.Sum256(v); return hex.EncodeToString(h[:]) }
func budget(codes, vertices, pairs int) error {
	if codes > CodeLimit || vertices > VertexLimit || pairs > PairLimit {
		return Issue("TOO_COMPLEX")
	}
	return nil
}

// Build requires the operator's maps_migrator capability and an explicit
// synthetic snapshot. It never promotes candidates, repairs data or activates
// a release. A quality rejection is retained atomically without a public graph.
func Build(parent context.Context, conn *pgx.Conn, release string) (Report, error) {
	return build(parent, conn, release, nil)
}

// BuildAccepted uses an operator's explicit, release-bound source decision.
// It retains the same geometry, transaction, role and resource limits as Build.
// It does not publish a release or independently authenticate that decision.
func BuildAccepted(parent context.Context, conn *pgx.Conn, release string, acceptance SourceAcceptance) (Report, error) {
	if !acceptance.valid(release) {
		return Report{}, Issue("SOURCE_ACCEPTANCE_INVALID")
	}
	return build(parent, conn, release, &acceptance)
}

func build(parent context.Context, conn *pgx.Conn, release string, acceptance *SourceAcceptance) (Report, error) {
	r := Report{Release: release, Algorithm: Algorithm, Relationships: []Pair{}, Diagnostics: []Pair{}}
	if conn == nil || !releaseID.MatchString(release) {
		return r, Issue("INVALID_ARGUMENT")
	}
	if err := parent.Err(); err != nil {
		return r, err
	}
	ctx, cancel := context.WithTimeout(parent, 20*time.Second)
	defer cancel()
	tx, err := conn.Begin(ctx)
	if err != nil {
		return r, err
	}
	defer func() {
		c, stop := context.WithTimeout(context.Background(), time.Second)
		defer stop()
		_ = tx.Rollback(c)
	}()
	if _, err = tx.Exec(ctx, `SET LOCAL ROLE maps_migrator; SET LOCAL search_path=pg_catalog; SET LOCAL statement_timeout='15s'; SET LOCAL lock_timeout='3s'; SET LOCAL idle_in_transaction_session_timeout='25s'; SET LOCAL jit=off`); err != nil {
		return r, err
	}
	// Serialise same-release builders before freezing their canonical input.
	if _, err = tx.Exec(ctx, `SELECT pg_advisory_xact_lock(hashtextextended($1,70402))`, release); err != nil {
		return r, err
	}
	if _, err = tx.Exec(ctx, `LOCK TABLE spatial.postal_releases,spatial.postal_sources,spatial.postal_codes,spatial.postal_boundaries IN SHARE MODE; LOCK TABLE spatial.postal_graphs,spatial.postal_relationships,spatial.postal_graph_builds IN SHARE ROW EXCLUSIVE MODE`); err != nil {
		return r, err
	}
	var kind, metadata string
	err = tx.QueryRow(ctx, `SELECT source_kind,boundary_release_id::text,public.PostGIS_Full_Version() FROM spatial.postal_releases WHERE id=$1`, release).Scan(&kind, &r.Boundary, &r.Engine)
	if errors.Is(err, pgx.ErrNoRows) {
		return r, Issue("DATA_RELEASE_UNAVAILABLE")
	}
	if err != nil {
		return r, err
	}
	if acceptance == nil && kind != "synthetic" || acceptance != nil && kind != "admitted" {
		return r, Issue("SOURCE_ADMISSION_REQUIRED")
	}
	var sourceCount int
	if err = tx.QueryRow(ctx, `SELECT count(*) FROM spatial.postal_sources WHERE release_id=$1`, release).Scan(&sourceCount); err != nil {
		return r, err
	}
	if sourceCount != 3 {
		return r, Issue("SOURCE_METADATA_UNAVAILABLE")
	}
	if acceptance != nil {
		var matches bool
		if err = tx.QueryRow(ctx, `SELECT count(*)=3 AND bool_and(source_sha256=CASE role WHEN 'boundaries' THEN $2 WHEN 'directory' THEN $3 WHEN 'coverage' THEN $4 END) FROM spatial.postal_sources WHERE release_id=$1`, release, acceptance.BoundarySHA256, acceptance.DirectorySHA256, acceptance.CoverageSHA256).Scan(&matches); err != nil {
			return r, err
		}
		if !matches {
			return r, Issue("SOURCE_ACCEPTANCE_MISMATCH")
		}
		encoded, _ := json.Marshal(acceptance)
		r.SourceAcceptanceSHA256 = digest(encoded)
	}
	if err = tx.QueryRow(ctx, `SELECT count(*),coalesce(sum(public.ST_NPoints(canonical)),0) FROM spatial.postal_boundaries WHERE release_id=$1`, release).Scan(&r.Codes, &r.Vertices); err != nil {
		return r, err
	}
	if r.Codes == 0 {
		return r, Issue("GEOMETRY_UNAVAILABLE")
	}
	if err = budget(r.Codes, r.Vertices, 0); err != nil {
		return r, err
	}
	var codes int
	if err = tx.QueryRow(ctx, `SELECT count(*) FROM spatial.postal_codes WHERE release_id=$1`, release).Scan(&codes); err != nil {
		return r, err
	}
	if codes > CodeLimit {
		return r, Issue("TOO_COMPLEX")
	}
	if err = tx.QueryRow(ctx, `SELECT jsonb_build_array(to_jsonb(r),(SELECT jsonb_agg(s ORDER BY role) FROM spatial.postal_sources s WHERE s.release_id=r.id),(SELECT jsonb_agg(c ORDER BY postal_code) FROM spatial.postal_codes c WHERE c.release_id=r.id))::text FROM spatial.postal_releases r WHERE id=$1`, release).Scan(&metadata); err != nil {
		return r, err
	}
	h := sha256.New()
	_, _ = fmt.Fprintf(h, "%s\n%s\n%s\n", Algorithm, r.Engine, metadata)
	if acceptance != nil {
		_, _ = fmt.Fprintf(h, "accepted-source:%s\n", r.SourceAcceptanceSHA256)
	}
	rows, err := tx.Query(ctx, `SELECT postal_code,source_feature_ids,public.ST_AsEWKB(canonical) FROM spatial.postal_boundaries WHERE release_id=$1 ORDER BY postal_code`, release)
	if err != nil {
		return r, err
	}
	for rows.Next() {
		var code string
		var ids []string
		var raw []byte
		if err = rows.Scan(&code, &ids, &raw); err != nil {
			break
		}
		v, _ := json.Marshal([]any{code, ids, hex.EncodeToString(raw)})
		_, _ = h.Write(v)
		_, _ = h.Write([]byte("\n"))
	}
	rows.Close()
	if err != nil {
		return r, err
	}
	if rows.Err() != nil {
		return r, rows.Err()
	}
	r.CanonicalSHA256 = hex.EncodeToString(h.Sum(nil))
	// Separate indexed bbox contacts from metric near-pairs. The latter is a
	// conservative 3.001 m candidate search; final <=3.000 m uses the reported
	// spheroidal distance, keeping L/L+1 behaviour reproducible.
	// Keep the two GiST index paths separate. On tiny high-vertex fixtures a
	// sequential OR plan evaluated quadratic geodesic distances for far pairs.
	// Disable sequential scans only for candidate enumeration in this local tx.
	if _, err = tx.Exec(ctx, `SET LOCAL enable_seqscan=off`); err != nil {
		return r, err
	}
	rows, err = tx.Query(ctx, candidateSQL, release)
	if err != nil {
		return r, err
	}
	ids := [][2]string{}
	for rows.Next() {
		var p [2]string
		if err = rows.Scan(&p[0], &p[1]); err != nil {
			break
		}
		ids = append(ids, p)
	}
	rows.Close()
	if err != nil {
		return r, err
	}
	if rows.Err() != nil {
		return r, rows.Err()
	}
	if _, err = tx.Exec(ctx, `SET LOCAL enable_seqscan=on`); err != nil {
		return r, err
	}
	r.CandidatePairs = len(ids)
	if err = budget(r.Codes, r.Vertices, len(ids)); err != nil {
		return r, err
	}
	r.Status = "built"
	for _, ids := range ids {
		var raw []byte
		err = tx.QueryRow(ctx, `SELECT spatial.postal_relation_v1(a.canonical,b.canonical) FROM spatial.postal_boundaries a JOIN spatial.postal_boundaries b USING(release_id) WHERE a.release_id=$1 AND a.postal_code=$2 AND b.postal_code=$3`, release, ids[0], ids[1]).Scan(&raw)
		if err != nil {
			return r, err
		}
		var p Pair
		if err = json.Unmarshal(raw, &p); err != nil {
			return r, err
		}
		p.Low, p.High = ids[0], ids[1]
		switch p.Relation {
		case "EDGE_NEIGHBOUR", "POINT_CONTACT":
			r.Relationships = append(r.Relationships, p)
		case "PROXIMITY_DIAGNOSTIC":
			r.Diagnostics = append(r.Diagnostics, p)
		case "DISJOINT":
		default:
			r.Diagnostics = append(r.Diagnostics, p)
			r.Status = "quality_rejected"
		}
	}
	// Full precision, sorted stable values form the immutable result identity.
	identity, _ := json.Marshal(r)
	r.ResultSHA256 = digest(identity)
	r.Adjacency = fmt.Sprintf("%s-%s-8%s-%s-%s", r.ResultSHA256[:8], r.ResultSHA256[8:12], r.ResultSHA256[13:16], "8"+r.ResultSHA256[17:20], r.ResultSHA256[20:32])
	raw, _ := json.Marshal(r)
	var previous []byte
	err = tx.QueryRow(ctx, `SELECT report FROM spatial.postal_graph_builds WHERE release_id=$1`, release).Scan(&previous)
	if err == nil {
		var old Report
		if json.Unmarshal(previous, &old) != nil {
			return r, Issue("GRAPH_IMMUTABLE")
		}
		a, _ := json.Marshal(old)
		if string(a) != string(raw) {
			return r, Issue("GRAPH_IMMUTABLE")
		}
		var valid bool
		if err = tx.QueryRow(ctx, `SELECT CASE WHEN $5='built' THEN EXISTS(SELECT FROM spatial.postal_graphs WHERE release_id=$1 AND adjacency_release_id=$2 AND boundary_release_id=$3 AND algorithm_version=$4) AND (SELECT count(*) FROM spatial.postal_relationships WHERE release_id=$1)=$6 ELSE NOT EXISTS(SELECT FROM spatial.postal_graphs WHERE release_id=$1) END`, release, r.Adjacency, r.Boundary, Algorithm, r.Status, len(r.Relationships)).Scan(&valid); err != nil {
			return r, err
		}
		if !valid {
			return r, Issue("GRAPH_IMMUTABLE")
		}
		for _, p := range r.Relationships {
			if err = tx.QueryRow(ctx, `SELECT EXISTS(SELECT FROM spatial.postal_relationships WHERE release_id=$1 AND code_low=$2 AND code_high=$3 AND relation=$4 AND shared_border_m=$5)`, release, p.Low, p.High, p.Relation, p.SharedBorderM).Scan(&valid); err != nil {
				return r, err
			}
			if !valid {
				return r, Issue("GRAPH_IMMUTABLE")
			}
		}
		return old, tx.Commit(ctx)
	}
	if !errors.Is(err, pgx.ErrNoRows) {
		return r, err
	}
	var exists bool
	if err = tx.QueryRow(ctx, `SELECT EXISTS(SELECT FROM spatial.postal_graphs WHERE release_id=$1)`, release).Scan(&exists); err != nil {
		return r, err
	}
	if exists {
		return r, Issue("GRAPH_IMMUTABLE")
	}
	if _, err = tx.Exec(ctx, `INSERT INTO spatial.postal_graph_builds(release_id,boundary_release_id,algorithm_version,engine_version,canonical_sha256,result_sha256,status,report) VALUES($1,$2,$3,$4,$5,$6,$7,$8)`, release, r.Boundary, Algorithm, r.Engine, r.CanonicalSHA256, r.ResultSHA256, r.Status, raw); err != nil {
		return r, err
	}
	if r.Status == "built" {
		if _, err = tx.Exec(ctx, `INSERT INTO spatial.postal_graphs VALUES($1,$2,$3,$4)`, release, r.Adjacency, r.Boundary, Algorithm); err != nil {
			return r, err
		}
		for _, p := range r.Relationships {
			if _, err = tx.Exec(ctx, `INSERT INTO spatial.postal_relationships VALUES($1,$2,$3,$4,$5)`, release, p.Low, p.High, p.Relation, p.SharedBorderM); err != nil {
				return r, err
			}
		}
	}
	if err = tx.Commit(ctx); err != nil {
		return r, err
	}
	return r, nil
}

const candidateSQL = `WITH pairs AS (
 SELECT a.postal_code low,b.postal_code high FROM spatial.postal_boundaries a JOIN spatial.postal_boundaries b ON a.release_id=b.release_id AND a.postal_code<b.postal_code AND a.canonical OPERATOR(public.&&) b.canonical WHERE a.release_id=$1
 UNION
 SELECT a.postal_code,b.postal_code FROM spatial.postal_boundaries a JOIN spatial.postal_boundaries b ON a.release_id=b.release_id AND a.postal_code<b.postal_code AND public.ST_DWithin(a.canonical::public.geography,b.canonical::public.geography,3.001) WHERE a.release_id=$1
) SELECT low,high FROM pairs ORDER BY low,high LIMIT 2049`
