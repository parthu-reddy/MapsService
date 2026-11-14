package delivery

import (
	"encoding/json"
	"unicode/utf8"

	"mapsservice.local/maps/internal/access"
)

// SearchSummary exposes a display label and its authorized resource identity.
// Custom fields can be matched without returning their names or values.
func SearchSummary(resource access.Resource, label string) (json.RawMessage, error) {
	truncated := len(label) > 256
	if truncated {
		label = label[:256]
		for !utf8.ValidString(label) {
			label = label[:len(label)-1]
		}
	}
	return json.Marshal(struct {
		ID             string `json:"id"`
		Kind           string `json:"kind"`
		Revision       int64  `json:"revision"`
		Label          string `json:"label"`
		LabelTruncated bool   `json:"label_truncated,omitempty"`
	}{resource.ID, resource.Kind, resource.Revision, label, truncated})
}
