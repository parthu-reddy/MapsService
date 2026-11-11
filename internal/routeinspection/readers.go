// Package routeinspection composes trusted native paths with current metadata
// readers. Product commands do not mount these opt-in adapters.
package routeinspection

import (
	"context"
	"errors"
	"strconv"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/inspection"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/roadnative"
	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/routinggraph"
	"mapsservice.local/maps/internal/savedroutes"
)

// Native reads only public published road metadata for one exact staged
// alternative. The configured bridge must cover the complete native path.
func Native(staged *savedroutes.Selections, pool *routinggraph.Pool, bridge *roadnative.Bridge, store roads.Store) inspection.Reader {
	return func(ctx context.Context, actor access.Identity, parts []string, at time.Time, after string) (metadata.Enrichment, error) {
		if len(parts) != 2 || len(parts[1]) != 1 || parts[1][0] < '0' || parts[1][0] > '2' {
			return metadata.Enrichment{}, metadata.ErrEnrichment
		}
		path, err := staged.InspectContext(ctx, parts[0], int(parts[1][0]-'0'))
		if errors.Is(err, savedroutes.ErrInput) {
			return metadata.Enrichment{}, metadata.ErrEnrichment
		}
		if err != nil {
			return metadata.Enrichment{}, access.ErrNotFound
		}
		if pool == nil || bridge == nil {
			return metadata.Enrichment{}, access.ErrUnavailable
		}
		direction, options := path.Native()
		lease, err := pool.Pin(direction.GraphRelease)
		if err != nil {
			return metadata.Enrichment{}, err
		}
		pinned, err := bridge.Direction(ctx, lease, direction, options)
		if errors.Is(err, roads.ErrComplex) {
			return metadata.Enrichment{}, metadata.ErrEnrichmentComplex
		}
		if err != nil {
			return metadata.Enrichment{}, err
		}
		// Descriptive records are projected only after native verification. They
		// never enter engine options, route calculation or ETA construction.
		return store.Enrich(ctx, actor, pinned, at, after)
	}
}

// Saved reads current path-specific private notes and rechecks current authority
// through projection, even when the caller loaded its geometry earlier.
func Saved(store savedroutes.Store) inspection.Reader {
	return func(ctx context.Context, actor access.Identity, parts []string, at time.Time, after string) (metadata.Enrichment, error) {
		if len(parts) != 2 {
			return metadata.Enrichment{}, metadata.ErrEnrichment
		}
		revision, err := strconv.ParseInt(parts[1], 10, 64)
		if err != nil || revision < 1 || strconv.FormatInt(revision, 10) != parts[1] {
			return metadata.Enrichment{}, metadata.ErrEnrichment
		}
		out, err := store.Enrich(ctx, actor, parts[0], revision, at, after)
		if errors.Is(err, savedroutes.ErrPath) {
			return metadata.Enrichment{}, access.ErrNotFound
		}
		if errors.Is(err, savedroutes.ErrInput) {
			return metadata.Enrichment{}, metadata.ErrEnrichment
		}
		return out, err
	}
}

// SavedRoads reads public road records along an exact current persisted path.
// Private route authority is independent of public metadata publication, and
// remains held through native verification and the complete bounded projection.
// No staging token, fresh route calculation or client-supplied walk is needed.
func SavedRoads(saved savedroutes.Store, pool *routinggraph.Pool, bridge *roadnative.Bridge, store roads.Store) inspection.Reader {
	return func(ctx context.Context, actor access.Identity, parts []string, at time.Time, after string) (metadata.Enrichment, error) {
		if len(parts) != 2 {
			return metadata.Enrichment{}, metadata.ErrEnrichment
		}
		revision, err := strconv.ParseInt(parts[1], 10, 64)
		if err != nil || revision < 1 || strconv.FormatInt(revision, 10) != parts[1] || at.IsZero() || !metadata.ValidAfter(after) {
			return metadata.Enrichment{}, metadata.ErrEnrichment
		}
		out, err := saved.ProjectPath(ctx, actor, parts[0], revision, func(ctx context.Context, path savedroutes.Path) (metadata.Enrichment, error) {
			if pool == nil || bridge == nil {
				return metadata.Enrichment{}, access.ErrUnavailable
			}
			direction, options := path.Native()
			lease, err := pool.Pin(direction.GraphRelease)
			if err != nil {
				return metadata.Enrichment{}, err
			}
			pinned, err := bridge.Direction(ctx, lease, direction, options)
			if errors.Is(err, roads.ErrComplex) {
				return metadata.Enrichment{}, metadata.ErrEnrichmentComplex
			}
			if err != nil {
				return metadata.Enrichment{}, err
			}
			return store.Enrich(ctx, actor, pinned, at, after)
		})
		if errors.Is(err, savedroutes.ErrPath) {
			return metadata.Enrichment{}, access.ErrNotFound
		}
		if errors.Is(err, savedroutes.ErrInput) {
			return metadata.Enrichment{}, metadata.ErrEnrichment
		}
		return out, err
	}
}
