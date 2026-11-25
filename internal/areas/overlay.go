package areas

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"strconv"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
)

const OverlayBytes = 512 << 10
const OverlayVertices = 5000

// Overlay returns a complete bounded display collection for one XYZ tile.
// It contains current validated private areas only; permissions, head locks and
// projection share the existing authority transaction. Geometry is for display,
// never a replacement for the precise canonical saved-document/export API.
func (s Repository) Overlay(parent context.Context, p access.Identity, z, x, y int) (json.RawMessage, error) {
	if z < 0 || z > 18 || x < 0 || y < 0 || x >= 1<<z || y >= 1<<z {
		return nil, issue(400, "MALFORMED_REQUEST")
	}
	if p == nil {
		return nil, access.ErrUnauthenticated
	}
	p, err := access.Current(parent, p)
	if err != nil {
		return nil, err
	}
	issuer, subject, _, _ := p.Authority()
	if issuer == "" || subject == "" {
		return nil, access.ErrUnauthenticated
	}
	ctx, cancel := context.WithTimeout(parent, 3*time.Second)
	defer cancel()
	started := time.Now()
	var out []byte
	predicate := `r.kind='area' AND r.visibility='private' AND EXISTS(SELECT FROM spatial.area_records a JOIN spatial.area_revisions v ON(v.area_id,v.revision)=(a.id,a.current_revision) WHERE a.id=r.id AND a.lifecycle='active' AND v.geometry_state='validated' AND public.ST_Intersects(v.canonical,public.ST_Transform(public.ST_TileEnvelope($6,$7,$8),4326)))`
	err = s.Authority.PageWhere(ctx, p, "", 50, predicate, []any{z, x, y}, func(ctx context.Context, tx pgx.Tx, resources []access.Resource) error {
		if len(resources) >= 50 {
			return issue(422, "OVERLAY_TOO_COMPLEX")
		}
		ids := []string{}
		revisions := []int64{}
		for _, r := range resources {
			ids = append(ids, r.ID)
			revisions = append(revisions, r.Revision)
		}
		var vertices, matched int
		err := tx.QueryRow(ctx, `SELECT count(*)::integer,coalesce(sum(public.ST_NPoints(v.canonical)),0)::integer FROM unnest($1::uuid[],$2::bigint[]) expected(id,revision) JOIN spatial.area_records a ON a.id=expected.id AND a.current_revision=expected.revision AND a.lifecycle='active' JOIN spatial.area_revisions v ON(v.area_id,v.revision)=(a.id,a.current_revision) WHERE v.geometry_state='validated' AND public.ST_Intersects(v.canonical,public.ST_Transform(public.ST_TileEnvelope($3,$4,$5),4326))`, ids, revisions, z, x, y).Scan(&matched, &vertices)
		if err != nil || matched != len(resources) {
			return access.ErrUnavailable
		}
		if vertices > OverlayVertices {
			return issue(422, "OVERLAY_TOO_COMPLEX")
		}
		err = tx.QueryRow(ctx, `SELECT jsonb_build_object('type','FeatureCollection','features',coalesce(jsonb_agg(jsonb_build_object('type','Feature','id',v.area_id::text,'geometry',public.ST_AsGeoJSON(v.canonical,9)::jsonb,'properties',jsonb_build_object('id',v.area_id::text,'revision',v.revision,'document_sha256',v.document_sha256,'name',v.document->>'name')) ORDER BY v.area_id),'[]'::jsonb))::text FROM unnest($1::uuid[],$2::bigint[]) expected(id,revision) JOIN spatial.area_revisions v ON(v.area_id,v.revision)=(expected.id,expected.revision)`, ids, revisions).Scan(&out)
		if err != nil {
			return access.ErrUnavailable
		}
		if len(out) > OverlayBytes {
			return issue(422, "OVERLAY_TOO_COMPLEX")
		}
		return nil
	})
	if err != nil {
		if errors.Is(err, access.ErrUnavailable) || ctx.Err() != nil {
			cause := err
			if ctx.Err() != nil {
				cause = ctx.Err()
			}
			httpapi.DependencyFailure(ctx, httpapi.AreaRevisionRead, started, cause)
		}
		return nil, err
	}
	return out, nil
}

// OverlayHandler is unmounted until a trusted product identity transport owns
// resolution. Query/header role claims never supply an identity or cache key.
func OverlayHandler(repo Repository, resolve func(*http.Request) access.Identity) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "private, no-store")
		w.Header().Add("Vary", "Cookie, Authorization")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		httpapi.Observe(r, httpapi.AreaRead)
		if !httpapi.Method(w, r, "GET") {
			return
		}
		if httpapi.RejectQuery(w, r) {
			return
		}
		parts := strings.Split(strings.TrimPrefix(r.URL.Path, "/api/v1/areas/overlay/"), "/")
		coordinates := [3]int{}
		valid := strings.HasPrefix(r.URL.Path, "/api/v1/areas/overlay/") && len(parts) == 3
		if valid {
			for i, value := range parts {
				n, e := strconv.Atoi(value)
				if e != nil || strconv.Itoa(n) != value {
					valid = false
					break
				}
				coordinates[i] = n
			}
		}
		if !valid {
			httpapi.Fail(w, r, 400, "MALFORMED_REQUEST", "The overlay request is invalid.")
			return
		}
		var principal access.Identity
		if resolve != nil {
			principal = resolve(r)
		}
		raw, err := repo.Overlay(r.Context(), principal, coordinates[0], coordinates[1], coordinates[2])
		if err != nil {
			status, code := 503, "AREA_UNAVAILABLE"
			var input *Issue
			if errors.As(err, &input) {
				status, code = input.Status, input.Code
			} else if errors.Is(err, access.ErrUnauthenticated) {
				status, code = 401, "AUTHENTICATION_REQUIRED"
			} else if errors.Is(err, context.DeadlineExceeded) {
				status, code = 504, "AREA_TIMEOUT"
			}
			httpapi.Fail(w, r, status, code, "The private overlay could not be checked.")
			return
		}
		w.Header().Set("Content-Type", "application/geo+json")
		w.WriteHeader(200)
		_, _ = w.Write(raw)
	})
}
