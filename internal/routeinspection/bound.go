package routeinspection

import (
	"context"
	"errors"
	"strconv"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/inspection"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/savedroutes"
)

// BoundNative resolves an exact worker-staged alternative and projects its
// current published road records using the pinned catalog.
func BoundNative(staged *savedroutes.Selections, roadsStore roads.Store) inspection.Reader {
	return func(ctx context.Context, actor access.Identity, parts []string, at time.Time, after string) (metadata.Enrichment, error) {
		if len(parts) != 2 || len(parts[1]) != 1 || parts[1][0] < '0' || parts[1][0] > '2' {
			return metadata.Enrichment{}, metadata.ErrEnrichment
		}
		path, err := staged.InspectContext(ctx, parts[0], int(parts[1][0]-'0'))
		switch {
		case errors.Is(err, savedroutes.ErrInput):
			return metadata.Enrichment{}, metadata.ErrEnrichment
		case errors.Is(err, savedroutes.ErrSelection):
			return metadata.Enrichment{}, access.ErrNotFound
		case err != nil:
			return metadata.Enrichment{}, err
		}
		return projectBinding(ctx, actor, roadsStore, path, at, after)
	}
}

// BoundSaved holds the current saved route's authority lock until projection
// finishes. The road store must use its own bounded pool so concurrent saved
// route projections cannot occupy the connection needed for metadata.
func BoundSaved(saved savedroutes.Store, roadsStore roads.Store) inspection.Reader {
	return func(ctx context.Context, actor access.Identity, parts []string, at time.Time, after string) (metadata.Enrichment, error) {
		if len(parts) != 2 {
			return metadata.Enrichment{}, metadata.ErrEnrichment
		}
		revision, err := strconv.ParseInt(parts[1], 10, 64)
		if err != nil || revision < 1 || strconv.FormatInt(revision, 10) != parts[1] || at.IsZero() || !metadata.ValidAfter(after) {
			return metadata.Enrichment{}, metadata.ErrEnrichment
		}
		out, err := saved.ProjectPath(ctx, actor, parts[0], revision, func(ctx context.Context, path savedroutes.Path) (metadata.Enrichment, error) {
			return projectBinding(ctx, actor, roadsStore, path, at, after)
		})
		switch {
		case errors.Is(err, savedroutes.ErrPath):
			return metadata.Enrichment{}, access.ErrNotFound
		case errors.Is(err, savedroutes.ErrInput):
			return metadata.Enrichment{}, metadata.ErrEnrichment
		default:
			return out, err
		}
	}
}

func projectBinding(ctx context.Context, actor access.Identity, store roads.Store, path savedroutes.Path, at time.Time, after string) (metadata.Enrichment, error) {
	binding, ok := path.RoadBinding()
	if !ok {
		return metadata.Enrichment{}, access.ErrNotFound
	}
	out, err := store.Enrich(ctx, actor, binding, at, after)
	if errors.Is(err, roads.ErrGraph) {
		return metadata.Enrichment{}, access.ErrNotFound
	}
	if errors.Is(err, roads.ErrComplex) {
		return metadata.Enrichment{}, metadata.ErrEnrichmentComplex
	}
	return out, err
}
