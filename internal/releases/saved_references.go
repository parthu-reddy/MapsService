package releases

import (
	"context"
	"sort"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
)

// GraphReference contains aggregate immutable references, never private route,
// actor, metadata, geometry or document identifiers. All history is retained,
// including archived routes and review-required sections.
type GraphReference struct {
	GraphRelease     string `json:"graph_release"`
	ProfileRelease   string `json:"profile_release"`
	Catalogues       int64  `json:"catalogues"`
	PathRevisions    int64  `json:"path_revisions"`
	SectionRevisions int64  `json:"section_revisions"`
}
type SavedNativeReferences struct {
	Graphs             []GraphReference `json:"graphs"`
	CompleteFor        string           `json:"complete_for"`
	DeletionAuthorized bool             `json:"deletion_authorized"`
}

func savedNativeReferences(ctx context.Context, tx pgx.Tx) (SavedNativeReferences, error) {
	out := SavedNativeReferences{Graphs: []GraphReference{}, CompleteFor: "routing_catalogues_saved_path_and_road_section_history_only"}
	// A row snapshot alone does not fence concurrent inserts. SHARE is a bounded
	// operator-only fence through the inventory callback. Control revisions and
	// upgrade jobs reference these catalogues by FK, so every catalogue remains
	// protected even when no current section points at it.
	if _, err := tx.Exec(ctx, `LOCK TABLE routing.road_graph_catalogs,routing.path_revisions,routing.road_section_revisions IN SHARE MODE`); err != nil {
		return out, access.ErrUnavailable
	}
	rows, err := tx.Query(ctx, `
 SELECT graph_release,profile_release,
  sum(catalogues)::bigint,sum(paths)::bigint,sum(sections)::bigint
 FROM (
  SELECT graph_release,profile_release,1::bigint catalogues,0::bigint paths,0::bigint sections FROM routing.road_graph_catalogs
  UNION ALL
  SELECT graph_release,profile_release,0::bigint,1::bigint,0::bigint FROM routing.path_revisions
  UNION ALL
  SELECT graph_release,profile_release,0::bigint,0::bigint,1::bigint FROM routing.road_section_revisions
 ) refs GROUP BY graph_release,profile_release ORDER BY graph_release,profile_release LIMIT 4097`)
	if err != nil {
		return out, access.ErrUnavailable
	}
	defer rows.Close()
	for rows.Next() {
		var ref GraphReference
		if rows.Scan(&ref.GraphRelease, &ref.ProfileRelease, &ref.Catalogues, &ref.PathRevisions, &ref.SectionRevisions) != nil {
			return out, access.ErrUnavailable
		}
		if len(out.Graphs) >= MaxGCReferences {
			return out, ErrQuota
		}
		if len(ref.GraphRelease) < 1 || len(ref.GraphRelease) > 128 || len(ref.ProfileRelease) < 1 || len(ref.ProfileRelease) > 128 || ref.Catalogues < 0 || ref.PathRevisions < 0 || ref.SectionRevisions < 0 {
			return out, ErrCompatibility
		}
		out.Graphs = append(out.Graphs, ref)
	}
	if rows.Err() != nil || ctx.Err() != nil {
		return out, access.ErrUnavailable
	}
	// The stable ordering also holds if a driver changes row iteration behavior.
	sort.Slice(out.Graphs, func(i, j int) bool {
		if out.Graphs[i].GraphRelease != out.Graphs[j].GraphRelease {
			return out.Graphs[i].GraphRelease < out.Graphs[j].GraphRelease
		}
		return out.Graphs[i].ProfileRelease < out.Graphs[j].ProfileRelease
	})
	return out, nil
}
