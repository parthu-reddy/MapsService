package roads

import (
	"bytes"
	"context"
	"encoding/json"
	"strconv"
	"strings"
	"unicode/utf8"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/metadata"
)

func reviewReason(reason string) bool {
	return utf8.ValidString(reason) && len(reason) <= 1024 && strings.TrimSpace(reason) != "" && !strings.ContainsRune(reason, 0)
}

func reviewedMapping(old, proposed Selection) bool {
	if proposed.State() != "matched" || proposed.RoadID() != old.RoadID() || proposed.doc.Request.Scope != old.doc.Request.Scope || proposed.doc.Request.Direction != old.doc.Request.Direction {
		return false
	}
	for i := range 2 {
		if distance(old.doc.Request.Anchors[i], proposed.doc.Request.Anchors[i]) > AnchorToleranceMetres {
			return false
		}
	}
	// Endpoint proximity cannot approve a carriageway or grade transfer. Within
	// the bounded straight-edge catalog, require every target endpoint to remain
	// on the old selected trace and conversely, including split/merge interiors.
	covered := func(point Point, edge Edge, bindings []boundSpan) bool {
		for _, b := range bindings {
			if edge.Carriageway != b.Edge.Carriageway || edge.Level != b.Edge.Level || edge.Forward != b.Edge.Forward {
				continue
			}
			a, z := pointAt(b.Edge, b.From), pointAt(b.Edge, b.To)
			dx, dy := z[0]-a[0], z[1]-a[1]
			f := 0.0
			if n := dx*dx + dy*dy; n > 0 {
				f = ((point[0]-a[0])*dx + (point[1]-a[1])*dy) / n
			}
			f = max(0, min(1, f))
			if distance(point, Point{a[0] + f*dx, a[1] + f*dy}) <= AnchorToleranceMetres {
				return true
			}
		}
		return false
	}
	for _, pair := range [][2][]boundSpan{{old.doc.Bindings, proposed.doc.Bindings}, {proposed.doc.Bindings, old.doc.Bindings}} {
		for _, b := range pair[0] {
			if !covered(pointAt(b.Edge, b.From), b.Edge, pair[1]) || !covered(pointAt(b.Edge, b.To), b.Edge, pair[1]) {
				return false
			}
		}
	}
	return true
}

// loadSelection restores the historical catalog, never interpreting old edge
// numbers in a newer graph. The caller holds the section authority lock.
func loadSelection(ctx context.Context, tx pgx.Tx, section string, revision int64) (Selection, error) {
	var raw, cat []byte
	var dh, ch string
	if e := tx.QueryRow(ctx, `SELECT v.canonical_document,v.document_sha256,c.canonical_document,c.catalog_sha256 FROM routing.road_section_revisions v JOIN routing.road_graph_catalogs c ON (c.graph_release,c.profile_release,c.catalog_sha256)=(v.graph_release,v.profile_release,v.catalog_sha256) WHERE v.section_id=$1 AND v.revision=$2`, section, revision).Scan(&raw, &dh, &cat, &ch); e != nil {
		return Selection{}, access.ErrNotFound
	}
	if digest(raw) != dh || digest(cat) != ch {
		return Selection{}, access.ErrUnavailable
	}
	var doc CatalogDocument
	if json.Unmarshal(cat, &doc) != nil {
		return Selection{}, access.ErrUnavailable
	}
	c, e := NewCatalog(doc)
	if e != nil || c.hash != ch {
		return Selection{}, access.ErrUnavailable
	}
	return c.restore(raw)
}

// ReviewRebinding is a synchronous domain review, not a release-switching job.
// Every graph change needs this explicit current-editor decision and reason.
// Quarantine appends the old scope as review-required, suppressing enrichment
// on both graphs. Accepted mappings keep identity but never migrate records or
// publication implicitly. Large realignments require a new explicit selection.
func (s Store) ReviewRebinding(ctx context.Context, p access.Identity, section, key string, expected int64, decision, reason string, candidate *Request) (access.Receipt, error) {
	if !uuid.MatchString(section) || !reviewReason(reason) || (decision != "accept" && decision != "quarantine") || decision == "accept" && candidate == nil {
		return access.Receipt{}, ErrInput
	}
	var proposed Selection
	var e error
	if candidate != nil {
		proposed, e = s.catalog.Resolve(*candidate)
		if e != nil {
			return access.Receipt{}, e
		}
	}
	_, k, e := command(p, "roads:review-rebinding:v1", key)
	if e != nil {
		return access.Receipt{}, e
	}
	body, _ := json.Marshal([]any{decision, reason, json.RawMessage(s.catalog.JSON()), candidate})
	return s.authority.Mutate(ctx, p, access.Mutation{Key: k, Action: "edit", ID: section, Expected: expected, Body: body}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if e := s.checkCatalog(ctx, tx); e != nil {
			return e
		}
		old, e := loadSelection(ctx, tx, section, expected)
		if e != nil {
			return e
		}
		if e := related(ctx, tx, p, old.RoadID(), "edit"); e != nil {
			return e
		}
		if old.doc.Graph == s.catalog.doc.Graph && old.doc.Profile == s.catalog.doc.Profile {
			return ErrInput
		}
		next := proposed
		if decision == "accept" {
			if !reviewedMapping(old, proposed) {
				return ErrReview
			}
		} else {
			var cd CatalogDocument
			var raw []byte
			if e := tx.QueryRow(ctx, `SELECT canonical_document FROM routing.road_graph_catalogs WHERE graph_release=$1 AND profile_release=$2 AND catalog_sha256=$3`, old.doc.Graph, old.doc.Profile, old.doc.CatalogSHA256).Scan(&raw); e != nil || json.Unmarshal(raw, &cd) != nil {
				return access.ErrUnavailable
			}
			c, e := NewCatalog(cd)
			if e != nil {
				return e
			}
			req := old.doc.Request
			req.Method = "noisy_trace"
			next, e = c.Resolve(req)
			if e != nil {
				return e
			}
		}
		if e := s.insert(ctx, tx, p, r, next); e != nil {
			return e
		}
		var proposal any
		if candidate != nil {
			proposal = proposed.JSON()
		}
		if _, e := tx.Exec(ctx, `INSERT INTO routing.road_rebinding_reviews(section_id,revision,source_revision,target_graph,target_profile,target_catalog_sha256,decision,reason,candidate) VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9)`, section, r.Revision, expected, s.catalog.doc.Graph, s.catalog.doc.Profile, s.catalog.hash, decision, reason, proposal); e != nil {
			return access.ErrUnavailable
		}
		_, e = tx.Exec(ctx, `UPDATE routing.road_sections SET current_revision=$2 WHERE id=$1`, section, r.Revision)
		if e != nil {
			return access.ErrUnavailable
		}
		return nil
	})
}

// CorrectMetadataBinding keeps record identity/content and creates a private
// draft on the explicitly reviewed current section. Publication is separate.
func (s Store) CorrectMetadataBinding(ctx context.Context, p access.Identity, id, key string, expected, target int64, reason string) (access.Receipt, error) {
	if !uuid.MatchString(id) || target < 1 || !reviewReason(reason) {
		return access.Receipt{}, ErrInput
	}
	_, k, e := command(p, "roads:metadata-binding-correction:v1", key)
	if e != nil {
		return access.Receipt{}, e
	}
	body, _ := json.Marshal([]any{target, reason})
	return s.authority.Mutate(ctx, p, access.Mutation{Key: k, Action: "edit", ID: id, Expected: expected, Body: body}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		var sid string
		var previous int64
		var raw []byte
		if e := tx.QueryRow(ctx, `SELECT v.section_id::text,v.section_revision,v.canonical_document FROM routing.metadata_records o JOIN routing.metadata_revisions v ON (v.record_id,v.revision)=(o.id,o.current_revision) WHERE o.id=$1`, id).Scan(&sid, &previous, &raw); e != nil {
			return access.ErrNotFound
		}
		if e := sectionPermission(ctx, tx, p, sid, "edit"); e != nil {
			return e
		}
		var current int64
		if e := tx.QueryRow(ctx, `SELECT current_revision FROM routing.road_sections WHERE id=$1`, sid).Scan(&current); e != nil {
			return access.ErrNotFound
		}
		if target != current || target == previous {
			return ErrReview
		}
		sel, e := loadSelection(ctx, tx, sid, target)
		if e != nil {
			return e
		}
		if sel.State() != "matched" || s.catalog == nil || sel.doc.CatalogSHA256 != s.catalog.hash {
			return ErrReview
		}
		var reviewed bool
		if e := tx.QueryRow(ctx, `SELECT EXISTS(SELECT FROM routing.road_rebinding_reviews WHERE section_id=$1 AND revision=$2 AND decision='accept')`, sid, target).Scan(&reviewed); e != nil {
			return access.ErrUnavailable
		}
		if !reviewed {
			return ErrReview
		}
		var fields map[string]json.RawMessage
		if json.Unmarshal(raw, &fields) != nil {
			return access.ErrUnavailable
		}
		fields["subject_revision"], _ = json.Marshal(strconv.FormatInt(target, 10))
		raw, e = json.Marshal(fields)
		if e != nil {
			return access.ErrUnavailable
		}
		d, e := metadata.DecodeRecord(bytes.NewReader(raw))
		if e != nil {
			return e
		}
		if _, e = tx.Exec(ctx, `UPDATE routing.resource_authorities SET visibility='private',publication='draft' WHERE id=$1`, id); e != nil {
			return access.ErrUnavailable
		}
		if e = insertMetadata(ctx, tx, p, r, sid, target, d.JSON(), "draft"); e != nil {
			return e
		}
		_, e = tx.Exec(ctx, `INSERT INTO routing.metadata_binding_corrections(record_id,revision,previous_section_revision,reason) VALUES($1,$2,$3,$4)`, id, r.Revision, previous, reason)
		if e != nil {
			return access.ErrUnavailable
		}
		return nil
	})
}
