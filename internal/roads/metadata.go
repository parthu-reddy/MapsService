package roads

import (
	"bytes"
	"context"
	"encoding/json"
	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/metadata"
	"strconv"
)

// PutMetadata creates or explicitly replaces a complete private descriptive
// record. Edits withdraw publication. Templates need a routing-owned registry;
// unresolved spatial template references remain refused.
func (s Store) PutMetadata(ctx context.Context, p access.Identity, id, key string, expected int64, d metadata.Document) (access.Receipt, error) {
	return s.putMetadata(ctx, p, id, key, expected, d, "", false)
}
func (s Store) putMetadata(ctx context.Context, p access.Identity, id, key string, expected int64, d metadata.Document, reason string, editor bool) (access.Receipt, error) {
	d, e := metadata.DecodeRecord(bytes.NewReader(d.JSON()))
	if e != nil {
		return access.Receipt{}, e
	}
	sub := d.Subject()
	rev, e := strconv.ParseInt(sub.Revision, 10, 64)
	if sub.Kind != "road_section" || !uuid.MatchString(sub.ID) || e != nil || rev < 1 || strconv.FormatInt(rev, 10) != sub.Revision {
		return access.Receipt{}, ErrInput
	}
	var v struct {
		Template json.RawMessage `json:"template"`
	}
	_ = json.Unmarshal(d.JSON(), &v)
	if len(v.Template) > 0 && string(v.Template) != "null" {
		return access.Receipt{}, ErrInput
	}
	newID, k, e := command(p, "roads:metadata-put:v1", key)
	if e != nil {
		return access.Receipt{}, e
	}
	action := "edit"
	if id == "" {
		id = newID
		action = "create"
	} else if !uuid.MatchString(id) {
		return access.Receipt{}, ErrInput
	}
	body := d.JSON()
	if reason != "" {
		body, _ = json.Marshal([]any{json.RawMessage(d.JSON()), reason})
	}
	var guard access.Effect
	if editor {
		guard = func(ctx context.Context, tx pgx.Tx, _ access.Resource) error {
			return s.currentMetadataSection(ctx, tx, p, sub.ID, rev, "edit")
		}
	}
	return s.authority.Mutate(ctx, p, access.Mutation{Key: k, Action: action, ID: id, Kind: "metadata", Expected: expected, Body: body, Guard: guard}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		// Section and durable road must both permit the current editor. Lock section
		// authority before reading the selected immutable revision.
		if e := sectionPermission(ctx, tx, p, sub.ID, "edit"); e != nil {
			return e
		}
		var state string
		if e := tx.QueryRow(ctx, `SELECT binding_state FROM routing.road_section_revisions WHERE section_id=$1 AND revision=$2`, sub.ID, rev).Scan(&state); e != nil {
			return access.ErrNotFound
		}
		if state != "matched" {
			return ErrReview
		}
		if action == "create" {
			if _, e := tx.Exec(ctx, `INSERT INTO routing.metadata_records(id) VALUES($1)`, id); e != nil {
				return access.ErrUnavailable
			}
		} else {
			var sid string
			var sr int64
			if e := tx.QueryRow(ctx, `SELECT v.section_id::text,v.section_revision FROM routing.metadata_records o JOIN routing.metadata_revisions v ON (v.record_id,v.revision)=(o.id,o.current_revision) WHERE o.id=$1`, id).Scan(&sid, &sr); e != nil {
				return access.ErrNotFound
			}
			if sid != sub.ID || sr != rev {
				return ErrInput
			}
			if _, e := tx.Exec(ctx, `UPDATE routing.resource_authorities SET visibility='private',publication='draft' WHERE id=$1`, id); e != nil {
				return access.ErrUnavailable
			}
		}
		return insertMetadata(ctx, tx, p, r, sub.ID, rev, d.JSON(), "draft", reason)
	})
}
func sectionPermission(ctx context.Context, tx pgx.Tx, p access.Identity, id, permission string) error {
	if p == nil {
		return access.ErrNotFound
	}
	i, a, _, _ := p.Authority()
	var oi, oa, road string
	if e := tx.QueryRow(ctx, `SELECT r.owner_issuer,r.owner_subject,s.road_id::text FROM routing.resource_authorities r JOIN routing.road_sections s ON s.id=r.id WHERE r.id=$1 FOR SHARE OF r`, id).Scan(&oi, &oa, &road); e != nil {
		return access.ErrNotFound
	}
	var ok bool
	if i != oi || a != oa {
		if e := tx.QueryRow(ctx, `SELECT EXISTS(SELECT FROM routing.resource_grants WHERE resource_id=$1 AND issuer=$2 AND subject=$3 AND $4=ANY(permissions))`, id, i, a, permission).Scan(&ok); e != nil {
			return access.ErrUnavailable
		}
		if !ok {
			return access.ErrNotFound
		}
	}
	return related(ctx, tx, p, road, permission)
}
func insertMetadata(ctx context.Context, tx pgx.Tx, p access.Identity, r access.Resource, section string, rev int64, raw []byte, state string, reasons ...string) error {
	reason := ""
	if len(reasons) > 0 {
		reason = reasons[0]
	}
	i, a, _, _ := p.Authority()
	if _, e := tx.Exec(ctx, `INSERT INTO routing.metadata_revisions(record_id,revision,section_id,section_revision,canonical_document,document_sha256,lifecycle,author_issuer,author_subject,reason) VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10)`, r.ID, r.Revision, section, rev, raw, digest(raw), state, i, a, reason); e != nil {
		return access.ErrUnavailable
	}
	if _, e := tx.Exec(ctx, `UPDATE routing.metadata_records SET current_revision=$2 WHERE id=$1`, r.ID, r.Revision); e != nil {
		return access.ErrUnavailable
	}
	return nil
}

// PublishMetadata is a separate current publisher action. Historical private
// documents are never selected by enrichment, including after withdrawal.
func (s Store) PublishMetadata(ctx context.Context, p access.Identity, id, key string, expected int64, publish bool) (access.Receipt, error) {
	return s.publishMetadata(ctx, p, id, key, expected, publish, "", false)
}
func (s Store) publishMetadata(ctx context.Context, p access.Identity, id, key string, expected int64, publish bool, reason string, editor bool) (access.Receipt, error) {
	if !uuid.MatchString(id) {
		return access.Receipt{}, ErrInput
	}
	action, state := "withdraw", "withdrawn"
	if publish {
		action, state = "publish", "published"
	}
	_, k, e := command(p, "roads:metadata-"+action+":v1", key)
	if e != nil {
		return access.Receipt{}, e
	}
	var body []byte
	if reason != "" {
		body, _ = json.Marshal(reason)
	}
	var guard access.Effect
	if editor {
		guard = func(ctx context.Context, tx pgx.Tx, _ access.Resource) error {
			var sid string
			var sr int64
			if e := tx.QueryRow(ctx, `SELECT v.section_id::text,v.section_revision FROM routing.metadata_records o JOIN routing.metadata_revisions v ON (v.record_id,v.revision)=(o.id,o.current_revision) WHERE o.id=$1`, id).Scan(&sid, &sr); e != nil {
				return access.ErrNotFound
			}
			return s.currentMetadataSection(ctx, tx, p, sid, sr, "read")
		}
	}
	return s.authority.Mutate(ctx, p, access.Mutation{Key: k, Action: action, ID: id, Expected: expected, Body: body, Guard: guard}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		var sid, prior string
		var sr int64
		var raw []byte
		if e := tx.QueryRow(ctx, `SELECT v.section_id::text,v.section_revision,v.canonical_document,v.lifecycle FROM routing.metadata_records o JOIN routing.metadata_revisions v ON (v.record_id,v.revision)=(o.id,o.current_revision) WHERE o.id=$1`, id).Scan(&sid, &sr, &raw, &prior); e != nil {
			return access.ErrNotFound
		}
		if (prior == "published") == publish {
			return ErrInput
		}
		if e := sectionPermission(ctx, tx, p, sid, "read"); e != nil {
			return e
		}
		return insertMetadata(ctx, tx, p, r, sid, sr, raw, state, reason)
	})
}
