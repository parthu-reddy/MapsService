// Package areapublication composes current area publication and separately
// published metadata. It neither issues identities nor grants permissions.
package areapublication

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"strconv"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/httpapi"
)

const ProjectionBytes = 2 << 20

var ErrProjection = errors.New("AREA_PUBLICATION_UNAVAILABLE")
var ErrProjectionSize = errors.New("AREA_PUBLICATION_TOO_LARGE")

type Projection struct {
	Area            areas.SavedView     `json:"area"`
	ContentRevision int64               `json:"content_revision"`
	Metadata        metadata.Enrichment `json:"metadata"`
}

type Service struct{ Areas areas.Repository }

// Public always uses anonymous authority, including when a caller happens to
// have an editor session. Parent/current-publication/child locks and projection
// share one connection. No private record is included merely because an owner
// asked for this explicitly public representation.
func (s Service) Public(parent context.Context, id, after string) (Projection, error) {
	if !resourceID.MatchString(id) || !metadata.ValidAfter(after) {
		return Projection{}, ErrProjection
	}
	ctx, cancel := context.WithTimeout(parent, 5*time.Second)
	defer cancel()
	at := time.Now().UTC()
	out := Projection{Metadata: metadata.NewEnrichment(at)}
	started := time.Now()
	err := s.Areas.Authority.PageWhereFor(ctx, nil, id, after, metadata.EnrichmentLimit+1, `r.kind='metadata' AND r.visibility='public' AND r.publication='published' AND EXISTS(SELECT FROM spatial.metadata_objects o JOIN spatial.metadata_record_revisions v ON (v.object_id,v.revision)=(o.id,o.current_revision) WHERE o.id=r.id AND o.object_kind='record' AND v.subject_id=$6::uuid AND v.subject_revision=(SELECT content_revision FROM spatial.area_publication_reviews WHERE area_id=$6 AND publication_revision=$7) AND v.lifecycle='published')`, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if r.Kind != "area" || r.Visibility != "public" || r.Publication != "published" {
			return access.ErrNotFound
		}
		x, err := areas.CanonicalSnapshotIn(ctx, tx, id, r.Revision)
		if err != nil {
			return err
		}
		if x.Lifecycle != "active" || x.Operation != "publish" {
			return access.ErrNotFound
		}
		var hash string
		if err = tx.QueryRow(ctx, `SELECT content_revision,document_sha256 FROM spatial.area_publication_reviews WHERE area_id=$1 AND publication_revision=$2`, id, r.Revision).Scan(&out.ContentRevision, &hash); err != nil {
			return access.ErrUnavailable
		}
		if hash != x.DocumentSHA256 {
			return ErrProjection
		}
		out.Area = x.SavedView("published")
		return nil
	}, func(ctx context.Context, tx pgx.Tx, rs []access.Resource) error {
		ids := []string{}
		for _, r := range rs {
			ids = append(ids, r.ID)
		}
		rows, err := tx.Query(ctx, `SELECT v.object_id::text,v.revision,v.canonical_document,t.canonical_document FROM spatial.metadata_objects o JOIN spatial.metadata_record_revisions v ON (v.object_id,v.revision)=(o.id,o.current_revision) LEFT JOIN spatial.metadata_template_revisions t ON (t.object_id,t.revision)=(v.template_id,v.template_revision) WHERE o.id=ANY($1::uuid[]) ORDER BY o.id`, ids)
		if err != nil {
			return access.ErrUnavailable
		}
		defer rows.Close()
		scanned := ""
		for rows.Next() {
			var id string
			var revision int64
			var raw, template []byte
			if err = rows.Scan(&id, &revision, &raw, &template); err != nil {
				return access.ErrUnavailable
			}
			document, err := metadata.DecodeRecord(bytes.NewReader(raw))
			if err != nil {
				return ErrProjection
			}
			if !document.Effective(at) {
				scanned = id
				continue
			}
			item := metadata.Projection{ID: id, Revision: revision, DocumentJSON: string(raw), TemplateJSON: string(template), Matches: []metadata.Match{{Kind: "custom_area", Scope: json.RawMessage(`{"revision":` + strconv.FormatInt(out.ContentRevision, 10) + `}`)}}}
			if !out.Metadata.Append(item) {
				out.Metadata.Truncated = true
				out.Metadata.NextAfter = scanned
				if scanned == "" {
					return ErrProjectionSize
				}
				break
			}
			scanned = id
		}
		if rows.Err() != nil {
			return access.ErrUnavailable
		}
		if len(rs) == metadata.EnrichmentLimit+1 && !out.Metadata.Truncated {
			out.Metadata.Truncated = true
			out.Metadata.NextAfter = scanned
		}
		return nil
	})
	if err != nil {
		if errors.Is(err, access.ErrUnavailable) || ctx.Err() != nil {
			httpapi.DependencyFailure(ctx, httpapi.AreaPublicationProjectionRead, started, err)
		}
		return Projection{}, err
	}
	raw, err := json.Marshal(out)
	if err != nil || len(raw) > ProjectionBytes {
		return Projection{}, ErrProjectionSize
	}
	return out, nil
}
