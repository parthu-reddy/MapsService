package roads

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"github.com/jackc/pgx/v5"
	"io"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/httpapi"
	"strconv"
	"time"
)

func roadMetadataOperation(ctx context.Context, stage httpapi.DiagnosticStage, started time.Time, err *error) {
	if errors.Is(*err, access.ErrUnavailable) || ctx.Err() != nil {
		cause := *err
		if ctx.Err() != nil {
			cause = ctx.Err()
		}
		httpapi.DependencyFailure(ctx, stage, started, cause)
	}
}

func roadMetadataFailure(ctx context.Context, stage httpapi.DiagnosticStage, started time.Time, cause error) error {
	httpapi.DependencyFailure(ctx, stage, started, cause)
	return access.ErrUnavailable
}

// ExportMetadata exports only a current record. Both the record and its private
// section/road require current export authority. There is no cached export or
// history/ACL/approval/author export. Bytes are released only after commit.
func (s Store) ExportMetadata(ctx context.Context, p access.Identity, id, sourceKey string) (result metadata.Transfer, err error) {
	defer roadMetadataOperation(ctx, httpapi.RoadMetadataExport, time.Now(), &err)
	if !uuid.MatchString(id) {
		return metadata.Transfer{}, ErrInput
	}
	var out metadata.Transfer
	e := s.authority.Apply(ctx, p, "export", id, 0, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		started := time.Now()
		var raw, binding []byte
		var sid, hash string
		var sr int64
		if e := tx.QueryRow(ctx, `SELECT v.section_id::text,v.section_revision,v.canonical_document,v.document_sha256 FROM routing.metadata_records o JOIN routing.metadata_revisions v ON (v.record_id,v.revision)=(o.id,o.current_revision) WHERE o.id=$1`, id).Scan(&sid, &sr, &raw, &hash); e != nil {
			if errors.Is(e, pgx.ErrNoRows) {
				return access.ErrNotFound
			}
			return roadMetadataFailure(ctx, httpapi.RoadMetadataRead, started, e)
		}
		if e := sectionPermission(ctx, tx, p, sid, "export"); e != nil {
			return e
		}
		if digest.Hex(raw) != hash {
			return roadMetadataFailure(ctx, httpapi.RoadMetadataIntegrity, started, access.ErrUnavailable)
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
func (s Store) ImportMetadata(ctx context.Context, p access.Identity, input io.Reader) (out access.Receipt, err error) {
	defer roadMetadataOperation(ctx, httpapi.RoadMetadataImport, time.Now(), &err)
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
	id, k, e := command(p, "roads:metadata-import:v1", "import-"+digest.Hex([]byte(t.SourceKey())))
	if e != nil {
		return access.Receipt{}, e
	}
	rev, e := strconv.ParseInt(sub.Revision, 10, 64)
	if e != nil || rev < 1 || strconv.FormatInt(rev, 10) != sub.Revision {
		return access.Receipt{}, ErrInput
	}
	guard := func(ctx context.Context, tx pgx.Tx, _ access.Resource) error {
		if e := s.currentMetadataSection(ctx, tx, p, sub.ID, rev, "edit"); e != nil {
			if errors.Is(e, access.ErrStale) {
				return ErrReview
			}
			return e
		}
		existing, e := loadSelection(ctx, tx, sub.ID, rev)
		if e != nil {
			return e
		}
		if !bytes.Equal(existing.JSON(), sel.JSON()) {
			return ErrReview
		}
		return validateRoadTemplate(ctx, tx, p, d)
	}
	return s.authority.Mutate(ctx, p, access.Mutation{Key: k, Action: "create", ID: id, Kind: "metadata", Body: t.JSON(), Guard: guard}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		started := time.Now()
		if _, e = tx.Exec(ctx, `INSERT INTO routing.metadata_records(id) VALUES($1)`, id); e != nil {
			return roadMetadataFailure(ctx, httpapi.RoadMetadataImport, started, e)
		}
		return insertMetadata(ctx, tx, p, r, sub.ID, rev, d.JSON(), "draft")
	})
}
