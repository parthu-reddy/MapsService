package roads

import (
	"bytes"
	"context"
	"encoding/json"
	"github.com/jackc/pgx/v5"
	"io"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/metadata"
	"strconv"
)

// ExportMetadata exports only a current record. Both the record and its private
// section/road require current export authority. There is no cached export or
// history/ACL/approval/author export. Bytes are released only after commit.
func (s Store) ExportMetadata(ctx context.Context, p access.Identity, id, sourceKey string) (metadata.Transfer, error) {
	if !uuid.MatchString(id) {
		return metadata.Transfer{}, ErrInput
	}
	var out metadata.Transfer
	e := s.authority.Apply(ctx, p, "export", id, 0, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		var raw, binding []byte
		var sid, hash string
		var sr int64
		if e := tx.QueryRow(ctx, `SELECT v.section_id::text,v.section_revision,v.canonical_document,v.document_sha256 FROM routing.metadata_records o JOIN routing.metadata_revisions v ON (v.record_id,v.revision)=(o.id,o.current_revision) WHERE o.id=$1`, id).Scan(&sid, &sr, &raw, &hash); e != nil {
			return access.ErrNotFound
		}
		if e := sectionPermission(ctx, tx, p, sid, "export"); e != nil {
			return e
		}
		if digest(raw) != hash {
			return access.ErrUnavailable
		}
		sel, e := loadSelection(ctx, tx, sid, sr)
		if e != nil {
			return e
		}
		binding = sel.JSON()
		d, e := metadata.DecodeRecord(bytes.NewReader(raw))
		if e != nil {
			return access.ErrUnavailable
		}
		out, e = metadata.NewTransfer(sourceKey, d, json.RawMessage(binding))
		return e
	})
	if e != nil {
		return metadata.Transfer{}, e
	}
	return out, nil
}

// ImportMetadata creates one private draft using the actor-scoped source key.
// The exact installed catalog and current permitted subject must already exist.
// Imports never create subjects, approve guessed bindings or accept ownership.
func (s Store) ImportMetadata(ctx context.Context, p access.Identity, input io.Reader) (access.Receipt, error) {
	t, e := metadata.DecodeTransfer(input)
	if e != nil {
		return access.Receipt{}, e
	}
	d := t.Document()
	sub := d.Subject()
	if sub.Kind != "road_section" || !uuid.MatchString(sub.ID) {
		return access.Receipt{}, ErrInput
	}
	// Transfer context uses sorted JSON object keys. Restore the constructor's
	// canonical representation before requiring exact catalog-derived equality.
	var bd bindingDocument
	if json.Unmarshal(t.Context(), &bd) != nil {
		return access.Receipt{}, ErrInput
	}
	sel, e := s.catalog.Resolve(bd.Request)
	if e != nil {
		return access.Receipt{}, e
	}
	var want, got any
	// Sorting context object keys must preserve numeric tokens. A float64
	// comparison could equate forged coordinates with the installed catalog.
	left := json.NewDecoder(bytes.NewReader(sel.JSON()))
	left.UseNumber()
	right := json.NewDecoder(bytes.NewReader(t.Context()))
	right.UseNumber()
	if left.Decode(&want) != nil || right.Decode(&got) != nil {
		return access.Receipt{}, ErrInput
	}
	a, _ := json.Marshal(want)
	b, _ := json.Marshal(got)
	if !bytes.Equal(a, b) || sel.State() != "matched" {
		return access.Receipt{}, ErrReview
	}
	var fields struct {
		Template json.RawMessage `json:"template"`
	}
	_ = json.Unmarshal(d.JSON(), &fields)
	if len(fields.Template) > 0 && string(fields.Template) != "null" {
		return access.Receipt{}, ErrInput
	}
	id, k, e := command(p, "roads:metadata-import:v1", "import-"+digest([]byte(t.SourceKey())))
	if e != nil {
		return access.Receipt{}, e
	}
	return s.authority.Mutate(ctx, p, access.Mutation{Key: k, Action: "create", ID: id, Kind: "metadata", Body: t.JSON()}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if e := s.checkCatalog(ctx, tx); e != nil {
			return e
		}
		if e := sectionPermission(ctx, tx, p, sub.ID, "edit"); e != nil {
			return e
		}
		var current int64
		if e := tx.QueryRow(ctx, `SELECT current_revision FROM routing.road_sections WHERE id=$1`, sub.ID).Scan(&current); e != nil {
			return access.ErrNotFound
		}
		if sub.Revision != strconv.FormatInt(current, 10) {
			return ErrReview
		}
		existing, e := loadSelection(ctx, tx, sub.ID, current)
		if e != nil {
			return e
		}
		if !bytes.Equal(existing.JSON(), sel.JSON()) {
			return ErrReview
		}
		if _, e = tx.Exec(ctx, `INSERT INTO routing.metadata_records(id) VALUES($1)`, id); e != nil {
			return access.ErrUnavailable
		}
		return insertMetadata(ctx, tx, p, r, sub.ID, current, d.JSON(), "draft")
	})
}
