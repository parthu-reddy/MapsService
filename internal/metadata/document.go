package metadata

import (
	"bytes"
	"encoding/json"
	"io"
	"net/url"
	"regexp"
	"strings"
	"time"
)

var idPattern = regexp.MustCompile(`^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$`)
var utcPattern = regexp.MustCompile(`^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,9})?Z$`)

type Subject struct{ Kind, ID, Revision string }

// Document retains exact accepted decimal lexemes and distinct absent/null
// values. Only DecodeRecord constructs it; every returned byte slice is copied.
type Document struct {
	raw              []byte
	subject          Subject
	templateID       string
	templateRevision int64
}

func (d Document) JSON() []byte     { return bytes.Clone(d.raw) }
func (d Document) Subject() Subject { return d.subject }

func keys(m map[string]any, allowed ...string) bool {
	for k := range m {
		found := false
		for _, a := range allowed {
			if k == a {
				found = true
				break
			}
		}
		if !found {
			return false
		}
	}
	return true
}
func identifier(v any) (string, bool) { s, ok := v.(string); return s, ok && idPattern.MatchString(s) }
func subjectKind(s string) bool {
	return s == "custom_area" || s == "road_section" || s == "saved_route"
}

func DecodeRecord(r io.Reader) (Document, error) {
	m, e := decode(r)
	if e != nil {
		return Document{}, e
	}
	if !keys(m, "schema_version", "subject_kind", "subject_id", "subject_revision", "attributes", "template", "valid_from", "valid_to", "sources") || m["schema_version"] != json.Number("1") {
		return Document{}, issue(400, "MALFORMED_REQUEST")
	}
	k, ok := m["subject_kind"].(string)
	id, okID := identifier(m["subject_id"])
	rev, okRev := identifier(m["subject_revision"])
	if !ok || !subjectKind(k) || !okID || !okRev {
		return Document{}, issue(400, "MALFORMED_REQUEST")
	}
	a, ok := m["attributes"].(map[string]any)
	if !ok {
		return Document{}, issue(400, "MALFORMED_REQUEST")
	}
	if len(a) > Fields {
		return Document{}, issue(422, "TOO_COMPLEX")
	}
	if e = bounded(a, 0); e != nil {
		return Document{}, e
	}
	d := Document{subject: Subject{k, id, rev}}
	if t, exists := m["template"]; exists && t != nil {
		ref, ok := t.(map[string]any)
		if !ok || len(ref) != 2 || !keys(ref, "id", "revision") {
			return Document{}, issue(400, "MALFORMED_REQUEST")
		}
		var valid bool
		d.templateID, valid = identifier(ref["id"])
		v, ok := ref["revision"].(json.Number)
		if !valid || !ok {
			return Document{}, issue(400, "MALFORMED_REQUEST")
		}
		n, e := v.Int64()
		if e != nil || n < 1 {
			return Document{}, issue(400, "MALFORMED_REQUEST")
		}
		d.templateRevision = n
	}
	var from, to *time.Time
	for _, field := range []string{"valid_from", "valid_to"} {
		v, exists := m[field]
		if !exists || v == nil {
			continue
		}
		s, ok := v.(string)
		parsed, e := time.Parse(time.RFC3339Nano, s)
		if !ok || !utcPattern.MatchString(s) || e != nil {
			return Document{}, issue(422, "INVALID_EFFECTIVE_INTERVAL")
		}
		if field == "valid_from" {
			from = &parsed
		} else {
			to = &parsed
		}
	}
	if from != nil && to != nil && !from.Before(*to) {
		return Document{}, issue(422, "INVALID_EFFECTIVE_INTERVAL")
	}
	if v, exists := m["sources"]; exists {
		sources, ok := v.([]any)
		if !ok || len(sources) > 64 {
			return Document{}, issue(400, "MALFORMED_REQUEST")
		}
		for _, source := range sources {
			s, ok := source.(string)
			if !ok || strings.TrimSpace(s) == "" {
				return Document{}, issue(400, "MALFORMED_REQUEST")
			}
		}
	}
	d.raw, e = json.Marshal(m)
	if e != nil {
		return Document{}, issue(400, "MALFORMED_REQUEST")
	}
	if len(d.raw) > RecordBytes {
		return Document{}, issue(413, "PAYLOAD_TOO_LARGE")
	}
	return d, nil
}

// Template is a frozen field-definition snapshot, never executable JSON Schema
// supplied by an editor. Extensions require an explicit new contract version.
type Template struct{ raw []byte }

func (t Template) JSON() []byte { return bytes.Clone(t.raw) }

func DecodeTemplate(r io.Reader) (Template, error) {
	m, e := decode(r)
	if e != nil {
		return Template{}, e
	}
	name, ok := m["name"].(string)
	if !keys(m, "schema_version", "name", "fields", "additional_fields") || m["schema_version"] != json.Number("1") || !ok || strings.TrimSpace(name) == "" {
		return Template{}, issue(400, "INVALID_TEMPLATE")
	}
	if v, exists := m["additional_fields"]; exists {
		if _, ok := v.(bool); !ok {
			return Template{}, issue(400, "INVALID_TEMPLATE")
		}
	}
	fields, ok := m["fields"].(map[string]any)
	if !ok {
		return Template{}, issue(400, "INVALID_TEMPLATE")
	}
	if len(fields) > Fields {
		return Template{}, issue(422, "TOO_COMPLEX")
	}
	for key, raw := range fields {
		if len(key) > StringBytes {
			return Template{}, issue(422, "TOO_COMPLEX")
		}
		f, ok := raw.(map[string]any)
		if !ok || !keys(f, "type", "label", "required", "nullable", "unit", "values") {
			return Template{}, issue(400, "INVALID_TEMPLATE")
		}
		t, ok := f["type"].(string)
		if !ok {
			return Template{}, issue(400, "INVALID_TEMPLATE")
		}
		switch t {
		case "text", "long_text", "number", "boolean", "date", "datetime", "enum", "url", "reference", "json":
		default:
			return Template{}, issue(400, "INVALID_TEMPLATE")
		}
		for _, key := range []string{"required", "nullable"} {
			if v, exists := f[key]; exists {
				if _, ok := v.(bool); !ok {
					return Template{}, issue(400, "INVALID_TEMPLATE")
				}
			}
		}
		if v, exists := f["label"]; exists {
			if _, ok := v.(string); !ok {
				return Template{}, issue(400, "INVALID_TEMPLATE")
			}
		}
		if v, exists := f["unit"]; exists {
			unit, ok := v.(string)
			if t != "number" || !ok || strings.TrimSpace(unit) == "" {
				return Template{}, issue(400, "INVALID_TEMPLATE")
			}
		}
		values, exists := f["values"]
		if (t == "enum") != exists {
			return Template{}, issue(400, "INVALID_TEMPLATE")
		}
		if exists {
			a, ok := values.([]any)
			if !ok || len(a) == 0 || len(a) > 64 {
				return Template{}, issue(400, "INVALID_TEMPLATE")
			}
			seen := map[string]bool{}
			for _, v := range a {
				s, ok := v.(string)
				if !ok || seen[s] {
					return Template{}, issue(400, "INVALID_TEMPLATE")
				}
				seen[s] = true
			}
		}
	}
	raw, e := json.Marshal(m)
	if e != nil {
		return Template{}, issue(400, "INVALID_TEMPLATE")
	}
	if len(raw) > RecordBytes {
		return Template{}, issue(413, "PAYLOAD_TOO_LARGE")
	}
	return Template{raw}, nil
}

// Validate pins the caller's exact template revision. Templates may opt out of
// additional fields; fields are optional unless explicitly required. Explicit
// null is accepted only when nullable is true. Untemplated objects bypass this.
func (d Document) Validate(t Template) error {
	valid, e := DecodeRecord(bytes.NewReader(d.raw))
	if e != nil {
		return e
	}
	t, e = DecodeTemplate(bytes.NewReader(t.raw))
	if e != nil {
		return e
	}
	var m, tm map[string]any
	read := func(raw []byte, out *map[string]any) {
		dec := json.NewDecoder(bytes.NewReader(raw))
		dec.UseNumber()
		_ = dec.Decode(out)
	}
	read(valid.raw, &m)
	read(t.raw, &tm)
	a := m["attributes"].(map[string]any)
	fs := tm["fields"].(map[string]any)
	if tm["additional_fields"] == false {
		for k := range a {
			if _, exists := fs[k]; !exists {
				return issue(422, "TEMPLATE_MISMATCH")
			}
		}
	}
	for k, v := range fs {
		f := v.(map[string]any)
		x, exists := a[k]
		if !exists {
			if f["required"] == true {
				return issue(422, "TEMPLATE_MISMATCH")
			}
			continue
		}
		if x == nil {
			if f["nullable"] != true {
				return issue(422, "TEMPLATE_MISMATCH")
			}
			continue
		}
		ok := false
		switch f["type"] {
		case "text", "long_text", "reference":
			_, ok = x.(string)
		case "number":
			_, ok = x.(json.Number)
		case "boolean":
			_, ok = x.(bool)
		case "json":
			ok = true
		case "date":
			s, isString := x.(string)
			parsed, e := time.Parse("2006-01-02", s)
			ok = isString && e == nil && parsed.Format("2006-01-02") == s
		case "datetime":
			s, isString := x.(string)
			_, e := time.Parse(time.RFC3339Nano, s)
			ok = isString && utcPattern.MatchString(s) && e == nil
		case "url":
			s, isString := x.(string)
			u, e := url.Parse(s)
			ok = isString && e == nil && u != nil && (u.Scheme == "http" || u.Scheme == "https") && u.Hostname() != ""
		case "enum":
			for _, v := range f["values"].([]any) {
				if s, isString := x.(string); isString && s == v {
					ok = true
				}
			}
		}
		if !ok {
			return issue(422, "TEMPLATE_MISMATCH")
		}
	}
	return nil
}
