package postal

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"

	"github.com/jackc/pgx/v5"
)

// Binding seals the complete bounded read model, including binary-exact geometry.
// Large source releases need an offline seal; readiness must never scan a country.
type Binding struct {
	Version   int     `json:"version"`
	Release   Release `json:"release"`
	Adjacency string  `json:"adjacency_release_id"`
	Algorithm string  `json:"algorithm_version"`
	SHA256    string  `json:"read_model_sha256"`
}

func (s *Store) Binding(parent context.Context) (Binding, error) {
	v, err := s.read(parent, func(ctx context.Context, tx pgx.Tx, r Release) (any, error) {
		var adjacency, boundary, algorithm string
		if err := tx.QueryRow(ctx, `SELECT adjacency_release_id::text,boundary_release_id::text,algorithm_version FROM spatial.postal_graphs WHERE release_id=$1`, r.ID).Scan(&adjacency, &boundary, &algorithm); err != nil || boundary != r.Boundary || algorithm == "" {
			return nil, issue(503, "ADJACENCY_UNAVAILABLE")
		}
		h := sha256.New()
		part := func(b []byte) { fmt.Fprintf(h, "%d:", len(b)); _, _ = h.Write(b) }
		raw, _ := json.Marshal(r)
		part(raw)
		size := len(raw)
		// SQL identifiers are fixed in code. Every scan has an independent row
		// cap and byte accounting; no geometry JSON precision is discarded.
		for _, q := range []string{
			`SELECT to_jsonb(f)::text FROM spatial.postal_codes f WHERE release_id=$1 ORDER BY postal_code LIMIT 1001`,
			`SELECT to_jsonb(f)::text FROM spatial.postal_offices f WHERE release_id=$1 ORDER BY source_office_id LIMIT 1001`,
			`SELECT ((to_jsonb(f)-'canonical')||jsonb_build_object('ewkb',encode(public.ST_AsEWKB(canonical),'hex')))::text FROM spatial.postal_boundaries f WHERE release_id=$1 ORDER BY postal_code LIMIT 1001`,
			`SELECT ((to_jsonb(f)-'canonical')||jsonb_build_object('ewkb',encode(public.ST_AsEWKB(canonical),'hex')))::text FROM spatial.postal_coverage f WHERE release_id=$1 ORDER BY region_id LIMIT 1001`,
			`SELECT to_jsonb(f)::text FROM spatial.postal_graphs f WHERE release_id=$1 LIMIT 2`,
			`SELECT to_jsonb(f)::text FROM spatial.postal_relationships f WHERE release_id=$1 ORDER BY code_low,code_high LIMIT 1001`,
		} {
			part([]byte(q))
			rows, err := tx.Query(ctx, q, r.ID)
			if err != nil {
				return nil, issue(503, "POSTAL_UNAVAILABLE")
			}
			n := 0
			for rows.Next() {
				var row string
				if rows.Scan(&row) != nil {
					rows.Close()
					return nil, issue(503, "POSTAL_UNAVAILABLE")
				}
				n++
				size += len(row)
				if n > 1000 || size > OutputLimit {
					rows.Close()
					return nil, issue(422, "TOO_COMPLEX")
				}
				part([]byte(row))
			}
			err = rows.Err()
			rows.Close()
			if err != nil {
				return nil, issue(503, "POSTAL_UNAVAILABLE")
			}
		}
		return Binding{Version: 1, Release: r, Adjacency: adjacency, Algorithm: algorithm, SHA256: hex.EncodeToString(h.Sum(nil))}, nil
	})
	if err != nil {
		return Binding{}, err
	}
	return v.(Binding), nil
}
