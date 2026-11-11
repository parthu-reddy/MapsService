package metadata

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"strconv"
	"time"
)

const EnrichmentLimit = 20
const EnrichmentBytes = 262144
const MatchLimit = 256

var ErrEnrichment = errors.New("METADATA_ENRICHMENT_INVALID")
var ErrEnrichmentComplex = errors.New("METADATA_ENRICHMENT_TOO_COMPLEX")

// Match positions are identity-scoped, never proximity guesses. Native edge
// millionths and saved-polyline positions use different kinds and never alias.
type Match struct {
	Kind     string          `json:"kind"`
	Sequence int             `json:"sequence"`
	EdgeID   string          `json:"edge_id,omitempty"`
	From     int             `json:"from_ppm"`
	To       int             `json:"to_ppm"`
	Scope    json.RawMessage `json:"scope,omitempty"`
}
type Projection struct {
	ID           string  `json:"id"`
	Revision     int64   `json:"revision"`
	DocumentJSON string  `json:"document_json"`
	TemplateJSON string  `json:"template_json,omitempty"`
	Matches      []Match `json:"matches"`
}
type Enrichment struct {
	Items     []Projection `json:"items"`
	NextAfter string       `json:"next_after,omitempty"`
	Truncated bool         `json:"truncated"`
	At        string       `json:"effective_at"`
}

func NewEnrichment(at time.Time) Enrichment {
	return Enrichment{Items: []Projection{}, At: at.UTC().Format(time.RFC3339Nano)}
}

// Append is atomic; a record with many matches is never silently half-returned.
func (e *Enrichment) Append(p Projection) bool {
	if len(e.Items) >= EnrichmentLimit || len(p.Matches) > MatchLimit {
		return false
	}
	next := *e
	next.Items = append(append([]Projection{}, e.Items...), p)
	raw, err := json.Marshal(next)
	if err != nil || len(raw) > EnrichmentBytes-512 {
		return false
	}
	e.Items = next.Items
	return true
}
func ValidAfter(after string) bool { return after == "" || uuidPattern.MatchString(after) }
func (s SpatialStore) EnrichArea(ctx context.Context, p access.Identity, area string, revision int64, at time.Time, after string) (Enrichment, error) {
	if !uuidPattern.MatchString(area) || revision < 1 || at.IsZero() || !ValidAfter(after) {
		return Enrichment{}, ErrEnrichment
	}
	out := NewEnrichment(at)
	// Publication explicitly exposes only the record's complete approved document
	// and pinned template. Subject geometry, labels and history remain private.
	e := s.Authority.PageWhere(ctx, p, after, EnrichmentLimit+1, `r.kind='metadata' AND r.visibility='public' AND r.publication='published' AND EXISTS(SELECT FROM spatial.metadata_objects o JOIN spatial.metadata_record_revisions v ON (v.object_id,v.revision)=(o.id,o.current_revision) WHERE o.id=r.id AND o.object_kind='record' AND v.subject_id=$6::uuid AND v.subject_revision=$7 AND v.lifecycle='published')`, []any{area, revision}, func(ctx context.Context, tx pgx.Tx, rs []access.Resource) error {
		return projectAreaEnrichment(ctx, tx, rs, revision, at, &out)
	})
	if e != nil {
		return Enrichment{}, e
	}
	return out, nil
}

// EnrichPrivateArea inspects private notes on the current authorised area
// revision. The same transaction holds the parent and visible record locks.
func (s SpatialStore) EnrichPrivateArea(ctx context.Context, p access.Identity, area string, revision int64, at time.Time, after string) (Enrichment, error) {
	if !uuidPattern.MatchString(area) || revision < 1 || at.IsZero() || !ValidAfter(after) {
		return Enrichment{}, ErrEnrichment
	}
	if p == nil {
		return Enrichment{}, access.ErrUnauthenticated
	}
	out := NewEnrichment(at)
	err := s.Authority.PageWhereFor(ctx, p, area, after, EnrichmentLimit+1,
		`r.kind='metadata' AND r.visibility='private' AND EXISTS(SELECT FROM spatial.metadata_objects o
		JOIN spatial.metadata_record_revisions v ON (v.object_id,v.revision)=(o.id,o.current_revision)
		WHERE o.id=r.id AND o.object_kind='record' AND v.subject_id=$6::uuid AND v.subject_revision=$7)`,
		func(_ context.Context, _ pgx.Tx, parent access.Resource) error {
			if parent.Kind != "area" || parent.Revision != revision {
				return access.ErrNotFound
			}
			return nil
		},
		func(ctx context.Context, tx pgx.Tx, visible []access.Resource) error {
			return projectAreaEnrichment(ctx, tx, visible, revision, at, &out)
		})
	if err != nil {
		return Enrichment{}, err
	}
	return out, nil
}

func projectAreaEnrichment(ctx context.Context, tx pgx.Tx, rs []access.Resource, revision int64, at time.Time, out *Enrichment) error {
	ids := []string{}
	for _, r := range rs {
		ids = append(ids, r.ID)
	}
	rows, e := tx.Query(ctx, `SELECT v.object_id::text,v.revision,v.canonical_document,t.canonical_document FROM spatial.metadata_objects o JOIN spatial.metadata_record_revisions v ON (v.object_id,v.revision)=(o.id,o.current_revision) LEFT JOIN spatial.metadata_template_revisions t ON (t.object_id,t.revision)=(v.template_id,v.template_revision) WHERE o.id=ANY($1::uuid[]) ORDER BY o.id`, ids)
	if e != nil {
		return access.ErrUnavailable
	}
	defer rows.Close()
	scanned := ""
	for rows.Next() {
		var id string
		var rev int64
		var raw, tmpl []byte
		if rows.Scan(&id, &rev, &raw, &tmpl) != nil {
			return access.ErrUnavailable
		}
		d, e := DecodeRecord(bytes.NewReader(raw))
		if e != nil {
			return access.ErrUnavailable
		}
		if !d.Effective(at) {
			scanned = id
			continue
		}
		v := Projection{ID: id, Revision: rev, DocumentJSON: string(raw), TemplateJSON: string(tmpl), Matches: []Match{{Kind: "custom_area", Scope: json.RawMessage(`{"revision":` + strconv.FormatInt(revision, 10) + `}`)}}}
		if !out.Append(v) {
			out.Truncated = true
			out.NextAfter = scanned
			if scanned == "" {
				return ErrEnrichmentComplex
			}
			return nil
		}
		scanned = id
	}
	if rows.Err() != nil {
		return access.ErrUnavailable
	}
	if len(rs) == EnrichmentLimit+1 {
		out.Truncated = true
		out.NextAfter = scanned
	}
	return nil
}
