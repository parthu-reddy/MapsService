package discovery

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"

	"github.com/jackc/pgx/v5"
)

// Binding identifies the complete bounded public read model, including coverage
// geometry and every stored feature field. It is an operator binding payload,
// not source admission. Each call uses the existing release-pinned read-only
// transaction; it never follows an active pointer or reads private tables.
type Binding struct {
	Version int     `json:"version"`
	Release Release `json:"release"`
	Rows    int     `json:"rows"`
	SHA256  string  `json:"read_model_sha256"`
}

// Keep feature geometry binary-exact instead of relying on a geometry-to-JSON
// cast's coordinate precision. Other JSONB fields retain their native types.
const bindingRow = `(to_jsonb(f)-'canonical') || jsonb_build_object('canonical_ewkb',encode(public.ST_AsEWKB(f.canonical),'hex'))`

// Binding refuses larger datasets rather than treating an unbounded database
// scan as readiness. These engineering limits cover the existing tiny source
// projection. Production-size fingerprinting belongs to offline build/sealing.
func (s *Store) Binding(parent context.Context) (Binding, error) {
	v, err := s.read(parent, func(ctx context.Context, tx pgx.Tx, r Release) (any, error) {
		return bindingTx(ctx, tx, r)
	})
	if err != nil {
		return Binding{}, err
	}
	return v.(Binding), nil
}

// WithBinding pins a complete bounded model for explicitly configured serving.
// Every read checks it inside the same snapshot used by the projection.
func (s *Store) WithBinding(binding Binding) (*Store, error) {
	if s == nil || binding.Version != 1 || binding.Release.ID != s.release || binding.Release.Index != s.index || binding.Rows < 0 || binding.Rows > 1000 || !digestPattern.MatchString(binding.SHA256) {
		return nil, problem(503, "SEARCH_UNAVAILABLE")
	}
	copy := *s
	copy.pinned = &binding
	return &copy, nil
}

func bindingTx(ctx context.Context, tx pgx.Tx, r Release) (Binding, error) {
	var count, size int64
	if err := tx.QueryRow(ctx, `SELECT count(*),coalesce(sum(octet_length((`+bindingRow+`)::text)),0)
 FROM (SELECT * FROM spatial.discovery_features WHERE release_id=$1 ORDER BY feature_id LIMIT 1001) f`, r.ID).Scan(&count, &size); err != nil {
		return Binding{}, problem(503, "SEARCH_UNAVAILABLE")
	}
	if count > 1000 || size > ResponseBytes {
		return Binding{}, problem(422, "TOO_COMPLEX")
	}
	var coverage string
	if err := tx.QueryRow(ctx, `SELECT encode(public.ST_AsEWKB(coverage),'hex') FROM spatial.discovery_releases WHERE id=$1`, r.ID).Scan(&coverage); err != nil || len(coverage) > ResponseBytes {
		return Binding{}, problem(503, "SEARCH_UNAVAILABLE")
	}
	h := sha256.New()
	raw, _ := json.Marshal(r)
	// Length-prefix every part so adjacent values cannot be ambiguous.
	part := func(b []byte) { fmt.Fprintf(h, "%d:", len(b)); _, _ = h.Write(b) }
	part(raw)
	part([]byte(coverage))
	rows, err := tx.Query(ctx, `SELECT (`+bindingRow+`)::text FROM spatial.discovery_features f WHERE release_id=$1 ORDER BY feature_id LIMIT 1001`, r.ID)
	if err != nil {
		return Binding{}, problem(503, "SEARCH_UNAVAILABLE")
	}
	defer rows.Close()
	n := 0
	for rows.Next() {
		var row string
		if rows.Scan(&row) != nil {
			return Binding{}, problem(503, "SEARCH_UNAVAILABLE")
		}
		part([]byte(row))
		n++
	}
	if rows.Err() != nil || int64(n) != count {
		return Binding{}, problem(503, "SEARCH_UNAVAILABLE")
	}
	return Binding{Version: 1, Release: r, Rows: n, SHA256: hex.EncodeToString(h.Sum(nil))}, nil
}
