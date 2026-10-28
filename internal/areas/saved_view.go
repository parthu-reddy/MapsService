package areas

import (
	"context"
	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"time"
)

// SavedView preserves canonical document/metadata number tokens for the browser.
// An absent publication field denotes an older composition without that feature.
type SavedView struct {
	ID             string            `json:"id"`
	Revision       int64             `json:"revision"`
	Lifecycle      string            `json:"lifecycle"`
	ETag           string            `json:"etag"`
	DocumentJSON   string            `json:"document_json"`
	DocumentSHA256 string            `json:"document_sha256"`
	MetadataJSON   string            `json:"metadata_json"`
	Summary        *GeometrySummary  `json:"summary,omitempty"`
	Repair         *RepairProvenance `json:"repair,omitempty"`
	Publication    string            `json:"publication,omitempty"`
}

func (x Snapshot) SavedView(publication string) SavedView {
	return SavedView{ID: x.ID, Revision: x.Revision, Lifecycle: x.Lifecycle, ETag: x.ETag(), DocumentJSON: string(x.Document), DocumentSHA256: x.DocumentSHA256, MetadataJSON: metadataFields(x.Document), Summary: x.Summary, Repair: x.Repair, Publication: publication}
}
func (s Repository) GetSavedView(parent context.Context, p access.Identity, id string) (SavedView, error) {
	ctx, cancel := context.WithTimeout(parent, 5*time.Second)
	defer cancel()
	var out SavedView
	err := s.Authority.Apply(ctx, p, "read", id, 0, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if r.Kind != "area" {
			return access.ErrNotFound
		}
		x, err := loadSnapshot(ctx, tx, id, r.Revision)
		if err != nil {
			return err
		}
		out = x.SavedView(r.Publication)
		return nil
	})
	if err != nil {
		return SavedView{}, err
	}
	return out, nil
}
