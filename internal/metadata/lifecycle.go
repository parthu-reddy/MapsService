package metadata

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"strconv"
	"strings"
	"time"
	"unicode/utf8"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
)

func ETag(id string, revision int64) string { return fmt.Sprintf(`"metadata:%s:%d"`, id, revision) }
func ParseETag(id, tag string) (int64, error) {
	if tag == "" {
		return 0, access.ErrPreconditionRequired
	}
	prefix := `"metadata:` + id + `:`
	if !strings.HasPrefix(tag, prefix) || !strings.HasSuffix(tag, `"`) {
		return 0, access.ErrStale
	}
	value := strings.TrimSuffix(strings.TrimPrefix(tag, prefix), `"`)
	n, e := strconv.ParseInt(value, 10, 64)
	if e != nil || n < 1 || strconv.FormatInt(n, 10) != value {
		return 0, access.ErrStale
	}
	return n, nil
}

// Effective selects the explicitly requested instant, independently of recorded
// time. Correcting a head never rewrites a historical revision.
func (d Document) Effective(at time.Time) bool {
	var m map[string]json.RawMessage
	if json.Unmarshal(d.raw, &m) != nil {
		return false
	}
	for _, k := range []string{"valid_from", "valid_to"} {
		var v string
		if len(m[k]) == 0 || string(m[k]) == "null" {
			continue
		}
		if json.Unmarshal(m[k], &v) != nil {
			return false
		}
		t, e := time.Parse(time.RFC3339Nano, v)
		if e != nil {
			return false
		}
		if k == "valid_from" && at.Before(t) || k == "valid_to" && !at.Before(t) {
			return false
		}
	}
	return true
}

func reasonOK(reason string) bool {
	return strings.TrimSpace(reason) != "" && len(reason) <= 1024 && utf8.ValidString(reason) && !strings.ContainsRune(reason, 0)
}

func (s SpatialStore) validateArea(ctx context.Context, tx pgx.Tx, p access.Identity, d Document, permission string) error {
	if d.subject.Kind != "custom_area" {
		return issue(422, "WRONG_SUBJECT_DOMAIN")
	}
	if _, e := pgxUUID(d.subject.ID); e != nil {
		return e
	}
	rev, e := strconv.ParseInt(d.subject.Revision, 10, 64)
	if e != nil || rev < 1 || strconv.FormatInt(rev, 10) != d.subject.Revision {
		return issue(400, "MALFORMED_REQUEST")
	}
	if e = related(ctx, tx, p, d.subject.ID, "area", permission); e != nil {
		return e
	}
	var valid bool
	if e = tx.QueryRow(ctx, `SELECT EXISTS(SELECT FROM spatial.area_records a JOIN spatial.area_revisions v ON (v.area_id,v.revision)=(a.id,$2) WHERE a.id=$1 AND a.lifecycle='active' AND v.geometry_state='validated')`, d.subject.ID, rev).Scan(&valid); e != nil {
		return access.ErrUnavailable
	}
	if !valid {
		return issue(422, "SUBJECT_REVISION_UNAVAILABLE")
	}
	return nil
}
func (s SpatialStore) validateTemplate(ctx context.Context, tx pgx.Tx, p access.Identity, d Document) error {
	if d.templateID == "" {
		return nil
	}
	if _, e := pgxUUID(d.templateID); e != nil {
		return e
	}
	if e := related(ctx, tx, p, d.templateID, "metadata", "read"); e != nil {
		return e
	}
	var raw []byte
	var retired bool
	if e := tx.QueryRow(ctx, `SELECT h.retired,v.canonical_document FROM spatial.metadata_objects o JOIN spatial.metadata_template_revisions h ON (h.object_id,h.revision)=(o.id,o.current_revision) JOIN spatial.metadata_template_revisions v ON v.object_id=o.id AND v.revision=$2 WHERE o.id=$1 AND o.object_kind='template' FOR SHARE OF o`, d.templateID, d.templateRevision).Scan(&retired, &raw); e != nil {
		return access.ErrNotFound
	}
	if retired {
		return issue(422, "TEMPLATE_RETIRED")
	}
	t, e := DecodeTemplate(bytes.NewReader(raw))
	if e != nil {
		return access.ErrUnavailable
	}
	return d.Validate(t)
}

// ReplaceAreaRecord is a complete explicit replacement. Omitted attributes are
// removed; null remains a value. Any content edit returns to private draft and
// needs a fresh publisher approval. The subject itself cannot be retargeted.
func (s SpatialStore) ReplaceAreaRecord(ctx context.Context, p access.Identity, id, key string, expected int64, d Document, reason string) (access.Receipt, error) {
	d, e := DecodeRecord(bytes.NewReader(d.raw))
	if e != nil {
		return access.Receipt{}, e
	}
	return s.change(ctx, p, id, key, expected, "edit", d, reason)
}
func (s SpatialStore) Publish(ctx context.Context, p access.Identity, id, key string, expected int64, reason string) (access.Receipt, error) {
	return s.change(ctx, p, id, key, expected, "publish", Document{}, reason)
}
func (s SpatialStore) Withdraw(ctx context.Context, p access.Identity, id, key string, expected int64, reason string) (access.Receipt, error) {
	return s.change(ctx, p, id, key, expected, "withdraw", Document{}, reason)
}
func (s SpatialStore) change(ctx context.Context, p access.Identity, id, key string, expected int64, action string, d Document, reason string) (access.Receipt, error) {
	if _, e := pgxUUID(id); e != nil {
		return access.Receipt{}, e
	}
	if !reasonOK(reason) {
		return access.Receipt{}, issue(422, "INVALID_CHANGE_REASON")
	}
	_, k, e := command(p, "metadata:record-"+action+":v1", key)
	if e != nil {
		return access.Receipt{}, e
	}
	return s.keyed(ctx, p, id, k, expected, action, d, reason)
}

// ReplayWithdraw re-applies a journaled withdrawal after a database restore,
// with its original internal key and body: an applied one replays its stored
// receipt, a lost one is applied again through the same domain effect.
func (s SpatialStore) ReplayWithdraw(ctx context.Context, p access.Identity, c access.Mutation) (access.Receipt, error) {
	var body []json.RawMessage
	var reason string
	if c.Action != "withdraw" || json.Unmarshal(c.Body, &body) != nil || len(body) != 2 || string(body[0]) != "null" || json.Unmarshal(body[1], &reason) != nil {
		return access.Receipt{}, access.ErrDenied
	}
	if _, e := pgxUUID(c.ID); e != nil || !reasonOK(reason) {
		return access.Receipt{}, access.ErrDenied
	}
	return s.keyed(ctx, p, c.ID, c.Key, c.Expected, "withdraw", Document{}, reason)
}

func (s SpatialStore) keyed(ctx context.Context, p access.Identity, id, k string, expected int64, action string, d Document, reason string) (access.Receipt, error) {
	body, _ := json.Marshal([]any{json.RawMessage(d.raw), reason})
	return s.Authority.Mutate(ctx, p, access.Mutation{Key: k, Action: action, ID: id, Expected: expected, Body: body}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		old, e := loadRecord(ctx, tx, id, 0)
		if e != nil {
			return e
		}
		lifecycle := "draft"
		if action == "edit" {
			if d.subject != old.Document.subject {
				return issue(422, "SUBJECT_IMMUTABLE")
			}
			if e = s.validateArea(ctx, tx, p, d, "edit"); e != nil {
				return e
			}
			if e = s.validateTemplate(ctx, tx, p, d); e != nil {
				return e
			}
			if _, e = tx.Exec(ctx, `UPDATE spatial.resource_authorities SET visibility='private',publication='draft' WHERE id=$1`, id); e != nil {
				return access.ErrUnavailable
			}
		} else {
			d = old.Document
			if e = s.validateArea(ctx, tx, p, d, "read"); e != nil {
				return e
			}
			if action == "publish" {
				if old.Lifecycle == "published" {
					return issue(422, "INVALID_LIFECYCLE")
				}
				lifecycle = "published"
			} else {
				if old.Lifecycle != "published" {
					return issue(422, "INVALID_LIFECYCLE")
				}
				lifecycle = "withdrawn"
			}
		}
		var templateID, templateRevision any
		if d.templateID != "" {
			templateID, templateRevision = d.templateID, d.templateRevision
		}
		i, a, _, _ := p.Authority()
		rev, _ := strconv.ParseInt(d.subject.Revision, 10, 64)
		if _, e = tx.Exec(ctx, `INSERT INTO spatial.metadata_record_revisions(object_id,revision,subject_id,subject_revision,document,canonical_document,document_sha256,template_id,template_revision,author_issuer,author_subject,lifecycle,reason) VALUES($1,$2,$3,$4,$5::jsonb,$6,$7,$8,$9,$10,$11,$12,$13)`, id, r.Revision, d.subject.ID, rev, string(d.raw), d.raw, digest.Hex(d.raw), templateID, templateRevision, i, a, lifecycle, reason); e != nil {
			return access.ErrUnavailable
		}
		if _, e = tx.Exec(ctx, `UPDATE spatial.metadata_objects SET current_revision=$2 WHERE id=$1`, id, r.Revision); e != nil {
			return access.ErrUnavailable
		}
		return nil
	})
}

func loadRecord(ctx context.Context, tx pgx.Tx, id string, revision int64) (Snapshot, error) {
	var out Snapshot
	var raw, tmpl []byte
	e := tx.QueryRow(ctx, `SELECT v.canonical_document,v.revision,v.author_issuer,v.author_subject,to_char(v.recorded_at AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS.US"Z"'),v.lifecycle,v.reason,t.canonical_document FROM spatial.metadata_objects o JOIN spatial.metadata_record_revisions v ON v.object_id=o.id AND v.revision=CASE WHEN $2::bigint=0 THEN o.current_revision ELSE $2 END LEFT JOIN spatial.metadata_template_revisions t ON (t.object_id,t.revision)=(v.template_id,v.template_revision) WHERE o.id=$1 AND o.object_kind='record'`, id, revision).Scan(&raw, &out.Revision, &out.AuthorIssuer, &out.AuthorSubject, &out.RecordedAt, &out.Lifecycle, &out.Reason, &tmpl)
	if e != nil {
		return out, access.ErrNotFound
	}
	out.Document, e = DecodeRecord(bytes.NewReader(raw))
	if e != nil {
		return Snapshot{}, access.ErrUnavailable
	}
	if tmpl != nil {
		v, e := DecodeTemplate(bytes.NewReader(tmpl))
		if e != nil {
			return Snapshot{}, access.ErrUnavailable
		}
		out.Template = &v
	}
	return out, nil
}
func (s SpatialStore) GetRevision(ctx context.Context, p access.Identity, id string, revision int64) (Snapshot, error) {
	if _, e := pgxUUID(id); e != nil {
		return Snapshot{}, e
	}
	if revision < 0 {
		return Snapshot{}, issue(400, "MALFORMED_REQUEST")
	}
	var out Snapshot
	e := s.Authority.Apply(ctx, p, "history", id, 0, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		x, e := loadRecord(ctx, tx, id, revision)
		if e != nil {
			return e
		}
		if e = related(ctx, tx, p, x.Document.subject.ID, "area", "read"); e != nil {
			return e
		}
		out = x
		return nil
	})
	if e != nil {
		return Snapshot{}, e
	}
	return out, nil
}

type Revision struct {
	Revision   int64  `json:"revision"`
	Lifecycle  string `json:"lifecycle"`
	RecordedAt string `json:"recorded_at"`
	Reason     string `json:"reason"`
}
type History struct {
	Items      []Revision `json:"items"`
	NextBefore int64      `json:"next_before,omitempty"`
}

func (s SpatialStore) History(ctx context.Context, p access.Identity, id string, before int64, limit int) (History, error) {
	if _, e := pgxUUID(id); e != nil {
		return History{}, e
	}
	if before < 0 || limit < 1 || limit > 20 {
		return History{}, issue(400, "MALFORMED_REQUEST")
	}
	out := History{Items: []Revision{}}
	e := s.Authority.Apply(ctx, p, "history", id, 0, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		head, e := loadRecord(ctx, tx, id, 0)
		if e != nil {
			return e
		}
		if e = related(ctx, tx, p, head.Document.subject.ID, "area", "read"); e != nil {
			return e
		}
		rows, e := tx.Query(ctx, `SELECT revision,lifecycle,to_char(recorded_at AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS.US"Z"'),reason FROM spatial.metadata_record_revisions WHERE object_id=$1 AND ($2::bigint=0 OR revision<$2) ORDER BY revision DESC LIMIT $3`, id, before, limit+1)
		if e != nil {
			return access.ErrUnavailable
		}
		defer rows.Close()
		for rows.Next() {
			var v Revision
			if e = rows.Scan(&v.Revision, &v.Lifecycle, &v.RecordedAt, &v.Reason); e != nil {
				return access.ErrUnavailable
			}
			if len(out.Items) == limit {
				out.NextBefore = out.Items[len(out.Items)-1].Revision
				break
			}
			out.Items = append(out.Items, v)
		}
		return rows.Err()
	})
	if e != nil {
		return History{}, e
	}
	return out, nil
}

// PublicRecord returns only the approved current record projection. It never
// returns area geometry, private area attributes, author, reason or history.
// Publishing explicitly exposes this record's subject reference and entire
// attribute/source/template snapshot; narrower data belongs in another record.
func (s SpatialStore) PublicRecord(ctx context.Context, id string, at time.Time) (Snapshot, error) {
	if _, e := pgxUUID(id); e != nil {
		return Snapshot{}, e
	}
	var out Snapshot
	e := s.Authority.Apply(ctx, nil, "read", id, 0, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		x, e := loadRecord(ctx, tx, id, 0)
		if e != nil {
			return e
		}
		if x.Lifecycle != "published" || !x.Document.Effective(at) {
			return access.ErrNotFound
		}
		x.AuthorIssuer = ""
		x.AuthorSubject = ""
		x.Reason = ""
		x.RecordedAt = ""
		out = x
		return nil
	})
	if e != nil {
		return Snapshot{}, e
	}
	return out, nil
}
