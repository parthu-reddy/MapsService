package roads

import (
	"bytes"
	"context"
	"encoding/json"
	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/httpapi"
	"strconv"
	"time"
)

// PutMetadata creates or explicitly replaces a complete private descriptive
// record. Edits withdraw publication. Optional templates resolve only through
// routing's current authority and immutable definition registry.
func (s Store) PutMetadata(ctx context.Context, p access.Identity, id, key string, expected int64, d metadata.Document) (access.Receipt, error) {
	return s.putMetadata(ctx, p, id, key, expected, d, "", false)
}
func (s Store) putMetadata(ctx context.Context, p access.Identity, id, key string, expected int64, d metadata.Document, reason string, editor bool) (out access.Receipt, err error) {
	d, e := metadata.DecodeRecord(bytes.NewReader(d.JSON()))
	if e != nil {
		return access.Receipt{}, e
	}
	sub := d.Subject()
	rev, e := strconv.ParseInt(sub.Revision, 10, 64)
	if sub.Kind != "road_section" || !uuid.MatchString(sub.ID) || e != nil || rev < 1 || strconv.FormatInt(rev, 10) != sub.Revision {
		return access.Receipt{}, ErrInput
	}
	templateID, _ := roadTemplateRef(d)
	if templateID != "" {
		defer templateOperation(ctx, time.Now(), &err)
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
	if editor || templateID != "" {
		guard = func(ctx context.Context, tx pgx.Tx, _ access.Resource) error {
			if editor {
				if e := s.currentMetadataSection(ctx, tx, p, sub.ID, rev, "edit"); e != nil {
					return e
				}
			} else if e := sectionPermission(ctx, tx, p, sub.ID, "edit"); e != nil {
				return e
			}
			return validateRoadTemplate(ctx, tx, p, d)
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
	started := time.Now()
	reason := ""
	if len(reasons) > 0 {
		reason = reasons[0]
	}
	i, a, _, _ := p.Authority()
	d, e := metadata.DecodeRecord(bytes.NewReader(raw))
	if e != nil {
		return e
	}
	var templateID, templateRevision any
	if id, rev := roadTemplateRef(d); id != "" {
		templateID, templateRevision = id, rev
	}
	if _, e := tx.Exec(ctx, `INSERT INTO routing.metadata_revisions(record_id,revision,section_id,section_revision,canonical_document,document_sha256,lifecycle,author_issuer,author_subject,reason,template_id,template_revision) VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12)`, r.ID, r.Revision, section, rev, raw, digest.Hex(raw), state, i, a, reason, templateID, templateRevision); e != nil {
		return roadMetadataFailure(ctx, httpapi.RoutingTemplateInsert, started, e)
	}
	if _, e := tx.Exec(ctx, `UPDATE routing.metadata_records SET current_revision=$2 WHERE id=$1`, r.ID, r.Revision); e != nil {
		return roadMetadataFailure(ctx, httpapi.RoutingTemplateHead, started, e)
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
	action := "withdraw"
	if publish {
		action = "publish"
	}
	_, k, e := command(p, "roads:metadata-"+action+":v1", key)
	if e != nil {
		return access.Receipt{}, e
	}
	return s.keyedPublication(ctx, p, id, k, expected, publish, reason, editor)
}

// ReplayWithdraw re-applies a journaled road-metadata withdrawal after a
// database restore with its original internal key and body. The journaled
// actor's withdrawal reduces exposure, so the editor section guard is not
// re-run; the publisher authority check inside the mutation still is.
func (s Store) ReplayWithdraw(ctx context.Context, p access.Identity, c access.Mutation) (access.Receipt, error) {
	var reason string
	if c.Action != "withdraw" || !uuid.MatchString(c.ID) || len(c.Body) > 0 && (json.Unmarshal(c.Body, &reason) != nil || reason == "") {
		return access.Receipt{}, access.ErrDenied
	}
	return s.keyedPublication(ctx, p, c.ID, c.Key, c.Expected, false, reason, false)
}

func (s Store) keyedPublication(ctx context.Context, p access.Identity, id, k string, expected int64, publish bool, reason string, editor bool) (access.Receipt, error) {
	action, state := "withdraw", "withdrawn"
	if publish {
		action, state = "publish", "published"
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
