package savedroutes

import (
	"bytes"
	"context"
	"encoding/json"
	"io"
	"strconv"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/digest"
)

type transferContext struct {
	PathSHA256 string `json:"path_sha256"`
	Scope      Scope  `json:"scope"`
}

func (s Store) ExportAnnotation(ctx context.Context, p access.Identity, route, id, key string) (metadata.Transfer, error) {
	if !uuid.MatchString(route) || !uuid.MatchString(id) {
		return metadata.Transfer{}, ErrInput
	}
	var out metadata.Transfer
	e := s.authority.Apply(ctx, p, "export", route, 0, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		h, e := loadHead(ctx, tx, route)
		if e != nil {
			return e
		}
		if h.State != "active" {
			return ErrArchived
		}
		path, e := readPath(ctx, tx, route, h.PathRevision)
		if e != nil {
			return e
		}
		var raw []byte
		var hash string
		if e := tx.QueryRow(ctx, `SELECT canonical_document,document_sha256 FROM routing.annotations WHERE route_id=$1 AND id=$2 ORDER BY revision DESC LIMIT 1`, route, id).Scan(&raw, &hash); e != nil {
			return access.ErrNotFound
		}
		var a Annotation
		if digest.Hex(raw) != hash || json.Unmarshal(raw, &a) != nil {
			return access.ErrUnavailable
		}
		if a.State != "active" || a.PathRevision != h.PathRevision {
			return access.ErrNotFound
		}
		d, e := metadata.DecodeRecord(bytes.NewReader(a.Record))
		if e != nil {
			return access.ErrUnavailable
		}
		_, canonical, e := annotation(path, id, route, a.Revision, a.PathRevision, a.Scope, d, a.State)
		if e != nil || !bytes.Equal(canonical, raw) {
			return access.ErrUnavailable
		}
		context, _ := json.Marshal(transferContext{path.SHA256(), a.Scope})
		out, e = metadata.NewTransfer(key, d, context)
		return e
	})
	if e != nil {
		return metadata.Transfer{}, e
	}
	return out, nil
}

func (s Store) ImportAnnotation(ctx context.Context, p access.Identity, input io.Reader, expected int64) (access.Receipt, error) {
	t, e := metadata.DecodeTransfer(input)
	if e != nil {
		return access.Receipt{}, e
	}
	sub := t.Document().Subject()
	rev, e := strconv.ParseInt(sub.Revision, 10, 64)
	if sub.Kind != "saved_route" || !uuid.MatchString(sub.ID) || e != nil || rev < 1 || strconv.FormatInt(rev, 10) != sub.Revision {
		return access.Receipt{}, ErrInput
	}
	var c transferContext
	dec := json.NewDecoder(bytes.NewReader(t.Context()))
	dec.DisallowUnknownFields()
	if dec.Decode(&c) != nil || len(c.PathSHA256) != 64 {
		return access.Receipt{}, ErrInput
	}
	return s.putAnnotation(ctx, p, sub.ID, "", "transfer-"+digest.Hex([]byte(t.SourceKey())), expected, rev, c.Scope, t.Document(), c.PathSHA256)
}
