package roads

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

// SearchNoteSummary uses the same current section, road and catalogue checks
// as the road metadata editor. The caller holds the note and actor locks.
func (s Store) SearchNoteSummary(ctx context.Context, tx pgx.Tx, actor access.Identity, resource access.Resource, query string) (json.RawMessage, error) {
	if actor == nil || resource.Kind != "metadata" || resource.Visibility != "private" {
		return nil, nil
	}
	started := time.Now()
	var label, section string
	var sectionRevision int64
	err := tx.QueryRow(ctx, `
		SELECT v.section_id::text,v.section_revision,
		       COALESCE(CASE WHEN jsonb_typeof(note.attributes->'title')='string'
		                     THEN NULLIF(note.attributes->>'title','') END,v.record_id::text)
		FROM routing.metadata_records m
		JOIN routing.metadata_revisions v ON (v.record_id,v.revision)=(m.id,m.current_revision)
		CROSS JOIN LATERAL (SELECT convert_from(v.canonical_document,'UTF8')::jsonb->'attributes' AS attributes) note
		WHERE m.id=$1 AND v.revision=$2 AND v.lifecycle='draft'
		  AND (m.id::text=$3 OR strpos(lower(note.attributes::text), lower($3)) > 0)`,
		resource.ID, resource.Revision, query).Scan(&section, &sectionRevision, &label)
	if errors.Is(err, pgx.ErrNoRows) {
		return nil, nil
	}
	if err != nil {
		return nil, roadMetadataFailure(ctx, httpapi.RoadMetadataRead, started, err)
	}
	err = s.currentMetadataSection(ctx, tx, actor, section, sectionRevision, "read")
	if errors.Is(err, access.ErrNotFound) || errors.Is(err, access.ErrStale) || errors.Is(err, ErrReview) || errors.Is(err, ErrGraph) {
		return nil, nil
	}
	if err != nil {
		return nil, roadMetadataFailure(ctx, httpapi.RoadMetadataRead, started, err)
	}
	return delivery.SearchSummary(resource, label)
}
