package areas

import (
	"context"
	"encoding/json"
	"strings"
	"unicode/utf8"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/delivery"
)

// DeliveryDomain projects saved areas only after delivery.Handler has acquired
// current resource authority on tx. It owns no pool or identity resolver, so
// projections cannot acquire another connection or authorize themselves.
// Existing area history and overlay adapters retain their bounded contracts.
type DeliveryDomain struct{}

var _ delivery.Domain = DeliveryDomain{}

func (DeliveryDomain) Project(ctx context.Context, tx pgx.Tx, r access.Resource, view delivery.View) (delivery.Payload, error) {
	if r.Kind != "area" || !coverageUUID.MatchString(r.ID) || r.Revision < 1 || view.Name != "document" && view.Name != "export" {
		return delivery.Payload{}, access.ErrNotFound
	}
	x, err := CanonicalSnapshotIn(ctx, tx, r.ID, r.Revision)
	if err != nil {
		return delivery.Payload{}, err
	}
	if view.Name == "export" {
		return delivery.Payload{Type: "application/json", Data: savedExportDocument(x.Document)}, nil
	}
	raw, err := json.Marshal(x.SavedView(r.Publication))
	return delivery.Payload{Type: "application/json", Data: raw}, err
}

func (DeliveryDomain) Summary(ctx context.Context, tx pgx.Tx, r access.Resource, query string) (json.RawMessage, error) {
	if r.Kind != "area" {
		return nil, nil
	}
	x, err := CanonicalSnapshotIn(ctx, tx, r.ID, r.Revision)
	if err != nil {
		return nil, err
	}
	if x.Lifecycle != "active" {
		return nil, nil
	}
	var document struct {
		Name string `json:"name"`
	}
	if json.Unmarshal(x.Document, &document) != nil {
		return nil, access.ErrUnavailable
	}
	// Query is bounded by the delivery handler. Match only the declared label;
	// metadata and geometry are never searched, returned as snippets or echoed.
	if !strings.Contains(strings.ToLower(document.Name), strings.ToLower(query)) {
		return nil, nil
	}
	label, truncated := displayLabel(document.Name)
	return json.Marshal(struct {
		ID             string `json:"id"`
		Kind           string `json:"kind"`
		Revision       int64  `json:"revision"`
		Label          string `json:"label"`
		LabelTruncated bool   `json:"label_truncated,omitempty"`
	}{x.ID, "area", x.Revision, label, truncated})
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
