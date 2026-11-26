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
	if resource.Kind != "area" || resource.Visibility != "private" || !coverageUUID.MatchString(resource.ID) || resource.Revision < 1 {
		return delivery.Payload{}, access.ErrNotFound
	}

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
}

func deliveryJSON(raw []byte, err error) (delivery.Payload, error) {
	if err != nil {
		return delivery.Payload{}, access.ErrUnavailable
	}
	return delivery.Payload{Type: "application/json", Data: raw}, nil
}

func (PrivateDelivery) Summary(ctx context.Context, tx pgx.Tx, resource access.Resource, query string) (json.RawMessage, error) {
	if resource.Kind != "area" || resource.Visibility != "private" {
		return nil, nil
	}
	var name string
	started := time.Now()
	err := tx.QueryRow(ctx, `
		SELECT document->>'name'
		FROM spatial.area_revisions
		WHERE area_id=$1 AND revision=$2 AND lifecycle='active' AND geometry_state='validated'
		  AND strpos(lower(document->>'name'),lower($3))>0`,
		resource.ID, resource.Revision, query).Scan(&name)
	if errors.Is(err, pgx.ErrNoRows) {
		return nil, nil
	}
	if err != nil {
		httpapi.DependencyFailure(ctx, httpapi.AreaRevisionRead, started, err)
		return nil, access.ErrUnavailable
	}
	label, truncated := displayLabel(name)
	return json.Marshal(struct {
		ID             string `json:"id"`
		Kind           string `json:"kind"`
		Revision       int64  `json:"revision"`
		Label          string `json:"label"`
		LabelTruncated bool   `json:"label_truncated,omitempty"`
	}{resource.ID, "area", resource.Revision, label, truncated})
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
