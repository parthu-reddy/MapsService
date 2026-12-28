package areas

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"strconv"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/httpapi"
)

// Repository is an unmounted domain composition. Validator is mandatory for
// saves; callers cannot supply a previous validation result as authority.
// All methods require the existing trusted identity interface, and buffer
// results until current authority and transaction commit have succeeded.
type Repository struct {
	requireReadableMutation bool
	Authority               access.Store
	Validator               *Validator
	// RecordPublication opens the route that publishes a note to everybody. Closed unless the operator sets it.
	RecordPublication bool
}

type RevisionInfo struct {
	ID             string           `json:"id"`
	Revision       int64            `json:"revision"`
	Lifecycle      string           `json:"lifecycle"`
	Operation      string           `json:"operation"`
	DocumentSHA256 string           `json:"document_sha256"`
	Summary        *GeometrySummary `json:"summary,omitempty"`
}
type Snapshot struct {
	RevisionInfo
	Document json.RawMessage   `json:"document"`
	Repair   *RepairProvenance `json:"repair,omitempty"`
}
type AreaPage struct {
	Items     []RevisionInfo `json:"items"`
	NextAfter string         `json:"next_after,omitempty"`
}
type HistoryPage struct {
	Items      []RevisionInfo `json:"items"`
	NextBefore int64          `json:"next_before,omitempty"`
}

func (r RevisionInfo) ETag() string { return fmt.Sprintf(`"area:%s:%d"`, r.ID, r.Revision) }

// ParseETag accepts exactly one strong resource-bound revision, no wildcard,
// weak tag, cross-resource tag or list. Empty means required precondition.
func ParseETag(id, tag string) (int64, error) {
	if tag == "" {
		return 0, issue(428, "PRECONDITION_REQUIRED")
	}
	prefix := `"area:` + id + ":"
	if !coverageUUID.MatchString(id) || !strings.HasPrefix(tag, prefix) || !strings.HasSuffix(tag, `"`) {
		return 0, issue(400, "MALFORMED_REQUEST")
	}
	n := strings.TrimSuffix(strings.TrimPrefix(tag, prefix), `"`)
	v, err := strconv.ParseInt(n, 10, 64)
	if err != nil || v < 1 || strconv.FormatInt(v, 10) != n {
		return 0, issue(400, "MALFORMED_REQUEST")
	}
	return v, nil
}

func revisionError(err error) error {
	switch {
	case errors.Is(err, access.ErrPreconditionRequired):
		return issue(428, "PRECONDITION_REQUIRED")
	case errors.Is(err, access.ErrStale):
		return issue(412, "STALE_REVISION")
	case errors.Is(err, access.ErrIdempotencyConflict):
		return issue(409, "IDEMPOTENCY_CONFLICT")
	default:
		return err
	}
}
func operationKey(operation, key string) (string, error) {
	if !keyPattern.MatchString(key) {
		return "", issue(400, "MALFORMED_REQUEST")
	}
	h := sha256.Sum256([]byte("area:" + operation + ":v1\x00" + key))
	return hex.EncodeToString(h[:]), nil
}
func areaID(p access.Identity, operation, key string) (string, error) {
	if p == nil {
		return "", access.ErrUnauthenticated
	}
	i, s, _, _ := p.Authority()
	raw, _ := json.Marshal([]string{i, s, "area:" + operation + ":v1", key})
	h := sha256.Sum256(raw)
	h[6] = (h[6] & 15) | 0x80
	h[8] = (h[8] & 63) | 0x80
	return fmt.Sprintf("%x-%x-%x-%x-%x", h[:4], h[4:6], h[6:8], h[8:10], h[10:16]), nil
}

// Create/Replace take a complete document: omitted optional members and omitted
// attribute keys are explicitly removed. No JSON merge-patch null coercion.
// Idempotency hashes Decode's sorted-key input, preserving numeric lexemes;
// geometric equivalence alone does not imply identical operation input.
func (s Repository) Create(ctx context.Context, p access.Identity, key string, d Document) (access.Receipt, error) {
	id, e := areaID(p, "create", key)
	if e != nil {
		return access.Receipt{}, e
	}
	return s.save(ctx, p, "create", id, 0, key, d)
}
func (s Repository) Replace(ctx context.Context, p access.Identity, id string, expected int64, key string, d Document) (access.Receipt, error) {
	return s.save(ctx, p, "replace", id, expected, key, d)
}
func (s Repository) save(parent context.Context, p access.Identity, operation, id string, expected int64, key string, d Document) (access.Receipt, error) {
	return s.savePrepared(parent, p, operation, id, expected, key, d, nil)
}

func (s Repository) savePrepared(parent context.Context, p access.Identity, operation, id string, expected int64, key string, d Document, repairMatch *string) (access.Receipt, error) {
	if !coverageUUID.MatchString(id) {
		return access.Receipt{}, issue(400, "MALFORMED_REQUEST")
	}
	keyOperation := operation
	if repairMatch != nil {
		keyOperation += "_repair"
	}
	k, e := operationKey(keyOperation, key)
	if e != nil {
		return access.Receipt{}, e
	}
	input, e := Decode(bytes.NewReader(d.raw))
	if e != nil {
		return access.Receipt{}, e
	}
	ctx, cancel := context.WithTimeout(parent, 5*time.Second)
	defer cancel()
	action := "edit"
	if operation == "create" {
		action = "create"
	}
	requestBody := input.raw
	if repairMatch != nil {
		requestBody, _ = json.Marshal(struct{ Input, Preview string }{digest.Hex(input.raw), *repairMatch})
	}
	receipt, e := s.Authority.Mutate(ctx, p, access.Mutation{Key: k, Action: action, ID: id, Kind: "area", Expected: expected, Body: requestBody, RequirePrivateRead: s.requireReadableMutation}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if r.Kind != "area" {
			return access.ErrNotFound
		}
		if operation == "create" {
			if _, e := tx.Exec(ctx, `INSERT INTO spatial.area_records(id) VALUES($1)`, id); e != nil {
				return access.ErrUnavailable
			}
		} else {
			var lifecycle string
			if e := tx.QueryRow(ctx, `SELECT lifecycle FROM spatial.area_records WHERE id=$1`, id).Scan(&lifecycle); e != nil {
				return access.ErrUnavailable
			}
			if lifecycle == "archived" {
				return issue(409, "AREA_ARCHIVED")
			}
		}
		// An edit never implicitly republishes a new complete document.
		if r.Publication == "published" {
			if _, err := tx.Exec(ctx, `UPDATE spatial.resource_authorities SET visibility='private',publication='draft' WHERE id=$1`, id); err != nil {
				return access.ErrUnavailable
			}
		}
		var v Validation
		var consent *RepairProvenance
		if repairMatch != nil {
			preview, validated, err := s.Validator.repairPreview(ctx, input)
			if err != nil {
				return err
			}
			if preview.PreviewSHA256 != *repairMatch {
				return issue(409, "REPAIR_PREVIEW_CHANGED")
			}
			consent = &RepairProvenance{Revision: r.Revision, InputSHA256: preview.InputSHA256, PreviewSHA256: preview.PreviewSHA256, Algorithm: RepairAlgorithm, Reason: RepairReason}
			input, err = Decode(bytes.NewReader(preview.Document))
			if err != nil {
				return err
			}
			v = validated
		} else {
			var err error
			v, err = s.Validator.Validate(ctx, input)
			if err != nil {
				return err
			}
		}
		var fields map[string]json.RawMessage
		if json.Unmarshal(input.raw, &fields) != nil {
			return access.ErrUnavailable
		}
		fields["geometry"] = v.Geometry()
		canonical, _ := json.Marshal(fields)
		doc, e := Decode(bytes.NewReader(canonical))
		if e != nil {
			return e
		}
		summary, _ := json.Marshal(v.Summary())
		hash := sha256.Sum256(doc.raw)
		i, subject, _, _ := p.Authority()
		_, e = tx.Exec(ctx, `INSERT INTO spatial.area_revisions(area_id,revision,document,document_sha256,geometry_state,author_issuer,author_subject,canonical,canonical_document,geometry_summary,lifecycle,operation)
		 VALUES($1,$2,$3::jsonb,$4,'validated',$5,$6,public.ST_GeomFromEWKB($7),$8,$9::jsonb,'active',$10)`, id, r.Revision, string(doc.raw), hex.EncodeToString(hash[:]), i, subject, v.EWKB(), doc.raw, string(summary), operation)
		if e != nil {
			return access.ErrUnavailable
		}
		if consent != nil {
			consentStarted := time.Now()
			if _, e = tx.Exec(ctx, `INSERT INTO spatial.area_repair_consents(area_id,revision,input_sha256,preview_sha256,reason_code) VALUES($1,$2,$3,$4,'explicit_topology_repair')`, id, r.Revision, consent.InputSHA256, consent.PreviewSHA256); e != nil {
				httpapi.DependencyFailure(ctx, httpapi.AreaRepairConsentWrite, consentStarted, e)
				return access.ErrUnavailable
			}
		}
		_, e = tx.Exec(ctx, `UPDATE spatial.area_records SET current_revision=$2,lifecycle='active' WHERE id=$1`, id, r.Revision)
		if e != nil {
			return access.ErrUnavailable
		}
		return nil
	})
	return receipt, revisionError(e)
}

// Archive is the reversible delete operation. Restore appends the retained
// canonical shape/context unchanged; it is never an implicit revalidation
// against a new coverage release. Replacing later uses the current validator.
func (s Repository) Archive(ctx context.Context, p access.Identity, id string, expected int64, key string) (access.Receipt, error) {
	return s.lifecycle(ctx, p, id, expected, key, "archive")
}
func (s Repository) Restore(ctx context.Context, p access.Identity, id string, expected int64, key string) (access.Receipt, error) {
	return s.lifecycle(ctx, p, id, expected, key, "restore")
}
func (s Repository) lifecycle(parent context.Context, p access.Identity, id string, expected int64, key, operation string) (access.Receipt, error) {
	if !coverageUUID.MatchString(id) {
		return access.Receipt{}, issue(400, "MALFORMED_REQUEST")
	}
	k, e := operationKey(operation, key)
	if e != nil {
		return access.Receipt{}, e
	}
	ctx, cancel := context.WithTimeout(parent, 5*time.Second)
	defer cancel()
	receipt, e := s.Authority.Mutate(ctx, p, access.Mutation{Key: k, Action: "edit", ID: id, Kind: "area", Expected: expected, Body: []byte(operation), RequirePrivateRead: s.requireReadableMutation}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if r.Kind != "area" {
			return access.ErrNotFound
		}
		var prior int64
		var state, geometryState string
		if e := tx.QueryRow(ctx, `SELECT a.current_revision,a.lifecycle,v.geometry_state FROM spatial.area_records a JOIN spatial.area_revisions v ON (v.area_id,v.revision)=(a.id,a.current_revision) WHERE a.id=$1`, id).Scan(&prior, &state, &geometryState); e != nil {
			return access.ErrUnavailable
		}
		if operation == "archive" {
			if state == "archived" {
				return issue(409, "AREA_ARCHIVED")
			}
			state = "archived"
		} else {
			if state != "archived" {
				return issue(409, "AREA_NOT_ARCHIVED")
			}
			state = "draft"
			if geometryState == "validated" {
				state = "active"
			}
		}
		// Archive/restore retain history but require a fresh publication review.
		if _, err := tx.Exec(ctx, `UPDATE spatial.resource_authorities SET visibility='private',publication='draft' WHERE id=$1`, id); err != nil {
			return access.ErrUnavailable
		}
		i, subject, _, _ := p.Authority()
		_, e := tx.Exec(ctx, `INSERT INTO spatial.area_revisions(area_id,revision,document,document_sha256,geometry_state,author_issuer,author_subject,canonical,canonical_document,geometry_summary,lifecycle,operation)
		 SELECT area_id,$3,document,document_sha256,geometry_state,$4,$5,canonical,canonical_document,geometry_summary,$6,$7 FROM spatial.area_revisions WHERE area_id=$1 AND revision=$2`, id, prior, r.Revision, i, subject, state, operation)
		if e != nil {
			return access.ErrUnavailable
		}
		_, e = tx.Exec(ctx, `UPDATE spatial.area_records SET current_revision=$2,lifecycle=$3 WHERE id=$1`, id, r.Revision, state)
		if e != nil {
			return access.ErrUnavailable
		}
		return nil
	})
	return receipt, revisionError(e)
}

func loadSnapshot(ctx context.Context, tx pgx.Tx, id string, revision int64) (Snapshot, error) {
	var result Snapshot
	var summary, document []byte
	var inputSHA, previewSHA, reason *string
	e := tx.QueryRow(ctx, `SELECT v.area_id::text,v.revision,v.lifecycle,v.operation,v.document_sha256,v.geometry_summary,coalesce(v.canonical_document,convert_to(v.document::text,'UTF8')),p.input_sha256,p.preview_sha256,p.reason_code FROM spatial.area_revisions v LEFT JOIN spatial.area_repair_consents p ON (p.area_id,p.revision)=(v.area_id,v.revision) WHERE v.area_id=$1 AND v.revision=$2`, id, revision).Scan(&result.ID, &result.Revision, &result.Lifecycle, &result.Operation, &result.DocumentSHA256, &summary, &document, &inputSHA, &previewSHA, &reason)
	if errors.Is(e, pgx.ErrNoRows) {
		return Snapshot{}, access.ErrNotFound
	}
	if e != nil {
		return Snapshot{}, access.ErrUnavailable
	}
	if len(summary) > 0 {
		result.Summary = &GeometrySummary{}
		if json.Unmarshal(summary, result.Summary) != nil {
			return Snapshot{}, access.ErrUnavailable
		}
	}
	// Original W01 JSONB drafts did not retain number spelling. Rebuild only
	// their retrieval; validated canonical_document bytes are returned exactly.
	if result.Summary == nil {
		d, e := Decode(bytes.NewReader(document))
		if e != nil {
			return Snapshot{}, access.ErrUnavailable
		}
		document = d.raw
	}
	if inputSHA != nil {
		if previewSHA == nil || reason == nil || *reason != "explicit_topology_repair" || !repairHashPattern.MatchString(*inputSHA) || !repairHashPattern.MatchString(*previewSHA) {
			return Snapshot{}, access.ErrUnavailable
		}
		result.Repair = &RepairProvenance{Revision: result.Revision, InputSHA256: *inputSHA, PreviewSHA256: *previewSHA, Algorithm: RepairAlgorithm, Reason: RepairReason}
	}
	result.Document = bytes.Clone(document)
	return result, nil
}
func (s Repository) get(parent context.Context, p access.Identity, id string, revision int64, action string) (Snapshot, error) {
	if !coverageUUID.MatchString(id) || revision < 0 {
		return Snapshot{}, issue(400, "MALFORMED_REQUEST")
	}
	ctx, cancel := context.WithTimeout(parent, 5*time.Second)
	defer cancel()
	var result Snapshot
	e := s.Authority.Apply(ctx, p, action, id, 0, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if r.Kind != "area" {
			return access.ErrNotFound
		}
		if revision == 0 {
			revision = r.Revision
		}
		var e error
		result, e = loadSnapshot(ctx, tx, id, revision)
		return e
	})
	if e != nil {
		return Snapshot{}, e
	}
	return result, nil
}
func (s Repository) Get(ctx context.Context, p access.Identity, id string) (Snapshot, error) {
	return s.get(ctx, p, id, 0, "read")
}
func (s Repository) GetRevision(ctx context.Context, p access.Identity, id string, revision int64) (Snapshot, error) {
	if revision < 1 {
		return Snapshot{}, issue(400, "MALFORMED_REQUEST")
	}
	return s.get(ctx, p, id, revision, "history")
}
func (s Repository) Export(ctx context.Context, p access.Identity, id string) ([]byte, error) {
	raw, _, err := s.ExportDocument(ctx, p, id)
	return raw, err
}

// ExportDocument binds the canonical bytes and ETag under one current export
// authority check. A second read could observe a different revision or grant.
func (s Repository) ExportDocument(ctx context.Context, p access.Identity, id string) ([]byte, string, error) {
	x, e := s.get(ctx, p, id, 0, "export")
	if e != nil {
		return nil, "", e
	}
	// Document is already canonical validated JSON. Preserve its exact number
	// and string tokens instead of decoding or re-encoding the saved content.
	raw, err := marshalExport(x)
	return raw, x.ETag(), err
}

func marshalExport(snapshot Snapshot) ([]byte, error) {
	raw := append([]byte(`{"format":"`+ExportFormat+`","crs":"EPSG:4326","document":`), snapshot.Document...)
	raw = append(raw, '}')
	if !json.Valid(raw) {
		return nil, access.ErrUnavailable
	}
	return raw, nil
}
func (s Repository) History(parent context.Context, p access.Identity, id string, before int64, limit int) (HistoryPage, error) {
	if !coverageUUID.MatchString(id) || before < 0 || limit < 1 || limit > 50 {
		return HistoryPage{}, issue(400, "MALFORMED_REQUEST")
	}
	ctx, cancel := context.WithTimeout(parent, 5*time.Second)
	defer cancel()
	var result HistoryPage
	err := s.Authority.Apply(ctx, p, "history", id, 0, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if r.Kind != "area" {
			return access.ErrNotFound
		}
		var err error
		result, err = loadHistory(ctx, tx, id, before, limit)
		return err
	})
	if err != nil {
		return HistoryPage{}, err
	}
	return result, nil
}

func loadHistory(ctx context.Context, tx pgx.Tx, id string, before int64, limit int) (HistoryPage, error) {
	result := HistoryPage{Items: []RevisionInfo{}}
	rows, e := tx.Query(ctx, `SELECT area_id::text,revision,lifecycle,operation,document_sha256,geometry_summary FROM spatial.area_revisions WHERE area_id=$1 AND ($2::bigint=0 OR revision<$2) ORDER BY revision DESC LIMIT $3`, id, before, limit)
	if e != nil {
		return HistoryPage{}, access.ErrUnavailable
	}
	defer rows.Close()
	for rows.Next() {
		var item RevisionInfo
		var summary []byte
		if rows.Scan(&item.ID, &item.Revision, &item.Lifecycle, &item.Operation, &item.DocumentSHA256, &summary) != nil {
			return HistoryPage{}, access.ErrUnavailable
		}
		if len(summary) > 0 {
			item.Summary = &GeometrySummary{}
			if json.Unmarshal(summary, item.Summary) != nil {
				return HistoryPage{}, access.ErrUnavailable
			}
		}
		result.Items = append(result.Items, item)
	}
	if rows.Err() != nil {
		return HistoryPage{}, access.ErrUnavailable
	}
	if len(result.Items) == limit {
		result.NextBefore = result.Items[len(result.Items)-1].Revision
	}
	return result, nil
}

func (s Repository) List(ctx context.Context, p access.Identity, after string, limit int) (AreaPage, error) {
	return s.page(ctx, p, after, limit, nil)
}
func (s Repository) AtPoint(ctx context.Context, p access.Identity, lon, lat float64, after string, limit int) (AreaPage, error) {
	if math.IsNaN(lon) || math.IsNaN(lat) || math.IsInf(lon, 0) || math.IsInf(lat, 0) || math.Abs(lon) > 180 || math.Abs(lat) > 90 {
		return AreaPage{}, issue(400, "MALFORMED_REQUEST")
	}
	return s.page(ctx, p, after, limit, &[2]float64{lon, lat})
}
func (s Repository) page(parent context.Context, p access.Identity, after string, limit int, point *[2]float64) (AreaPage, error) {
	if after != "" && !coverageUUID.MatchString(after) || limit < 1 || limit > 50 {
		return AreaPage{}, issue(400, "MALFORMED_REQUEST")
	}
	ctx, cancel := context.WithTimeout(parent, 5*time.Second)
	defer cancel()
	predicate := `r.kind='area' AND EXISTS(SELECT FROM spatial.area_records a JOIN spatial.area_revisions v ON (v.area_id,v.revision)=(a.id,a.current_revision) WHERE a.id=r.id AND a.lifecycle='active' AND v.geometry_state='validated'`
	var args []any
	if point != nil {
		predicate += ` AND public.ST_Covers(v.canonical,public.ST_SetSRID(public.ST_MakePoint($6,$7),4326))`
		args = []any{point[0], point[1]}
	}
	predicate += `)`
	result := AreaPage{Items: []RevisionInfo{}}
	e := s.Authority.PageWhere(ctx, p, after, limit, predicate, args, func(ctx context.Context, tx pgx.Tx, resources []access.Resource) error {
		for _, r := range resources {
			// A lifecycle/head write may have won the candidate row lock; recheck
			// after locking, never return an archived or moved stale candidate.
			var matches bool
			query := `SELECT EXISTS(SELECT FROM spatial.area_records a JOIN spatial.area_revisions v ON (v.area_id,v.revision)=(a.id,a.current_revision) WHERE a.id=$1 AND a.lifecycle='active' AND v.geometry_state='validated'`
			params := []any{r.ID}
			if point != nil {
				query += ` AND public.ST_Covers(v.canonical,public.ST_SetSRID(public.ST_MakePoint($2,$3),4326))`
				params = append(params, point[0], point[1])
			}
			query += `)`
			if tx.QueryRow(ctx, query, params...).Scan(&matches) != nil || !matches {
				return access.ErrUnavailable
			}
			// Bounded summaries avoid loading up to 50 ten-megabyte documents.
			var item RevisionInfo
			var summary []byte
			if tx.QueryRow(ctx, `SELECT area_id::text,revision,lifecycle,operation,document_sha256,geometry_summary FROM spatial.area_revisions WHERE area_id=$1 AND revision=$2`, r.ID, r.Revision).Scan(&item.ID, &item.Revision, &item.Lifecycle, &item.Operation, &item.DocumentSHA256, &summary) != nil {
				return access.ErrUnavailable
			}
			item.Summary = &GeometrySummary{}
			if json.Unmarshal(summary, item.Summary) != nil {
				return access.ErrUnavailable
			}
			result.Items = append(result.Items, item)
		}
		return nil
	})
	if e != nil {
		return AreaPage{}, e
	}
	if len(result.Items) == limit {
		result.NextAfter = result.Items[len(result.Items)-1].ID
	}
	return result, nil
}
