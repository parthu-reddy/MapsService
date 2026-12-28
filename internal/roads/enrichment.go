package roads

import (
	"bytes"
	"context"
	"encoding/json"
	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/inspection"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/httpapi"
	"strconv"
	"time"
)

func (c *Catalog) ValidatePath(p Path) error {
	if c == nil || !id.MatchString(p.ID) || !id.MatchString(p.Revision) || p.Graph != c.doc.Graph || p.Profile != c.doc.Profile || p.CatalogSHA256 != c.hash {
		return ErrGraph
	}
	if len(p.Spans) == 0 {
		return ErrInput
	}
	if len(p.Spans) > MaxSpans {
		return ErrComplex
	}
	for i, s := range p.Spans {
		e, ok := c.edges[s.EdgeID]
		if !ok || !spanValid(s, e, false) {
			return ErrInput
		}
		if i > 0 {
			prev := p.Spans[i-1]
			if !continuous(c.edges[prev.EdgeID], prev.To, e, s.From) {
				return ErrInput
			}
		}
	}
	return nil
}

// Enrich matches an accepted, exact catalog path after calculation. It cannot
// alter the input path or call the engine. One bounded candidate page plus one
// batch document query is independent of path edge count. No shared cache.
func (s Store) Enrich(ctx context.Context, p access.Identity, path Path, at time.Time, after string) (metadata.Enrichment, error) {
	if e := s.catalog.ValidatePath(path); e != nil {
		return metadata.Enrichment{}, e
	}
	return s.enrich(ctx, p, path.Spans, at, after, "road_interval", func(record Selection) ([]Occurrence, error) { return s.catalog.Match(record, path) })
}

// SectionReader resolves only persisted current selections. Neither a browser
// walk nor an earlier geometry read is an authority capability.
func (s Store) SectionReader() inspection.Reader {
	return func(ctx context.Context, p access.Identity, parts []string, at time.Time, after string) (metadata.Enrichment, error) {
		if len(parts) != 2 {
			return metadata.Enrichment{}, metadata.ErrEnrichment
		}
		revision, e := strconv.ParseInt(parts[1], 10, 64)
		if e != nil || revision < 1 || strconv.FormatInt(revision, 10) != parts[1] {
			return metadata.Enrichment{}, metadata.ErrEnrichment
		}
		return s.EnrichSection(ctx, p, parts[0], revision, at, after)
	}
}

// PrivateSectionReader inspects current private notes under the same parent,
// actor and child locks. It never borrows another connection inside Apply.
func (s Store) PrivateSectionReader() inspection.Reader {
	return func(ctx context.Context, p access.Identity, parts []string, at time.Time, after string) (metadata.Enrichment, error) {
		if len(parts) != 2 {
			return metadata.Enrichment{}, metadata.ErrEnrichment
		}
		revision, err := strconv.ParseInt(parts[1], 10, 64)
		if err != nil || revision < 1 || strconv.FormatInt(revision, 10) != parts[1] {
			return metadata.Enrichment{}, metadata.ErrEnrichment
		}
		return s.EnrichPrivateSection(ctx, p, parts[0], revision, at, after)
	}
}
func (s Store) EnrichPrivateSection(ctx context.Context, p access.Identity, id string, revision int64, at time.Time, after string) (metadata.Enrichment, error) {
	if !uuid.MatchString(id) || revision < 1 || at.IsZero() || !metadata.ValidAfter(after) {
		return metadata.Enrichment{}, metadata.ErrEnrichment
	}
	var target Selection
	out := metadata.NewEnrichment(at)
	err := s.authority.PageWhereFor(ctx, p, id, after, metadata.EnrichmentLimit+1,
		`r.kind='metadata' AND r.visibility='private' AND EXISTS(SELECT FROM routing.metadata_records o JOIN routing.metadata_revisions v ON (v.record_id,v.revision)=(o.id,o.current_revision) WHERE o.id=r.id AND v.section_id=$6::uuid AND v.section_revision=$7)`,
		func(ctx context.Context, tx pgx.Tx, parent access.Resource) error {
			if parent.Kind != "road_section" || parent.Revision != revision {
				return access.ErrNotFound
			}
			var head int64
			if err := tx.QueryRow(ctx, `SELECT current_revision FROM routing.road_sections WHERE id=$1 FOR SHARE`, id).Scan(&head); err != nil || head != revision {
				return access.ErrNotFound
			}
			if err := s.checkCatalog(ctx, tx); err != nil {
				return err
			}
			selected, err := loadSelection(ctx, tx, id, revision)
			if err != nil {
				return err
			}
			target, err = s.catalog.restore(selected.JSON())
			if err != nil {
				return err
			}
			if err = related(ctx, tx, p, target.RoadID(), "read"); err != nil {
				return err
			}
			if target.State() != "matched" {
				return ErrReview
			}
			return nil
		}, func(ctx context.Context, tx pgx.Tx, visible []access.Resource) error {
			return s.projectEnrichment(ctx, tx, visible, at, &out, "road_selection", func(record Selection) ([]Occurrence, error) { return s.catalog.MatchSelection(record, target) })
		})
	if err != nil {
		return metadata.Enrichment{}, err
	}
	return out, nil
}

func (s Store) EnrichSection(ctx context.Context, p access.Identity, id string, revision int64, at time.Time, after string) (metadata.Enrichment, error) {
	if !uuid.MatchString(id) || revision < 1 {
		return metadata.Enrichment{}, metadata.ErrEnrichment
	}
	var out metadata.Enrichment
	e := s.authority.Apply(ctx, p, "read", id, 0, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if r.Kind != "road_section" {
			return access.ErrNotFound
		}
		var head int64
		if e := tx.QueryRow(ctx, `SELECT current_revision FROM routing.road_sections WHERE id=$1 FOR SHARE`, id).Scan(&head); e != nil {
			return access.ErrNotFound
		}
		if head != revision {
			return access.ErrNotFound
		}
		if e := s.checkCatalog(ctx, tx); e != nil {
			return e
		}
		target, e := loadSelection(ctx, tx, id, revision)
		if e != nil {
			return e
		}
		target, e = s.catalog.restore(target.JSON())
		if e != nil {
			return e
		}
		if e = related(ctx, tx, p, target.RoadID(), "read"); e != nil {
			return e
		}
		if target.State() != "matched" {
			return ErrReview
		}
		out, e = s.enrich(ctx, p, target.doc.Request.Spans, at, after, "road_selection", func(record Selection) ([]Occurrence, error) { return s.catalog.MatchSelection(record, target) })
		return e
	})
	if e != nil || ctx.Err() != nil {
		if e == nil {
			e = ctx.Err()
		}
		return metadata.Enrichment{}, e
	}
	return out, nil
}

func (s Store) enrich(ctx context.Context, p access.Identity, spans []Span, at time.Time, after, kind string, match func(Selection) ([]Occurrence, error)) (metadata.Enrichment, error) {
	if at.IsZero() || !metadata.ValidAfter(after) {
		return metadata.Enrichment{}, ErrInput
	}
	segments := []string{}
	seen := map[string]bool{}
	for _, span := range spans {
		seg := s.catalog.edges[span.EdgeID].Segment
		if !seen[seg] {
			segments = append(segments, seg)
			seen[seg] = true
		}
	}
	out := metadata.NewEnrichment(at)
	e := s.authority.PageWhere(ctx, p, after, metadata.EnrichmentLimit+1, `r.kind='metadata' AND r.visibility='public' AND r.publication='published' AND EXISTS(SELECT FROM routing.metadata_records o JOIN routing.metadata_revisions v ON (v.record_id,v.revision)=(o.id,o.current_revision) JOIN routing.road_sections s ON s.id=v.section_id AND s.current_revision=v.section_revision JOIN routing.road_section_revisions b ON (b.section_id,b.revision)=(v.section_id,v.section_revision) WHERE o.id=r.id AND v.lifecycle='published' AND b.binding_state='matched' AND b.graph_release=$6 AND b.profile_release=$7 AND b.catalog_sha256=$8 AND EXISTS(SELECT FROM jsonb_array_elements(b.document->'bindings') z WHERE z->'edge'->>'segment_id'=ANY($9::text[])))`, []any{s.catalog.doc.Graph, s.catalog.doc.Profile, s.catalog.hash, segments}, func(ctx context.Context, tx pgx.Tx, rs []access.Resource) error {
		return s.projectEnrichment(ctx, tx, rs, at, &out, kind, match)
	})
	if e != nil {
		return metadata.Enrichment{}, e
	}
	return out, nil
}

func (s Store) projectEnrichment(ctx context.Context, tx pgx.Tx, rs []access.Resource, at time.Time, out *metadata.Enrichment, kind string, match func(Selection) ([]Occurrence, error)) error {
	ids := []string{}
	for _, r := range rs {
		ids = append(ids, r.ID)
	}
	started := time.Now()
	rows, e := tx.Query(ctx, `SELECT v.record_id::text,v.revision,v.canonical_document,v.document_sha256,b.canonical_document,b.document_sha256,t.canonical_document,t.document_sha256 FROM routing.metadata_records o JOIN routing.metadata_revisions v ON (v.record_id,v.revision)=(o.id,o.current_revision) JOIN routing.road_sections s ON s.id=v.section_id AND s.current_revision=v.section_revision JOIN routing.road_section_revisions b ON (b.section_id,b.revision)=(v.section_id,v.section_revision) LEFT JOIN routing.metadata_template_revisions t ON (t.template_id,t.revision)=(v.template_id,v.template_revision) WHERE o.id=ANY($1::uuid[]) AND b.binding_state='matched' ORDER BY o.id FOR SHARE OF s`, ids)
	if e != nil {
		return roadMetadataFailure(ctx, httpapi.RoutingTemplateRead, started, e)
	}
	defer rows.Close()
	scanned := ""
	for rows.Next() {
		var id, dh, bh string
		var rev int64
		var raw, binding []byte
		var tmpl []byte
		var templateHash *string
		if e := rows.Scan(&id, &rev, &raw, &dh, &binding, &bh, &tmpl, &templateHash); e != nil {
			return roadMetadataFailure(ctx, httpapi.RoutingTemplateRead, started, e)
		}
		if digest.Hex(raw) != dh || digest.Hex(binding) != bh {
			return roadMetadataFailure(ctx, httpapi.RoutingTemplateIntegrity, started, access.ErrUnavailable)
		}
		d, e := metadata.DecodeRecord(bytes.NewReader(raw))
		if e != nil {
			return access.ErrUnavailable
		}
		sel, e := s.catalog.restore(binding)
		if e != nil {
			return access.ErrUnavailable
		}
		occ, e := match(sel)
		if e != nil {
			return e
		}
		if !d.Effective(at) || len(occ) == 0 {
			scanned = id
			continue
		}
		matches := []metadata.Match{}
		unique := map[string]bool{}
		for _, m := range occ {
			v := metadata.Match{Kind: kind, Sequence: m.Sequence, EdgeID: m.EdgeID, From: m.From, To: m.To}
			key, _ := json.Marshal(v)
			if !unique[string(key)] {
				matches = append(matches, v)
				unique[string(key)] = true
			}
		}
		projection := metadata.Projection{ID: id, Revision: rev, DocumentJSON: string(raw), Matches: matches}
		if templateHash != nil {
			t, e := decodeRoadTemplate(ctx, tmpl, *templateHash)
			if e != nil {
				return e
			}
			projection.TemplateJSON = string(t.JSON())
		}
		if !out.Append(projection) {
			if scanned == "" {
				return metadata.ErrEnrichmentComplex
			}
			out.Truncated = true
			out.NextAfter = scanned
			return nil
		}
		scanned = id
	}
	if rows.Err() != nil {
		return roadMetadataFailure(ctx, httpapi.RoutingTemplateRead, started, rows.Err())
	}
	if len(rs) == metadata.EnrichmentLimit+1 {
		if scanned == "" {
			scanned = rs[len(rs)-1].ID
		}
		out.Truncated = true
		out.NextAfter = scanned
	}
	return nil
}
