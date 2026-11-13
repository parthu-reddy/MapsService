package areas

import (
	"context"
	"encoding/json"
	"errors"
	"time"
	"unicode/utf8"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/delivery"
	"mapsservice.local/maps/internal/platform/httpapi"
)

// PrivateDelivery projects saved areas under the delivery handler's current
// resource lock. Published representations have a different field contract.
type PrivateDelivery struct{}

func (PrivateDelivery) Project(ctx context.Context, tx pgx.Tx, resource access.Resource, view delivery.View) (out delivery.Payload, err error) {
	started := time.Now()
	defer func() {
		if errors.Is(err, access.ErrUnavailable) {
			httpapi.DependencyFailure(ctx, httpapi.AreaRevisionRead, started, err)
		}
	}()
	if resource.Visibility != "private" || !coverageUUID.MatchString(resource.ID) || resource.Revision < 1 {
		return delivery.Payload{}, access.ErrNotFound
	}

	switch resource.Kind {
	case "area":
		switch view.Name {
		case "document", "export":
			snapshot, err := loadSnapshot(ctx, tx, resource.ID, resource.Revision)
			if err != nil {
				return delivery.Payload{}, err
			}
			if view.Name == "export" {
				return deliveryJSON(marshalExport(snapshot))
			}
			return deliveryJSON(json.Marshal(snapshot))
		case "history":
			history, err := loadHistory(ctx, tx, resource.ID, 0, 20)
			if err != nil {
				return delivery.Payload{}, err
			}
			return deliveryJSON(json.Marshal(history))
		case "tile":
			return privateAreaTile(ctx, tx, resource, view)
		default:
			return delivery.Payload{}, access.ErrNotFound
		}

	case "saved_route":
		if tx == nil {
			return delivery.Payload{}, access.ErrNotFound
		}
		switch view.Name {
		case "document", "export":
			var name, state string
			var pathRev int64
			var doc []byte
			if err := tx.QueryRow(ctx, `
				SELECT v.name, v.state, v.path_revision, p.canonical_document
				FROM routing.saved_routes s
				JOIN routing.saved_route_revisions v ON (v.route_id, v.revision) = (s.id, s.current_revision)
				JOIN routing.path_revisions p ON (p.route_id, p.revision) = (v.route_id, v.path_revision)
				WHERE s.id=$1 AND v.revision=$2`, resource.ID, resource.Revision).Scan(&name, &state, &pathRev, &doc); err != nil {
				if errors.Is(err, pgx.ErrNoRows) {
					return delivery.Payload{}, access.ErrNotFound
				}
				return delivery.Payload{}, access.ErrUnavailable
			}
			data, _ := json.Marshal(map[string]any{
				"id":            resource.ID,
				"kind":          "saved_route",
				"revision":      resource.Revision,
				"name":          name,
				"state":         state,
				"path_revision": pathRev,
				"direction":     json.RawMessage(doc),
			})
			return deliveryJSON(data, nil)
		default:
			return delivery.Payload{}, access.ErrNotFound
		}

	case "metadata":
		if tx == nil {
			return delivery.Payload{}, access.ErrNotFound
		}
		switch view.Name {
		case "document", "export":
			var sectionID, lifecycle string
			var sectionRev int64
			var doc []byte
			if err := tx.QueryRow(ctx, `
				SELECT v.section_id::text, v.section_revision, v.lifecycle, v.canonical_document
				FROM routing.metadata_records m
				JOIN routing.metadata_revisions v ON (v.record_id, v.revision) = (m.id, m.current_revision)
				WHERE m.id=$1 AND v.revision=$2`, resource.ID, resource.Revision).Scan(&sectionID, &sectionRev, &lifecycle, &doc); err != nil {
				if errors.Is(err, pgx.ErrNoRows) {
					return delivery.Payload{}, access.ErrNotFound
				}
				return delivery.Payload{}, access.ErrUnavailable
			}
			data, _ := json.Marshal(map[string]any{
				"id":               resource.ID,
				"kind":             "metadata",
				"revision":         resource.Revision,
				"section_id":       sectionID,
				"section_revision": sectionRev,
				"lifecycle":        lifecycle,
				"document":         json.RawMessage(doc),
			})
			return deliveryJSON(data, nil)
		default:
			return delivery.Payload{}, access.ErrNotFound
		}

	default:
		return delivery.Payload{}, access.ErrNotFound
	}
}

func deliveryJSON(raw []byte, err error) (delivery.Payload, error) {
	if err != nil {
		return delivery.Payload{}, access.ErrUnavailable
	}
	return delivery.Payload{Type: "application/json", Data: raw}, nil
}

func (PrivateDelivery) Summary(ctx context.Context, tx pgx.Tx, resource access.Resource, query string) (json.RawMessage, error) {
	if tx == nil || resource.Visibility != "private" {
		return nil, nil
	}
	started := time.Now()
	var label string
	var err error

	switch resource.Kind {
	case "area":
		var name string
		err = tx.QueryRow(ctx, `
			SELECT document->>'name'
			FROM spatial.area_revisions
			WHERE area_id=$1 AND revision=$2 AND lifecycle='active' AND geometry_state='validated'
			  AND (
			    area_id::text = $3
			    OR strpos(lower(document->>'name'), lower($3)) > 0
			    OR strpos(lower(document::text), lower($3)) > 0
			  )`,
			resource.ID, resource.Revision, query).Scan(&name)
		if errors.Is(err, pgx.ErrNoRows) {
			return nil, nil
		}
		if err != nil {
			httpapi.DependencyFailure(ctx, httpapi.AreaRevisionRead, started, err)
			return nil, access.ErrUnavailable
		}
		label = name

	case "saved_route":
		var name string
		err = tx.QueryRow(ctx, `
			SELECT v.name
			FROM routing.saved_routes s
			JOIN routing.saved_route_revisions v ON (v.route_id, v.revision) = (s.id, s.current_revision)
			WHERE s.id=$1 AND v.revision=$2 AND v.state='active'
			  AND (
			    s.id::text = $3
			    OR strpos(lower(v.name), lower($3)) > 0
			    OR EXISTS (
			      SELECT 1 FROM routing.annotations a
			      WHERE a.route_id = s.id AND (
			        a.id::text = $3
			        OR strpos(lower(convert_from(a.canonical_document, 'UTF8')), lower($3)) > 0
			      )
			    )
			  )`,
			resource.ID, resource.Revision, query).Scan(&name)
		if errors.Is(err, pgx.ErrNoRows) {
			return nil, nil
		}
		if err != nil {
			return nil, access.ErrUnavailable
		}
		label = name

	case "metadata":
		var note string
		err = tx.QueryRow(ctx, `
			SELECT COALESCE(
				convert_from(v.canonical_document, 'UTF8')::jsonb->'attributes'->>'note',
				convert_from(v.canonical_document, 'UTF8')::jsonb->'attributes'->>'title',
				v.record_id::text
			)
			FROM routing.metadata_records m
			JOIN routing.metadata_revisions v ON (v.record_id, v.revision) = (m.id, m.current_revision)
			WHERE m.id=$1 AND v.revision=$2 AND v.lifecycle IN ('draft', 'published')
			  AND (
			    m.id::text = $3
			    OR strpos(lower(convert_from(v.canonical_document, 'UTF8')), lower($3)) > 0
			  )`,
			resource.ID, resource.Revision, query).Scan(&note)
		if errors.Is(err, pgx.ErrNoRows) {
			return nil, nil
		}
		if err != nil {
			return nil, access.ErrUnavailable
		}
		label = note

	default:
		return nil, nil
	}

	display, truncated := displayLabel(label)
	return json.Marshal(struct {
		ID             string `json:"id"`
		Kind           string `json:"kind"`
		Revision       int64  `json:"revision"`
		Label          string `json:"label"`
		LabelTruncated bool   `json:"label_truncated,omitempty"`
	}{resource.ID, resource.Kind, resource.Revision, display, truncated})
}

func displayLabel(name string) (string, bool) {
	if len(name) <= 256 {
		return name, false
	}
	label := name[:256]
	for !utf8.ValidString(label) {
		label = label[:len(label)-1]
	}
	return label, true
}

func privateAreaTile(ctx context.Context, tx pgx.Tx, resource access.Resource, view delivery.View) (delivery.Payload, error) {
	var raw []byte
	// Only the current validated geometry, ID and revision enter the tile.
	// Document attributes and owner fields are not part of the SQL projection.
	err := tx.QueryRow(ctx, `
		WITH tile AS (SELECT public.ST_TileEnvelope($3,$4,$5) AS bounds),
		area AS (
			SELECT area_id::text AS id,revision,
			       public.ST_AsMVTGeom(public.ST_Transform(canonical,3857),tile.bounds,4096,64,true) AS geom
			FROM spatial.area_revisions CROSS JOIN tile
			WHERE area_id=$1 AND revision=$2 AND lifecycle='active' AND geometry_state='validated'
		)
		SELECT public.ST_AsMVT(area,'areas',4096,'geom') FROM area WHERE geom IS NOT NULL`,
		resource.ID, resource.Revision, view.Z, view.X, view.Y).Scan(&raw)
	if err != nil {
		return delivery.Payload{}, access.ErrUnavailable
	}
	return delivery.Payload{Type: "application/vnd.mapbox-vector-tile", Data: raw}, nil
}
