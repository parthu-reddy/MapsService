package metadata

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"strconv"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
)

// SpatialStore is the unmounted area-domain adapter. Routing owns its future
// road/saved-route adapter and cannot use these tables. All effects share the
// locked actor/resource transaction with existing authority, audit and retries.
type SpatialStore struct{ Authority access.Store }

func hash(raw []byte) string { h := sha256.Sum256(raw); return hex.EncodeToString(h[:]) }
func command(p access.Identity, operation, key string) (string, string, error) {
	if !keyPattern.MatchString(key) {
		return "", "", issue(400, "MALFORMED_REQUEST")
	}
	if p == nil {
		return "", "", access.ErrUnauthenticated
	}
	i, s, _, _ := p.Authority()
	raw, _ := json.Marshal([]string{i, s, operation, key})
	h := sha256.Sum256(raw)
	h[6] = (h[6] & 15) | 0x80
	h[8] = (h[8] & 63) | 0x80
	return fmt.Sprintf("%x-%x-%x-%x-%x", h[:4], h[4:6], h[6:8], h[8:10], h[10:16]), hash([]byte(operation + "\x00" + key)), nil
}

func (s SpatialStore) CreateTemplate(ctx context.Context, p access.Identity, key string, t Template) (access.Receipt, error) {
	t, e := DecodeTemplate(bytes.NewReader(t.raw))
	if e != nil {
		return access.Receipt{}, e
	}
	id, k, e := command(p, "metadata:template-create:v1", key)
	if e != nil {
		return access.Receipt{}, e
	}
	return s.Authority.Mutate(ctx, p, access.Mutation{Key: k, Action: "create", ID: id, Kind: "metadata", Body: t.raw}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if _, e := tx.Exec(ctx, `INSERT INTO spatial.metadata_objects(id,object_kind) VALUES($1,'template')`, r.ID); e != nil {
			return access.ErrUnavailable
		}
		return insertTemplate(ctx, tx, p, r, t, false)
	})
}

func insertTemplate(ctx context.Context, tx pgx.Tx, p access.Identity, r access.Resource, t Template, retired bool) error {
	i, a, _, _ := p.Authority()
	_, e := tx.Exec(ctx, `INSERT INTO spatial.metadata_template_revisions(object_id,revision,document,canonical_document,document_sha256,author_issuer,author_subject,retired) VALUES($1,$2,$3::jsonb,$4,$5,$6,$7,$8)`, r.ID, r.Revision, string(t.raw), t.raw, hash(t.raw), i, a, retired)
	if e != nil {
		return access.ErrUnavailable
	}
	return nil
}

// ReviseTemplate appends even retirement; old definitions remain resolvable.
// Retired templates cannot accept new records or be revived by this contract.
func (s SpatialStore) ReviseTemplate(ctx context.Context, p access.Identity, id, key string, expected int64, t Template, retired bool) (access.Receipt, error) {
	t, e := DecodeTemplate(bytes.NewReader(t.raw))
	if e != nil {
		return access.Receipt{}, e
	}
	_, k, e := command(p, "metadata:template-revise:v1", key)
	if e != nil {
		return access.Receipt{}, e
	}
	body, _ := json.Marshal([]any{json.RawMessage(t.raw), retired})
	return s.Authority.Mutate(ctx, p, access.Mutation{Key: k, Action: "edit", ID: id, Expected: expected, Body: body}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		var wasRetired bool
		if e := tx.QueryRow(ctx, `SELECT v.retired FROM spatial.metadata_objects o JOIN spatial.metadata_template_revisions v ON (v.object_id,v.revision)=(o.id,o.current_revision) WHERE o.id=$1 AND o.object_kind='template' FOR UPDATE OF o`, r.ID).Scan(&wasRetired); e != nil {
			return access.ErrNotFound
		}
		if wasRetired {
			return issue(422, "TEMPLATE_RETIRED")
		}
		if e := insertTemplate(ctx, tx, p, r, t, retired); e != nil {
			return e
		}
		if _, e := tx.Exec(ctx, `UPDATE spatial.metadata_objects SET current_revision=$2 WHERE id=$1`, r.ID, r.Revision); e != nil {
			return access.ErrUnavailable
		}
		return nil
	})
}

// related requires current private read or edit permission while holding the
// subject/template authority lock. The caller's actor is already locked by
// Authority.Mutate/Apply; concurrent revocation cannot race this transaction.
func related(ctx context.Context, tx pgx.Tx, p access.Identity, id, kind, permission string) error {
	if p == nil {
		return access.ErrNotFound
	}
	i, a, _, _ := p.Authority()
	var ownerI, ownerA string
	if e := tx.QueryRow(ctx, `SELECT owner_issuer,owner_subject FROM spatial.resource_authorities WHERE id=$1 AND kind=$2 FOR SHARE`, id, kind).Scan(&ownerI, &ownerA); e != nil {
		return access.ErrNotFound
	}
	if i == ownerI && a == ownerA {
		return nil
	}
	var ok bool
	if e := tx.QueryRow(ctx, `SELECT EXISTS(SELECT FROM spatial.resource_grants WHERE resource_id=$1 AND issuer=$2 AND subject=$3 AND $4=ANY(permissions))`, id, i, a, permission).Scan(&ok); e != nil {
		return access.ErrUnavailable
	}
	if !ok {
		return access.ErrNotFound
	}
	return nil
}

func (s SpatialStore) CreateAreaRecord(ctx context.Context, p access.Identity, key string, d Document) (access.Receipt, error) {
	return s.createAreaRecord(ctx, p, key, d, nil)
}

func (s SpatialStore) createAreaRecord(ctx context.Context, p access.Identity, key string, d Document, transfer *Transfer) (access.Receipt, error) {
	d, e := DecodeRecord(bytes.NewReader(d.raw))
	if e != nil {
		return access.Receipt{}, e
	}
	if d.subject.Kind != "custom_area" {
		return access.Receipt{}, issue(422, "WRONG_SUBJECT_DOMAIN")
	}
	id, k, e := command(p, "metadata:area-record-create:v1", key)
	if e != nil {
		return access.Receipt{}, e
	}
	areaID, e := pgxUUID(d.subject.ID)
	if e != nil {
		return access.Receipt{}, e
	}
	rev, e := strconv.ParseInt(d.subject.Revision, 10, 64)
	if e != nil || rev < 1 || strconv.FormatInt(rev, 10) != d.subject.Revision {
		return access.Receipt{}, issue(400, "MALFORMED_REQUEST")
	}
	body := d.raw
	if transfer != nil {
		body = transfer.JSON()
	}
	return s.Authority.Mutate(ctx, p, access.Mutation{Key: k, Action: "create", ID: id, Kind: "metadata", Body: body}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if e := related(ctx, tx, p, areaID, "area", "edit"); e != nil {
			return e
		}
		if transfer != nil {
			context, e := areaTransferContext(ctx, tx, d.subject, true)
			if e != nil {
				return e
			}
			if !bytes.Equal(context, transfer.Context()) {
				return issue(422, "SUBJECT_REVISION_UNAVAILABLE")
			}
		}
		var valid bool
		if e := tx.QueryRow(ctx, `SELECT EXISTS(SELECT FROM spatial.area_records a JOIN spatial.area_revisions v ON (v.area_id,v.revision)=(a.id,$2) WHERE a.id=$1 AND a.lifecycle='active' AND v.geometry_state='validated')`, areaID, rev).Scan(&valid); e != nil {
			return access.ErrUnavailable
		}
		if !valid {
			return issue(422, "SUBJECT_REVISION_UNAVAILABLE")
		}
		var templateID any
		var templateRev any
		if d.templateID != "" {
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
			if e = d.Validate(t); e != nil {
				return e
			}
			templateID, templateRev = d.templateID, d.templateRevision
		}
		if _, e := tx.Exec(ctx, `INSERT INTO spatial.metadata_objects(id,object_kind) VALUES($1,'record')`, r.ID); e != nil {
			return access.ErrUnavailable
		}
		i, a, _, _ := p.Authority()
		_, e := tx.Exec(ctx, `INSERT INTO spatial.metadata_record_revisions(object_id,revision,subject_id,subject_revision,document,canonical_document,document_sha256,template_id,template_revision,author_issuer,author_subject) VALUES($1,1,$2,$3,$4::jsonb,$5,$6,$7,$8,$9,$10)`, r.ID, areaID, rev, string(d.raw), d.raw, hash(d.raw), templateID, templateRev, i, a)
		if e != nil {
			return access.ErrUnavailable
		}
		return nil
	})
}

func pgxUUID(s string) (string, error) {
	// Fixed canonical form keeps equivalent textual IDs from aliasing retries.
	if !uuidPattern.MatchString(s) {
		return "", issue(400, "MALFORMED_REQUEST")
	}
	return s, nil
}

type Snapshot struct {
	Document                                Document
	Template                                *Template
	Revision                                int64
	AuthorIssuer, AuthorSubject, RecordedAt string
	Lifecycle, Reason                       string
}

func (s SpatialStore) ReadRecord(ctx context.Context, p access.Identity, id string) (Snapshot, error) {
	return s.GetRevision(ctx, p, id, 0)
}

func (s SpatialStore) ReadTemplate(ctx context.Context, p access.Identity, id string, revision int64) (Template, error) {
	if _, e := pgxUUID(id); e != nil {
		return Template{}, e
	}
	if revision < 1 {
		return Template{}, issue(400, "MALFORMED_REQUEST")
	}
	var out Template
	e := s.Authority.Apply(ctx, p, "history", id, 0, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		var raw []byte
		if e := tx.QueryRow(ctx, `SELECT canonical_document FROM spatial.metadata_template_revisions WHERE object_id=$1 AND revision=$2`, r.ID, revision).Scan(&raw); e != nil {
			return access.ErrNotFound
		}
		var e error
		out, e = DecodeTemplate(bytes.NewReader(raw))
		if e != nil {
			return access.ErrUnavailable
		}
		return nil
	})
	if e != nil {
		return Template{}, e
	}
	return out, nil
}
