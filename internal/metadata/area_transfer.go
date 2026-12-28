package metadata

import (
	"bytes"
	"context"
	"encoding/json"
	"github.com/jackc/pgx/v5"
	"io"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
)

func areaTransferContext(ctx context.Context, tx pgx.Tx, sub Subject, current bool) ([]byte, error) {
	var raw []byte
	if e := tx.QueryRow(ctx, `SELECT v.geometry_summary::text FROM spatial.area_records a JOIN spatial.area_revisions v ON v.area_id=a.id AND v.revision::text=$2 WHERE a.id=$1 AND v.geometry_state='validated' AND (NOT $3 OR (a.current_revision=v.revision AND a.lifecycle='active'))`, sub.ID, sub.Revision, current).Scan(&raw); e != nil {
		return nil, access.ErrNotFound
	}
	m, e := decodeLimit(bytes.NewReader(raw), RecordBytes)
	if e != nil {
		return nil, access.ErrUnavailable
	}
	raw, e = json.Marshal(m)
	return raw, e
}

func (s SpatialStore) ExportAreaRecord(ctx context.Context, p access.Identity, id, key string) (Transfer, error) {
	if _, e := pgxUUID(id); e != nil {
		return Transfer{}, e
	}
	var out Transfer
	e := s.Authority.Apply(ctx, p, "export", id, 0, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		x, e := loadRecord(ctx, tx, id, 0)
		if e != nil {
			return e
		}
		if e = related(ctx, tx, p, x.Document.subject.ID, "area", "export"); e != nil {
			return e
		}
		context, e := areaTransferContext(ctx, tx, x.Document.subject, false)
		if e != nil {
			return e
		}
		out, e = NewTransfer(key, x.Document, json.RawMessage(context))
		return e
	})
	if e != nil {
		return Transfer{}, e
	}
	return out, nil
}

func (s SpatialStore) ImportAreaRecord(ctx context.Context, p access.Identity, input io.Reader) (access.Receipt, error) {
	t, e := DecodeTransfer(input)
	if e != nil {
		return access.Receipt{}, e
	}
	if t.Document().Subject().Kind != "custom_area" {
		return access.Receipt{}, issue(422, "WRONG_SUBJECT_DOMAIN")
	}
	return s.createAreaRecord(ctx, p, "transfer-"+digest.Hex([]byte(t.SourceKey())), t.Document(), &t)
}
