package relations

import (
	"context"
	"encoding/json"
	"errors"
	"sort"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/postalgraph"
)

func (a *Analyzer) analyzePrivate(parent context.Context, p access.Identity, scope string, q Request) (Page, error) {
	if err := q.validate(); err != nil {
		return Page{}, err
	}
	if a == nil || a.pool == nil {
		return Page{}, problem(503, "SPATIAL_UNAVAILABLE")
	}
	ctx, cancel := context.WithTimeout(parent, 3*time.Second)
	defer cancel()
	selection := *q.Private
	selection.Candidates = append([]AreaReference(nil), selection.Candidates...)
	sort.Slice(selection.Candidates, func(i, j int) bool { return selection.Candidates[i].ID < selection.Candidates[j].ID })
	q.Private = &selection
	token := q.Cursor
	q.Cursor = ""
	raw, _ := json.Marshal(q)
	page := Page{CRS: "EPSG:4326", Algorithm: postalgraph.Algorithm, Context: digest.Hex(append(append([]byte(scope), 0), raw...)), Results: []Result{}}
	refs := append([]AreaReference{selection.Target}, selection.Candidates...)
	ids := make([]string, 0, len(refs))
	for _, ref := range refs {
		ids = append(ids, ref.ID)
	}
	err := (access.Store{DB: a.pool}).PageWhere(ctx, p, "", len(ids), `r.id=ANY($6::uuid[])`, []any{ids}, func(ctx context.Context, tx pgx.Tx, resources []access.Resource) error {
		// PageWhere already holds the actor row; explicitly require Maps approval
		// in that same transaction, independently of read permission or FD roles.
		issuer, subject, _, _ := p.Authority()
		var active, approved bool
		if err := tx.QueryRow(ctx, `SELECT active,approved FROM spatial.actor_authorities WHERE issuer=$1 AND subject=$2`, issuer, subject).Scan(&active, &approved); err != nil {
			if errors.Is(err, pgx.ErrNoRows) {
				return problem(403, "FORBIDDEN")
			}
			return dbError(ctx, err)
		}
		if !active || !approved {
			return problem(403, "FORBIDDEN")
		}
		if len(resources) != len(refs) {
			return problem(404, "SOURCE_UNAVAILABLE")
		}
		visible := map[string]access.Resource{}
		for _, resource := range resources {
			visible[resource.ID] = resource
		}
		budget := complexity{}
		memoryBytes := 0
		shapes := make([]Shape, 0, len(refs))
		for _, ref := range refs {
			resource, ok := visible[ref.ID]
			if !ok || resource.Kind != "area" || resource.Visibility != "private" || resource.Revision != ref.Revision {
				return problem(404, "SOURCE_UNAVAILABLE")
			}
			var vertices, size int
			err := tx.QueryRow(ctx, `SELECT public.ST_NPoints(v.canonical),public.ST_MemSize(v.canonical) FROM spatial.area_records a JOIN spatial.area_revisions v ON (v.area_id,v.revision)=(a.id,a.current_revision) WHERE a.id=$1 AND a.current_revision=$2 AND a.lifecycle='active' AND v.lifecycle='active' AND v.geometry_state='validated' AND v.canonical IS NOT NULL`, ref.ID, ref.Revision).Scan(&vertices, &size)
			if errors.Is(err, pgx.ErrNoRows) {
				return problem(404, "SOURCE_UNAVAILABLE")
			}
			if err != nil {
				return dbError(ctx, err)
			}
			memoryBytes += size
			if budget.vertices+vertices > VertexLimit || memoryBytes > ByteLimit {
				return problem(422, "TOO_COMPLEX")
			}
			var geometryJSON json.RawMessage
			err = tx.QueryRow(ctx, `SELECT public.ST_AsGeoJSON(v.canonical,17,0) FROM spatial.area_records a JOIN spatial.area_revisions v ON (v.area_id,v.revision)=(a.id,a.current_revision) WHERE a.id=$1 AND a.current_revision=$2 AND a.lifecycle='active' AND v.lifecycle='active' AND v.geometry_state='validated'`, ref.ID, ref.Revision).Scan(&geometryJSON)
			if errors.Is(err, pgx.ErrNoRows) {
				return problem(404, "SOURCE_UNAVAILABLE")
			}
			if err != nil {
				return dbError(ctx, err)
			}
			if err = geometry(geometryJSON, &budget); err != nil {
				return err
			}
			shapes = append(shapes, Shape{ref.ID, geometryJSON})
		}
		q.Target = shapes[0]
		q.Candidates = shapes[1:]
		if _, err := tx.Exec(ctx, `SET LOCAL statement_timeout='2s'; SET LOCAL lock_timeout='500ms'; SET LOCAL jit=off`); err != nil {
			return dbError(ctx, err)
		}
		var err error
		page, err = a.compute(ctx, tx, q, page, token)
		return err
	})
	if err != nil {
		switch {
		case errors.Is(err, access.ErrUnauthenticated):
			return Page{}, problem(401, "AUTHENTICATION_REQUIRED")
		case errors.Is(err, access.ErrDenied), errors.Is(err, access.ErrNotFound):
			return Page{}, problem(404, "SOURCE_UNAVAILABLE")
		case errors.Is(err, access.ErrUnavailable):
			return Page{}, dbError(ctx, err)
		}
		return Page{}, err
	}
	return page, nil
}
