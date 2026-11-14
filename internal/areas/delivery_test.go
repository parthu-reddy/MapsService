package areas

import (
	"context"
	"encoding/json"
	"errors"
	"strings"
	"testing"
	"unicode/utf8"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/delivery"
)

func TestDeliveryLabelAndUnsupportedProjectionBoundaries(t *testing.T) {
	for _, text := range []string{strings.Repeat("x", 255), strings.Repeat("x", 256), strings.Repeat("x", 257), strings.Repeat("ಕ", 86), strings.Repeat("x", 255) + "👋"} {
		raw, err := delivery.SearchSummary(access.Resource{}, text)
		var summary struct {
			Label     string
			Truncated bool `json:"label_truncated"`
		}
		if err != nil || json.Unmarshal(raw, &summary) != nil {
			t.Fatal("search summary")
		}
		label, cut := summary.Label, summary.Truncated
		if len(label) > 256 || !utf8.ValidString(label) || !strings.HasPrefix(text, label) || cut != (len(text) > 256) {
			t.Fatal("label byte/Unicode boundary")
		}
	}
	for _, resource := range []access.Resource{{Kind: "metadata"}, {Kind: "area", ID: "invalid", Revision: 1}} {
		if _, err := (PrivateDelivery{}).Project(context.Background(), nil, resource, delivery.View{Name: "document"}); !errors.Is(err, access.ErrNotFound) {
			t.Fatal("unsupported resource reached a transaction", err)
		}
	}
	resource := access.Resource{Kind: "area", Visibility: "private", ID: "00000000-0000-4000-8000-000000000701", Revision: 1}
	for _, view := range []string{"arbitrary"} {
		if _, err := (PrivateDelivery{}).Project(context.Background(), nil, resource, delivery.View{Name: view}); !errors.Is(err, access.ErrNotFound) {
			t.Fatal("unsupported view reached a transaction", err)
		}
	}
	if raw, err := (PrivateDelivery{}).Summary(context.Background(), nil, access.Resource{Kind: "metadata"}, "private"); err != nil || raw != nil {
		t.Fatal("unsupported discovery kind disclosed data", err)
	}
}
