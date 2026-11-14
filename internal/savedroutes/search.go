package savedroutes

import (
	"context"
	"encoding/json"
	"errors"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/delivery"
	"mapsservice.local/maps/internal/platform/httpapi"
)

// SearchSummary runs under the caller's current routing authority lock. Match
// only the active route and the latest active annotations on its current path.
func SearchSummary(ctx context.Context, tx pgx.Tx, resource access.Resource, query string) (json.RawMessage, error) {
	if resource.Kind != "saved_route" || resource.Visibility != "private" {
		return nil, nil
	}
	started := time.Now()
	var label string
	err := tx.QueryRow(ctx, `
		SELECT v.name
		FROM routing.saved_routes s
		JOIN routing.saved_route_revisions v ON (v.route_id,v.revision)=(s.id,s.current_revision)
		WHERE s.id=$1 AND v.revision=$2 AND v.state='active'
		  AND (s.id::text=$3 OR strpos(lower(v.name), lower($3)) > 0 OR EXISTS (
		    SELECT FROM (
		      SELECT DISTINCT ON (a.id) a.id,a.path_revision,convert_from(a.canonical_document,'UTF8')::jsonb AS doc
		      FROM routing.annotations a WHERE a.route_id=s.id AND a.route_revision<=v.revision
		      ORDER BY a.id,a.revision DESC
		    ) current_note
		    WHERE current_note.path_revision=v.path_revision AND doc->>'state'='active'
		      AND (current_note.id::text=$3 OR strpos(lower((doc->'record'->'attributes')::text), lower($3)) > 0)
		  ))`, resource.ID, resource.Revision, query).Scan(&label)
	if errors.Is(err, pgx.ErrNoRows) {
		return nil, nil
	}
	if err != nil {
		httpapi.DependencyFailure(ctx, httpapi.AuthorityPageProjection, started, err)
		return nil, access.ErrUnavailable
	}
	return delivery.SearchSummary(resource, label)
}
