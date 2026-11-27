package areas

// Read-only editor composition. The product edge deliberately does not mount
// this handler; an authorised adapter must supply admission and current context.
import (
	"bytes"
	"compress/gzip"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"mime"
	"net/http"
	"sync"
	"time"
	"unicode/utf8"

	"mapsservice.local/maps/internal/platform/httpapi"
)

const ExportFormat = "maps-area-v1"

type EditorResult struct {
	Document      json.RawMessage  `json:"document"`
	MetadataJSON  string           `json:"metadata_json"`
	Geometry      json.RawMessage  `json:"geometry,omitempty"`
	Summary       *GeometrySummary `json:"summary,omitempty"`
	InputSHA256   string           `json:"input_sha256,omitempty"`
	PreviewSHA256 string           `json:"preview_sha256,omitempty"`
	Reason        string           `json:"reason,omitempty"`
}

// Keep arbitrary decimal metadata as canonical raw JSON. Browser binary64
// parsing is appropriate for geometry, but cannot replace PostgreSQL numeric
// values or their accepted nonzero input spelling.
func metadataFields(d json.RawMessage) string {
	var fields map[string]json.RawMessage
	_ = json.Unmarshal(d, &fields)
	delete(fields, "geometry")
	delete(fields, "name")
	raw, _ := json.Marshal(fields)
	return string(raw)
}

// DecodeImport accepts only the versioned, explicit CRS envelope. Ownership,
// visibility, grants and library component IDs are never imported authority.
func DecodeImport(r io.Reader) (Document, error) {
	raw, err := io.ReadAll(io.LimitReader(r, RequestBytes+1))
	if len(raw) > RequestBytes {
		return Document{}, issue(413, "PAYLOAD_TOO_LARGE")
	}
	if err != nil || !utf8.Valid(raw) || !validEscapes(raw) {
		return Document{}, issue(400, "MALFORMED_REQUEST")
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	d.UseNumber()
	v, err := value(d, 0)
	if err != nil {
		return Document{}, err
	}
	if _, err = d.Token(); err != io.EOF {
		return Document{}, issue(400, "MALFORMED_REQUEST")
	}
	m, ok := v.(map[string]any)
	if !ok || len(m) != 3 || m["format"] != ExportFormat {
		return Document{}, issue(400, "UNSUPPORTED_IMPORT_FORMAT")
	}
	if m["crs"] != "EPSG:4326" {
		return Document{}, issue(400, "UNSUPPORTED_CRS")
	}
	b, err := json.Marshal(m["document"])
	if err != nil {
		return Document{}, issue(400, "MALFORMED_REQUEST")
	}
	doc, err := Decode(bytes.NewReader(b))
	if err != nil {
		return Document{}, err
	}
	_, err = preflight(doc)
	return doc, err
}

func exportDocument(d Document, v Validation) json.RawMessage {
	var m map[string]json.RawMessage
	_ = json.Unmarshal(d.JSON(), &m)
	m["geometry"] = v.Geometry()
	b, _ := json.Marshal(m)
	return b
}

// RepairPreview computes a derivative; it never replaces the input or saves a
// revision. Mixed/collapsed output is refused rather than dropping line/point
// pieces with ST_CollectionExtract. A separate UI acceptance creates a draft.
func (v *Validator) RepairPreview(parent context.Context, d Document) (EditorResult, error) {
	result, _, err := v.repairPreview(parent, d)
	return result, err
}

func (v *Validator) repairPreview(parent context.Context, d Document) (EditorResult, Validation, error) {
	started := time.Now()
	input, err := preflight(d)
	if err != nil {
		return EditorResult{}, Validation{}, err
	}
	if v == nil || v.db == nil || v.slots == nil {
		return EditorResult{}, Validation{}, validationUnavailable(parent, httpapi.ValidationConfiguration, started, nil)
	}
	ctx, cancel := context.WithTimeout(parent, 2*time.Second)
	defer cancel()
	var candidate []byte
	err = func() error {
		select {
		case v.slots <- struct{}{}:
			defer func() { <-v.slots }()
		default:
			return issue(429, "VALIDATION_BUSY")
		}
		tx, e := validationTx(ctx, v.db)
		if e != nil {
			return e
		}
		defer rollbackValidation(tx)
		var kind string
		var size int
		e = tx.QueryRow(ctx, `WITH g AS (SELECT public.ST_MakeValid(public.ST_SetSRID(public.ST_GeomFromGeoJSON($1::text),4326)) g) SELECT public.GeometryType(g),public.ST_NPoints(g),public.ST_AsEWKB(g,'NDR') FROM g`, string(input.raw)).Scan(&kind, &size, &candidate)
		if e != nil || ctx.Err() != nil {
			return validationUnavailable(ctx, httpapi.GeometryRepair, started, e)
		}
		if kind != "POLYGON" && kind != "MULTIPOLYGON" {
			return geometryIssue(422, "REPAIR_UNAVAILABLE", "geometry", "Repair produced non-polygonal pieces; edit the intended shape manually")
		}
		if size > GeometryVertices {
			return geometryIssue(422, "TOO_COMPLEX", "geometry", "Repair exceeds geometry budget")
		}
		return nil
	}()
	if err != nil {
		return EditorResult{}, Validation{}, err
	}
	g, err := geometryFromEWKB(candidate)
	if err != nil {
		return EditorResult{}, Validation{}, geometryIssue(422, "REPAIR_UNAVAILABLE", "geometry", "Repair did not produce a bounded closed polygon")
	}
	var members map[string]json.RawMessage
	_ = json.Unmarshal(d.JSON(), &members)
	members["geometry"] = g
	raw, _ := json.Marshal(members)
	derivative, err := Decode(bytes.NewReader(raw))
	if err != nil {
		return EditorResult{}, Validation{}, err
	}
	validated, err := v.Validate(ctx, derivative)
	if err != nil {
		return EditorResult{}, Validation{}, err
	}
	h := sha256.Sum256(d.JSON())
	s := validated.Summary()
	document := exportDocument(d, validated)
	// Preview and persistence must bind the same canonical bytes, including
	// geometry member order, rather than equivalent JSON encodings.
	canonical, err := Decode(bytes.NewReader(document))
	if err != nil {
		return EditorResult{}, Validation{}, err
	}
	document = canonical.JSON()
	inputSHA := hex.EncodeToString(h[:])
	return EditorResult{Document: document, Geometry: validated.Geometry(), Summary: &s, InputSHA256: inputSHA, PreviewSHA256: repairPreviewHash(inputSHA, document, s), Reason: "Explicit PostGIS ST_MakeValid derivative; topology and component identities may change. Review before accepting."}, validated, nil
}

// EditorHandler performs bounded read-only imports/validation/repair. It has no
// database mutation, publication, URL import, filesystem or credential input.
func EditorHandler(v *Validator) http.Handler {
	slots := make(chan struct{}, 2)
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		// Also release early refusals and cancel a blocked body read. Closing is
		// idempotent even when cancellation races normal handler completion.
		originalBody := r.Body
		closeBody := sync.OnceFunc(func() {
			if originalBody != nil {
				_ = originalBody.Close()
			}
		})
		defer closeBody()
		stopClose := context.AfterFunc(r.Context(), closeBody)
		defer stopClose()
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("Content-Type", "application/json")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		fail := func(err error) {
			status, code := 503, "VALIDATION_UNAVAILABLE"
			var i *Issue
			var g *GeometryIssue
			if errors.As(err, &i) {
				status, code = i.Status, i.Code
			}
			if errors.As(err, &g) {
				w.WriteHeader(g.Status)
				_ = json.NewEncoder(w).Encode(g)
				return
			}
			w.WriteHeader(status)
			_ = json.NewEncoder(w).Encode(map[string]any{"code": code})
		}
		if r.URL.RawQuery != "" || r.URL.Path != "/api/v1/area-editor/import" && r.URL.Path != "/api/v1/area-editor/validate" && r.URL.Path != "/api/v1/area-editor/repair" {
			fail(issue(404, "NOT_FOUND"))
			return
		}
		if r.Method != http.MethodPost {
			w.Header().Set("Allow", "POST")
			fail(issue(405, "METHOD_NOT_ALLOWED"))
			return
		}
		media, _, err := mime.ParseMediaType(r.Header.Get("Content-Type"))
		if err != nil || media != "application/json" {
			fail(issue(415, "UNSUPPORTED_MEDIA_TYPE"))
			return
		}
		if r.ContentLength > RequestBytes {
			fail(issue(413, "PAYLOAD_TOO_LARGE"))
			return
		}
		select {
		case slots <- struct{}{}:
			defer func() { <-slots }()
		default:
			fail(issue(429, "VALIDATION_BUSY"))
			return
		}
		r.Body = http.MaxBytesReader(w, r.Body, RequestBytes)
		raw, readErr := io.ReadAll(r.Body)
		if readErr != nil {
			var overflow *http.MaxBytesError
			if errors.As(readErr, &overflow) {
				fail(issue(413, "PAYLOAD_TOO_LARGE"))
			} else {
				fail(issue(400, "MALFORMED_REQUEST"))
			}
			return
		}
		var body io.Reader = bytes.NewReader(raw)
		if encoding := r.Header.Get("Content-Encoding"); encoding == "gzip" {
			gz, e := gzip.NewReader(body)
			if e != nil {
				fail(issue(400, "MALFORMED_REQUEST"))
				return
			}
			defer gz.Close()
			body = gz
		} else if encoding != "" && encoding != "identity" {
			fail(issue(415, "UNSUPPORTED_MEDIA_TYPE"))
			return
		}
		var d Document
		if r.URL.Path == "/api/v1/area-editor/import" {
			d, err = DecodeImport(body)
		} else {
			d, err = Decode(body)
		}
		if err != nil {
			fail(err)
			return
		}
		result := EditorResult{Document: d.JSON()}
		switch r.URL.Path {
		case "/api/v1/area-editor/validate":
			validated, e := v.Validate(r.Context(), d)
			err = e
			if err == nil {
				s := validated.Summary()
				result = EditorResult{Document: exportDocument(d, validated), Geometry: validated.Geometry(), Summary: &s}
			}
		case "/api/v1/area-editor/repair":
			result, err = v.RepairPreview(r.Context(), d)
		}
		if err != nil {
			fail(err)
			return
		}
		result.MetadataJSON = metadataFields(result.Document)
		_ = json.NewEncoder(w).Encode(result)
	})
}
