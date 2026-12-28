package roads

import (
	"bytes"
	"context"
	"errors"
	"net/http"
	"strconv"
	"strings"
	"time"
	"unicode/utf8"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/httpapi"
)

// MetadataHandler is an opt-in, routing-owned adapter. Production binaries do
// not mount it. No spatial template registry or request-derived actor is used.
func MetadataHandler(s Store, resolve func(*http.Request) access.Identity) http.Handler {
	return metadata.EditorHandler(roadEditor{s}, roadEditor{s}, "/api/v1/road-metadata/", "sections", resolve)
}

type roadEditor struct{ Store }

func (s roadEditor) ListTemplates(c context.Context, p access.Identity, after string) (out metadata.Page, e error) {
	defer func() { e = editorError(e) }()
	return s.Store.ListTemplates(c, p, after)
}
func (s roadEditor) ReadTemplate(c context.Context, p access.Identity, id string, rev int64) (out metadata.Template, e error) {
	defer func() { e = editorError(e) }()
	return s.Store.ReadTemplate(c, p, id, rev)
}
func (s roadEditor) CreateTemplate(c context.Context, p access.Identity, key string, t metadata.Template) (out access.Receipt, e error) {
	defer func() { e = editorError(e) }()
	return s.Store.CreateTemplate(c, p, key, t)
}
func (s roadEditor) ReviseTemplate(c context.Context, p access.Identity, id, key string, rev int64, t metadata.Template, retired bool) (out access.Receipt, e error) {
	defer func() { e = editorError(e) }()
	return s.Store.ReviseTemplate(c, p, id, key, rev, t, retired)
}

func editorError(e error) error {
	switch {
	case errors.Is(e, ErrInput):
		return &metadata.Issue{Status: 400, Code: ErrInput.Error()}
	case errors.Is(e, ErrGraph), errors.Is(e, ErrReview):
		return &metadata.Issue{Status: 409, Code: e.Error()}
	}
	return e
}
func validEditorReason(reason string) bool {
	return strings.TrimSpace(reason) != "" && len(reason) <= 1024 && utf8.ValidString(reason) && !strings.ContainsRune(reason, 0)
}

// Hold the current section and durable road authority, head and catalogue locks
// through the operation's transaction. Historical or quarantined bindings are
// inspectable only through their owning correction tools, never new editor writes.
func (s Store) currentMetadataSection(ctx context.Context, tx pgx.Tx, p access.Identity, id string, rev int64, permission string) error {
	if p != nil {
		if e := sectionPermission(ctx, tx, p, id, permission); e != nil {
			return e
		}
	}
	var current int64
	if e := tx.QueryRow(ctx, `SELECT current_revision FROM routing.road_sections WHERE id=$1 FOR SHARE`, id).Scan(&current); e != nil {
		return access.ErrNotFound
	}
	if current != rev {
		return access.ErrStale
	}
	if e := s.checkCatalog(ctx, tx); e != nil {
		return e
	}
	v, e := loadSelection(ctx, tx, id, rev)
	if e != nil {
		return e
	}
	v, e = s.catalog.restore(v.JSON())
	if e != nil {
		return e
	}
	if v.State() != "matched" {
		return ErrReview
	}
	return nil
}
func (s roadEditor) CreateRecord(c context.Context, p access.Identity, k string, d metadata.Document) (r access.Receipt, e error) {
	defer func() { e = editorError(e) }()
	return s.putMetadata(c, p, "", k, 0, d, "", true)
}
func (s roadEditor) ReplaceRecord(c context.Context, p access.Identity, id, k string, rev int64, d metadata.Document, reason string) (r access.Receipt, e error) {
	defer func() { e = editorError(e) }()
	if !validEditorReason(reason) {
		return r, ErrInput
	}
	return s.putMetadata(c, p, id, k, rev, d, reason, true)
}
func (s roadEditor) Publish(c context.Context, p access.Identity, id, k string, rev int64, reason string) (r access.Receipt, e error) {
	defer func() { e = editorError(e) }()
	if !validEditorReason(reason) {
		return r, ErrInput
	}
	return s.publishMetadata(c, p, id, k, rev, true, reason, true)
}
func (s roadEditor) Withdraw(c context.Context, p access.Identity, id, k string, rev int64, reason string) (r access.Receipt, e error) {
	defer func() { e = editorError(e) }()
	if !validEditorReason(reason) {
		return r, ErrInput
	}
	return s.publishMetadata(c, p, id, k, rev, false, reason, true)
}
func loadEditorRecord(ctx context.Context, tx pgx.Tx, id string, rev int64) (metadata.Snapshot, error) {
	started := time.Now()
	var out metadata.Snapshot
	var raw []byte
	var tmpl []byte
	var templateHash *string
	var hash string
	e := tx.QueryRow(ctx, `SELECT v.canonical_document,v.document_sha256,v.revision,v.lifecycle,v.author_issuer,v.author_subject,to_char(v.recorded_at AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS.US"Z"'),v.reason,t.canonical_document,t.document_sha256 FROM routing.metadata_records o JOIN routing.metadata_revisions v ON v.record_id=o.id AND v.revision=CASE WHEN $2::bigint=0 THEN o.current_revision ELSE $2 END LEFT JOIN routing.metadata_template_revisions t ON (t.template_id,t.revision)=(v.template_id,v.template_revision) WHERE o.id=$1`, id, rev).Scan(&raw, &hash, &out.Revision, &out.Lifecycle, &out.AuthorIssuer, &out.AuthorSubject, &out.RecordedAt, &out.Reason, &tmpl, &templateHash)
	if e != nil {
		if errors.Is(e, pgx.ErrNoRows) {
			return out, access.ErrNotFound
		}
		return out, templateFailure(ctx, httpapi.RoutingTemplateRead, started, e)
	}
	if digest.Hex(raw) != hash {
		return metadata.Snapshot{}, access.ErrUnavailable
	}
	out.Document, e = metadata.DecodeRecord(bytes.NewReader(raw))
	if e != nil {
		return metadata.Snapshot{}, access.ErrUnavailable
	}
	if templateHash != nil {
		t, e := decodeRoadTemplate(ctx, tmpl, *templateHash)
		if e != nil {
			return metadata.Snapshot{}, e
		}
		out.Template = &t
	}
	return out, nil
}
func (s roadEditor) checkRecordSection(c context.Context, tx pgx.Tx, p access.Identity, v metadata.Snapshot) error {
	sub := v.Document.Subject()
	rev, e := strconv.ParseInt(sub.Revision, 10, 64)
	if e != nil || sub.Kind != "road_section" {
		return access.ErrUnavailable
	}
	return s.currentMetadataSection(c, tx, p, sub.ID, rev, "read")
}
func (s roadEditor) GetRevision(c context.Context, p access.Identity, id string, rev int64) (out metadata.Snapshot, e error) {
	defer func() { e = editorError(e) }()
	if !uuid.MatchString(id) || rev < 0 {
		return out, ErrInput
	}
	e = s.authority.Apply(c, p, "history", id, 0, func(c context.Context, tx pgx.Tx, r access.Resource) error {
		if r.Kind != "metadata" {
			return access.ErrNotFound
		}
		v, e := loadEditorRecord(c, tx, id, rev)
		if e != nil {
			return e
		}
		if e = s.checkRecordSection(c, tx, p, v); e != nil {
			return e
		}
		out = v
		return nil
	})
	if e != nil {
		return metadata.Snapshot{}, e
	}
	return out, nil
}
func (s roadEditor) ListRecords(c context.Context, p access.Identity, id, after string) (out metadata.Page, e error) {
	defer func() { e = editorError(e) }()
	out.Items = []metadata.Item{}
	if !uuid.MatchString(id) || after != "" && !uuid.MatchString(after) {
		return out, ErrInput
	}
	e = s.authority.PageWhereFor(c, p, id, after, 21, `r.kind='metadata' AND EXISTS(SELECT FROM routing.metadata_records o JOIN routing.metadata_revisions v ON (v.record_id,v.revision)=(o.id,o.current_revision) WHERE o.id=r.id AND v.section_id=$6 AND v.section_revision=$7)`, func(c context.Context, tx pgx.Tx, r access.Resource) error {
		if r.Kind != "road_section" {
			return access.ErrNotFound
		}
		return s.currentMetadataSection(c, tx, p, id, r.Revision, "read")
	}, func(c context.Context, tx pgx.Tx, rs []access.Resource) error {
		for _, r := range rs {
			if len(out.Items) == 20 {
				out.NextAfter = out.Items[19].ID
				break
			}
			v, e := loadEditorRecord(c, tx, r.ID, 0)
			if e != nil {
				return e
			}
			out.Items = append(out.Items, metadata.Item{ID: r.ID, Revision: r.Revision, Lifecycle: v.Lifecycle})
		}
		return nil
	})
	if e != nil {
		return metadata.Page{}, e
	}
	return out, nil
}
func (s roadEditor) History(c context.Context, p access.Identity, id string, before int64, limit int) (out metadata.History, e error) {
	defer func() { e = editorError(e) }()
	out.Items = []metadata.Revision{}
	if !uuid.MatchString(id) || before < 0 || limit < 1 || limit > 20 {
		return out, ErrInput
	}
	e = s.authority.Apply(c, p, "history", id, 0, func(c context.Context, tx pgx.Tx, r access.Resource) error {
		if r.Kind != "metadata" {
			return access.ErrNotFound
		}
		head, e := loadEditorRecord(c, tx, id, 0)
		if e != nil {
			return e
		}
		if e = s.checkRecordSection(c, tx, p, head); e != nil {
			return e
		}
		rows, e := tx.Query(c, `SELECT revision,lifecycle,to_char(recorded_at AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS.US"Z"'),reason FROM routing.metadata_revisions WHERE record_id=$1 AND ($2::bigint=0 OR revision<$2) ORDER BY revision DESC LIMIT $3`, id, before, limit+1)
		if e != nil {
			return access.ErrUnavailable
		}
		defer rows.Close()
		for rows.Next() {
			var v metadata.Revision
			if e = rows.Scan(&v.Revision, &v.Lifecycle, &v.RecordedAt, &v.Reason); e != nil {
				return access.ErrUnavailable
			}
			if len(out.Items) == limit {
				out.NextBefore = out.Items[limit-1].Revision
				break
			}
			out.Items = append(out.Items, v)
		}
		return rows.Err()
	})
	if e != nil {
		return metadata.History{}, e
	}
	return out, nil
}
func (s roadEditor) PublicRecord(c context.Context, id string, at time.Time) (out metadata.Snapshot, e error) {
	defer func() { e = editorError(e) }()
	if !uuid.MatchString(id) || at.IsZero() {
		return out, ErrInput
	}
	e = s.authority.Apply(c, nil, "read", id, 0, func(c context.Context, tx pgx.Tx, r access.Resource) error {
		if r.Kind != "metadata" {
			return access.ErrNotFound
		}
		v, e := loadEditorRecord(c, tx, id, 0)
		if e != nil {
			return e
		}
		if v.Lifecycle != "published" || !v.Document.Effective(at) {
			return access.ErrNotFound
		}
		if e = s.checkRecordSection(c, tx, nil, v); e != nil {
			return e
		}
		v.AuthorIssuer = ""
		v.AuthorSubject = ""
		v.RecordedAt = ""
		v.Reason = ""
		out = v
		return nil
	})
	if e != nil {
		return metadata.Snapshot{}, e
	}
	return out, nil
}
