package savedroutes

import (
	"bytes"
	"context"
	"encoding/json"
	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/metadata"
	"time"
)

// Enrich returns only notes on the explicit current path. Authority is checked
// afresh even when route geometry was computed/cached before grant revocation.
// Historical metadata never enriches a newly selected/recalculated route.
func (s Store) Enrich(ctx context.Context, p access.Identity, id string, pathRevision int64, at time.Time, after string) (metadata.Enrichment, error) {
	if at.IsZero() || !metadata.ValidAfter(after) {
		return metadata.Enrichment{}, ErrInput
	}
	return s.projectCurrent(ctx, p, id, pathRevision, func(ctx context.Context, snapshot Snapshot) (metadata.Enrichment, error) {
		out := metadata.NewEnrichment(at)
		scanned := after
		for _, a := range snapshot.Annotations {
			if a.ID <= after {
				continue
			}
			d, e := metadata.DecodeRecord(bytes.NewReader(a.Record))
			if e != nil {
				return metadata.Enrichment{}, access.ErrUnavailable
			}
			if !d.Effective(at) {
				scanned = a.ID
				continue
			}
			scope, _ := json.Marshal(a.Scope)
			v := metadata.Projection{ID: a.ID, Revision: a.Revision, DocumentJSON: string(a.Record), Matches: []metadata.Match{{Kind: "saved_path", Scope: scope}}}
			if !out.Append(v) {
				if scanned == "" {
					return metadata.Enrichment{}, metadata.ErrEnrichmentComplex
				}
				out.NextAfter = scanned
				out.Truncated = true
				break
			}
			scanned = a.ID
		}
		return out, nil
	})
}

// ProjectPath permits a trusted bounded, read-only post-calculation projection
// of an explicit current persisted path. The callback must buffer its result
// and must not mutate authority or send response bytes. Current route authority
// is held until the callback finishes; old geometry is not a read capability.
func (s Store) ProjectPath(ctx context.Context, p access.Identity, id string, pathRevision int64, project func(context.Context, Path) (metadata.Enrichment, error)) (metadata.Enrichment, error) {
	if project == nil {
		return metadata.Enrichment{}, ErrInput
	}
	return s.projectCurrent(ctx, p, id, pathRevision, func(ctx context.Context, snapshot Snapshot) (metadata.Enrichment, error) {
		return project(ctx, snapshot.Path)
	})
}

func (s Store) projectCurrent(ctx context.Context, p access.Identity, id string, pathRevision int64, project func(context.Context, Snapshot) (metadata.Enrichment, error)) (metadata.Enrichment, error) {
	snapshot, e := s.Read(ctx, p, id, 0)
	if e != nil {
		return metadata.Enrichment{}, e
	}
	if snapshot.State != "active" || snapshot.PathRevision != pathRevision {
		return metadata.Enrichment{}, ErrPath
	}
	var out metadata.Enrichment
	// Reauthorize after the separate geometry/snapshot read and hold current
	// authority through the bounded projection. A concurrent edit/revoke cannot
	// grandfather snapshot values into a newly projected response.
	e = s.authority.Apply(ctx, p, "history", id, 0, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if r.Kind != "saved_route" {
			return access.ErrNotFound
		}
		if r.Revision != snapshot.Revision {
			return access.ErrUnavailable
		}
		var err error
		out, err = project(ctx, snapshot)
		return err
	})
	if e != nil {
		return metadata.Enrichment{}, e
	}
	return out, nil
}
