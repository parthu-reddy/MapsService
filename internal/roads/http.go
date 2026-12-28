package roads

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"time"

	"net/http"
	"strconv"
	"strings"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/httpapi"
)

type roadOption struct {
	ID    string `json:"id"`
	Label string `json:"label"`
}
type roadPage struct {
	Items []roadOption `json:"items"`
	Next  string       `json:"next_after,omitempty"`
}

func (s Store) pageRoads(ctx context.Context, p access.Identity, after string) (roadPage, error) {
	out := roadPage{Items: []roadOption{}}
	if after != "" && !uuid.MatchString(after) {
		return out, ErrInput
	}
	if s.catalog == nil {
		return out, ErrGraph
	}
	ids := []string{}
	seen := map[string]bool{}
	for _, e := range s.catalog.doc.Edges {
		if !seen[e.RoadID] {
			ids = append(ids, e.RoadID)
			seen[e.RoadID] = true
		}
	}
	err := s.authority.PageWhere(ctx, p, after, 21, "r.kind='road' AND r.id=ANY($6::uuid[])", []any{ids}, func(ctx context.Context, tx pgx.Tx, rs []access.Resource) error {
		if err := s.checkCatalog(ctx, tx); err != nil {
			return err
		}
		if len(rs) > 20 {
			out.Next = rs[19].ID
			rs = rs[:20]
		}
		for _, r := range rs {
			var label string
			if err := tx.QueryRow(ctx, `SELECT label FROM routing.road_assets WHERE id=$1`, r.ID).Scan(&label); err != nil {
				return access.ErrUnavailable
			}
			out.Items = append(out.Items, roadOption{r.ID, label})
		}
		return nil
	})
	return out, err
}
func (s Store) roadCatalog(ctx context.Context, p access.Identity, id string) (any, error) {
	if !uuid.MatchString(id) {
		return nil, ErrInput
	}
	if s.catalog == nil {
		return nil, ErrGraph
	}
	var out any
	err := s.authority.Apply(ctx, p, "read", id, 0, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if r.Kind != "road" {
			return access.ErrNotFound
		}
		if err := s.checkCatalog(ctx, tx); err != nil {
			return err
		}
		edges := []Edge{}
		for _, e := range s.catalog.doc.Edges {
			if e.RoadID == id {
				edges = append(edges, e)
			}
		}
		if len(edges) == 0 {
			return access.ErrNotFound
		}
		// A per-road projection retains the FULL catalogue pin. It is never accepted
		// as a new trusted catalogue or grouped using names/geometry.
		out = map[string]any{"graph_release": s.catalog.doc.Graph, "profile_release": s.catalog.doc.Profile, "catalog_sha256": s.catalog.hash, "road_id": id, "edges": edges}
		return nil
	})
	return out, err
}

type selectionInput struct {
	Graph     string  `json:"graph_release"`
	Profile   string  `json:"profile_release"`
	Catalog   string  `json:"catalog_sha256"`
	Selection Request `json:"selection"`
}

func (s Store) resolveInput(v selectionInput) (Selection, error) {
	if s.catalog == nil || v.Graph != s.catalog.doc.Graph || v.Profile != s.catalog.doc.Profile || v.Catalog != s.catalog.hash {
		return Selection{}, ErrGraph
	}
	return s.catalog.Resolve(v.Selection)
}
func selectionWire(sel Selection) map[string]any {
	return map[string]any{"document_json": string(sel.JSON()), "document_sha256": digest.Hex(sel.JSON())}
}
func snapshotWire(v Snapshot) map[string]any {
	out := selectionWire(v.Selection)
	out["id"] = v.ID
	out["revision"] = v.Revision
	out["etag"] = `"road:` + v.ID + `:` + strconv.FormatInt(v.Revision, 10) + `"`
	return out
}

// Handler uses a trusted in-process principal. It remains unmounted in product
// binaries until the deferred identity/private integration. No request supplies authority.
func Handler(s Store, resolve func(*http.Request) access.Identity) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		defer r.Body.Close()
		w.Header().Set("Content-Type", "application/json")
		w.Header().Set("Cache-Control", "private, no-store")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		started := time.Now()
		fail := func(status int, code string) {
			w.WriteHeader(status)
			_ = json.NewEncoder(w).Encode(map[string]string{"code": code})
		}
		failure := func(e error) {
			status, code := 503, "ROAD_SELECTION_UNAVAILABLE"
			switch {
			case errors.Is(e, ErrInput):
				status, code = 400, ErrInput.Error()
			case errors.Is(e, ErrComplex):
				status, code = 422, ErrComplex.Error()
			case errors.Is(e, ErrGraph):
				status, code = 409, ErrGraph.Error()
			case errors.Is(e, ErrReview):
				status, code = 409, ErrReview.Error()
			case errors.Is(e, access.ErrUnauthenticated):
				status, code = 401, "AUTHENTICATION_REQUIRED"
			case errors.Is(e, access.ErrNotFound), errors.Is(e, access.ErrDenied):
				status, code = 404, "NOT_FOUND"
			case errors.Is(e, access.ErrStale):
				status, code = 412, "STALE_REVISION"
			case errors.Is(e, access.ErrPreconditionRequired):
				status, code = 428, "PRECONDITION_REQUIRED"
			case errors.Is(e, access.ErrIdempotencyConflict):
				status, code = 409, "IDEMPOTENCY_CONFLICT"
			}
			httpapi.ServerFault(r.Context(), httpapi.RoadSelection, started, status, e)
			fail(status, code)
		}
		if !strings.HasPrefix(r.URL.Path, "/api/v1/roads/") {
			failure(access.ErrNotFound)
			return
		}
		p := resolve(r)
		active, e := s.authority.Active(r.Context(), p)
		if e != nil {
			failure(e)
			return
		}
		if !active {
			failure(access.ErrUnauthenticated)
			return
		}
		path := strings.TrimPrefix(r.URL.Path, "/api/v1/roads/")
		parts := strings.Split(path, "/")
		if r.Method == "GET" {
			if path == "catalog" {
				q, queryErr := httpapi.ParseQuery(r)
				if queryErr != nil {
					failure(ErrInput)
					return
				}
				if len(q) > 1 || len(q["after"]) > 1 || len(q) == 1 && q.Get("after") == "" {
					failure(ErrInput)
					return
				}
				for k := range q {
					if k != "after" {
						failure(ErrInput)
						return
					}
				}
				v, e := s.pageRoads(r.Context(), p, q.Get("after"))
				if e != nil {
					failure(e)
					return
				}
				_ = json.NewEncoder(w).Encode(v)
				return
			}
			if r.URL.RawQuery != "" {
				failure(ErrInput)
				return
			}
			if len(parts) == 2 && parts[0] == "catalog" {
				v, e := s.roadCatalog(r.Context(), p, parts[1])
				if e != nil {
					failure(e)
					return
				}
				_ = json.NewEncoder(w).Encode(v)
				return
			}
			if len(parts) == 2 && parts[0] == "sections" {
				v, e := s.ReadSection(r.Context(), p, parts[1], 0)
				if e != nil {
					failure(e)
					return
				}
				_ = json.NewEncoder(w).Encode(snapshotWire(v))
				return
			}
			failure(access.ErrNotFound)
			return
		}
		if r.Method != "POST" || r.URL.RawQuery != "" || (path != "preview" && path != "sections") {
			fail(405, "METHOD_NOT_ALLOWED")
			return
		}
		var raw json.RawMessage
		if !httpapi.DecodeRoadObject(w, r, &raw) {
			return
		}
		var v selectionInput
		decoder := json.NewDecoder(bytes.NewReader(raw))
		decoder.DisallowUnknownFields()
		var shape struct {
			Selection struct {
				Anchors [][]float64 `json:"anchors"`
			} `json:"selection"`
		}
		if decoder.Decode(&v) != nil || json.Unmarshal(raw, &shape) != nil || len(shape.Selection.Anchors) != 2 || len(shape.Selection.Anchors[0]) != 2 || len(shape.Selection.Anchors[1]) != 2 {
			failure(ErrInput)
			return
		}
		sel, e := s.resolveInput(v)
		if e != nil {
			failure(e)
			return
		}
		if path == "preview" {
			e = s.authority.Apply(r.Context(), p, "read", sel.RoadID(), 0, func(ctx context.Context, tx pgx.Tx, _ access.Resource) error { return s.checkCatalog(ctx, tx) })
			if e != nil {
				failure(e)
				return
			}
			_ = json.NewEncoder(w).Encode(selectionWire(sel))
			return
		}
		receipt, e := s.CreateSection(r.Context(), p, r.Header.Get("Idempotency-Key"), sel)
		if e != nil {
			failure(e)
			return
		}
		_ = json.NewEncoder(w).Encode(receipt)
	})
}
