package metadata

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strings"
	"testing"
)

func record(attributes string) string {
	return `{"schema_version":1,"subject_kind":"custom_area","subject_id":"00000000-0000-4000-8000-000000000101","subject_revision":"1","attributes":` + attributes + `}`
}
func requireIssue(t *testing.T, e error, status int, code string) {
	t.Helper()
	var got *Issue
	if !errors.As(e, &got) || got.Status != status || got.Code != code {
		t.Fatalf("got %v, want %d %s", e, status, code)
	}
}
func mustRecord(t *testing.T, raw string) Document {
	t.Helper()
	d, e := DecodeRecord(strings.NewReader(raw))
	if e != nil {
		t.Fatal(e)
	}
	return d
}
func mustTemplate(t *testing.T, raw string) Template {
	t.Helper()
	d, e := DecodeTemplate(strings.NewReader(raw))
	if e != nil {
		t.Fatal(e)
	}
	return d
}

func TestFreeFormPresenceUnicodeAndAuthorityEnvelope(t *testing.T) {
	raw := record(`{"n":null,"empty":"","false":false,"zero":0,"é":1,"é":2,"ಕನ್ನಡ":"👋","decimal":0.123456789012345678901,"large_id":"9007199254740992","owner":"inert","__proto__":{"constructor":"<script>"},"speed_override":900,"url":"http://127.0.0.1/no-fetch","formula":"=1+1"}`)
	d := mustRecord(t, raw)
	again := mustRecord(t, string(d.JSON()))
	if !bytes.Equal(d.JSON(), again.JSON()) {
		t.Fatal("noncanonical reload")
	}
	for _, s := range []string{`"n":null`, `"empty":""`, `"false":false`, `"zero":0`, `"decimal":0.123456789012345678901`, `"é":1`, `"é":2`} {
		if !bytes.Contains(d.JSON(), []byte(s)) {
			t.Fatal("changed value", s)
		}
	}
	copy := d.JSON()
	copy[0] = 'x'
	if d.JSON()[0] != '{' {
		t.Fatal("mutable document")
	}
	for _, k := range []string{"owner", "acl", "revision", "routing_controls", "publication"} {
		_, e := DecodeRecord(strings.NewReader(strings.TrimSuffix(record(`{}`), "}") + `,"` + k + `":null}`))
		requireIssue(t, e, 400, "MALFORMED_REQUEST")
	}
	for _, kind := range []string{"custom_area", "road_section", "saved_route"} {
		d = mustRecord(t, strings.Replace(record(`{}`), "custom_area", kind, 1))
		if d.Subject().Kind != kind {
			t.Fatal("subject lost")
		}
	}
}

func TestDuplicateMalformedUnicodeAndExactNumericTokens(t *testing.T) {
	for _, raw := range []string{`{"x":1,"x":2}`, `{"x":1,"\u0078":2}`, `{"o":{"x":1,"x":2}}`} {
		_, e := DecodeRecord(strings.NewReader(record(raw)))
		requireIssue(t, e, 400, "DUPLICATE_KEY")
	}
	for _, v := range []string{`NaN`, `Infinity`, `-Infinity`, `"\ud800"`, `"\udc00"`, `"\u0000"`} {
		_, e := DecodeRecord(strings.NewReader(record(`{"x":` + v + `}`)))
		requireIssue(t, e, 400, "MALFORMED_REQUEST")
	}
	_, e := DecodeRecord(strings.NewReader(record(`{}`) + ` {}`))
	requireIssue(t, e, 400, "MALFORMED_REQUEST")
	_, e = DecodeRecord(bytes.NewReader(append([]byte(record(`{"x":"`)), 0xff)))
	requireIssue(t, e, 400, "MALFORMED_REQUEST")
	for _, v := range []string{"9007199254740992", "9007199254740991.1e1", "9007199254740992.0", "9.007199254740992e15", "-9007199254740992", "1e309", "-1e309", "1e-400", "1e999999999"} {
		_, e := DecodeRecord(strings.NewReader(record(`{"x":` + v + `}`)))
		requireIssue(t, e, 422, "UNSAFE_NUMBER")
	}
	for _, v := range []string{"9007199254740991", "-9007199254740991", "0.1", "0.123456789012345678901", "5e-324", "0e-999999999"} {
		mustRecord(t, record(`{"x":`+v+`}`))
	}
	_, e = DecodeRecord(strings.NewReader(strings.Replace(record(`{}`), `"schema_version":1`, `"schema_version":2`, 1)))
	requireIssue(t, e, 400, "MALFORMED_REQUEST")
}

func TestInclusiveContractBoundaries(t *testing.T) {
	// Every non-target limit remains valid, per OG01's actual boundary lesson.
	for _, n := range []int{RecordBytes - 1, RecordBytes, RecordBytes + 1} {
		attrs := map[string]string{"a": strings.Repeat("x", StringBytes), "b": strings.Repeat("x", StringBytes), "c": strings.Repeat("x", StringBytes), "d": ""}
		b, _ := json.Marshal(attrs)
		attrs["d"] = strings.Repeat("x", n-len(record(string(b))))
		b, _ = json.Marshal(attrs)
		raw := record(string(b))
		if len(raw) != n {
			t.Fatal("boundary fixture")
		}
		_, e := DecodeRecord(strings.NewReader(raw))
		if n > RecordBytes {
			requireIssue(t, e, 413, "PAYLOAD_TOO_LARGE")
		} else if e != nil {
			t.Fatal(n, e)
		}
	}
	for _, n := range []int{63, 64, 65} {
		m := map[string]int{}
		for i := 0; i < n; i++ {
			m[fmt.Sprint(i)] = 0
		}
		a, _ := json.Marshal(m)
		_, e := DecodeRecord(strings.NewReader(record(string(a))))
		if n == 65 {
			requireIssue(t, e, 422, "TOO_COMPLEX")
		} else if e != nil {
			t.Fatal(n, e)
		}
	}
	for _, n := range []int{7, 8, 9} {
		v := `0`
		for i := 0; i < n; i++ {
			v = `[` + v + `]`
		}
		_, e := DecodeRecord(strings.NewReader(record(`{"nested":` + v + `}`)))
		if n == 9 {
			requireIssue(t, e, 422, "TOO_COMPLEX")
		} else if e != nil {
			t.Fatal(n, e)
		}
	}
	for _, n := range []int{1023, 1024, 1025} {
		v := strings.Repeat("0,", n-1) + "0"
		_, e := DecodeRecord(strings.NewReader(record(`{"a":[` + v + `]}`)))
		if n == 1025 {
			requireIssue(t, e, 422, "TOO_COMPLEX")
		} else if e != nil {
			t.Fatal(n, e)
		}
	}
	for _, n := range []int{StringBytes - 1, StringBytes, StringBytes + 1} {
		for _, key := range []bool{false, true} {
			s := strings.Repeat("é", n/2) + strings.Repeat("x", n%2)
			a := map[string]string{"key": s}
			if key {
				a = map[string]string{s: "value"}
			}
			b, _ := json.Marshal(a)
			_, e := DecodeRecord(strings.NewReader(record(string(b))))
			if n > StringBytes {
				requireIssue(t, e, 422, "TOO_COMPLEX")
			} else if e != nil {
				t.Fatal(n, e)
			}
		}
	}
}

const allFields = `{"schema_version":1,"name":"Inspection","additional_fields":true,"fields":{"text":{"type":"text"},"long":{"type":"long_text"},"amount":{"type":"number","unit":"m"},"flag":{"type":"boolean","required":true},"date":{"type":"date"},"time":{"type":"datetime"},"state":{"type":"enum","values":["new","old"]},"link":{"type":"url"},"ref":{"type":"reference"},"extra":{"type":"json"},"optional":{"type":"text","nullable":true}}}`
const allValues = `{"text":"ಕನ್ನಡ","long":"<script>alert(1)</script>","amount":0.123456789012345678901,"flag":false,"date":"2024-02-29","time":"2026-10-21T00:00:00.123Z","state":"old","link":"http://127.0.0.1/no-fetch","ref":"external:unsourced","extra":{"n":[null,false,0]},"optional":null,"unknown":0}`

func TestOptionalTypedTemplatesAndNoCoercion(t *testing.T) {
	tmpl := mustTemplate(t, allFields)
	d := mustRecord(t, record(allValues))
	if e := d.Validate(tmpl); e != nil {
		t.Fatal(e)
	}
	for _, attrs := range []string{`{}`, `{"flag":null}`, `{"flag":0}`, `{"flag":"false"}`, `{"flag":false,"amount":"0"}`, `{"flag":false,"date":"2023-02-29"}`, `{"flag":false,"time":"2026-10-21T00:00:00"}`, `{"flag":false,"state":"bad"}`, `{"flag":false,"link":"javascript:alert(1)"}`, `{"flag":false,"ref":1}`} {
		e := mustRecord(t, record(attrs)).Validate(tmpl)
		requireIssue(t, e, 422, "TEMPLATE_MISMATCH")
	}
	for _, attrs := range []string{`{"flag":false}`, `{"flag":false,"amount":0}`, `{"flag":false,"extra":null,"optional":null}`} {
		// json null also follows nullable; no special bypass for arbitrary JSON.
		e := mustRecord(t, record(attrs)).Validate(tmpl)
		if strings.Contains(attrs, `"extra":null`) {
			requireIssue(t, e, 422, "TEMPLATE_MISMATCH")
		} else if e != nil {
			t.Fatal(e)
		}
	}
	closed := mustTemplate(t, strings.Replace(allFields, `"additional_fields":true`, `"additional_fields":false`, 1))
	requireIssue(t, d.Validate(closed), 422, "TEMPLATE_MISMATCH")
	for _, raw := range []string{`{"schema_version":1,"name":"X","fields":{"a":{"type":"executable"}}}`, `{"schema_version":1,"name":"X","fields":{"a":{"type":"text","unit":"m"}}}`, `{"schema_version":1,"name":"X","fields":{"a":{"type":"enum","values":["x","x"]}}}`, `{"schema_version":1,"name":"X","fields":{"a":{"type":"text","required":null}}}`, `{"schema_version":1,"name":"X","fields":{},"owner":"A"}`} {
		_, e := DecodeTemplate(strings.NewReader(raw))
		requireIssue(t, e, 400, "INVALID_TEMPLATE")
	}
	if e := d.Validate(Template{}); e == nil {
		t.Fatal("zero template")
	}
	copy := tmpl.JSON()
	copy[0] = 'x'
	if tmpl.JSON()[0] != '{' {
		t.Fatal("mutable template")
	}
}

func TestEffectiveIntervalsAndTemplateReferences(t *testing.T) {
	base := strings.TrimSuffix(record(`{}`), "}")
	for _, suffix := range []string{`,"valid_from":"2026-10-21T00:00:00Z","valid_to":"2026-10-21T00:00:01Z"}`, `,"valid_from":null,"valid_to":null}`, `,"template":null}`, `,"template":{"id":"template-1","revision":1}}`} {
		mustRecord(t, base+suffix)
	}
	for _, suffix := range []string{`,"valid_from":"2026-10-21T00:00:00Z","valid_to":"2026-10-21T00:00:00Z"}`, `,"valid_from":"2026-10-22T00:00:00Z","valid_to":"2026-10-21T00:00:00Z"}`, `,"valid_from":"2026-02-30T00:00:00Z"}`, `,"valid_from":"2026-10-21T00:00:00"}`, `,"valid_from":"2026-10-21T00:00:00+05:30"}`} {
		_, e := DecodeRecord(strings.NewReader(base + suffix))
		requireIssue(t, e, 422, "INVALID_EFFECTIVE_INTERVAL")
	}
	for _, suffix := range []string{`,"template":{}}`, `,"template":{"id":"a","revision":0}}`, `,"sources":null}`, `,"sources":[null]}`, `,"subject_revision":null}`} {
		_, e := DecodeRecord(strings.NewReader(base + suffix))
		if e == nil {
			t.Fatal("invalid envelope admitted", suffix)
		}
	}
}

func TestAdoptedMetadataLimits(t *testing.T) {
	raw, e := os.ReadFile("../../config/contracts/limits.v1.json")
	if e != nil {
		t.Fatal(e)
	}
	var policy struct {
		Limits map[string]int `json:"limits"`
	}
	if e = json.Unmarshal(raw, &policy); e != nil {
		t.Fatal(e)
	}
	for key, want := range map[string]int{"metadata_record_bytes": RecordBytes, "metadata_top_level_fields": Fields, "metadata_nesting_depth": Depth, "metadata_string_utf8_bytes": StringBytes, "metadata_array_items": ArrayItems} {
		if policy.Limits[key] != want {
			t.Fatal("adopted limit drift", key)
		}
	}
}

func TestMetadataSchemaObservations(t *testing.T) {
	path := os.Getenv("MAPS_METADATA_OBSERVATIONS")
	if path == "" {
		t.Skip("schema observation output is enabled by the owned harness")
	}
	f, e := os.Create(path)
	if e != nil {
		t.Fatal(e)
	}
	defer f.Close()
	enc := json.NewEncoder(f)
	write := func(kind string, valid bool, raw []byte) {
		t.Helper()
		if e := enc.Encode(map[string]any{"kind": kind, "valid": valid, "document": json.RawMessage(raw)}); e != nil {
			t.Fatal(e)
		}
	}
	for _, attrs := range []string{`{}`, allValues, `{"null":null,"false":false,"zero":0,"é":1,"é":2}`} {
		write("record", true, mustRecord(t, record(attrs)).JSON())
	}
	for _, raw := range []string{allFields, `{"schema_version":1,"name":"Empty optional template","fields":{}}`} {
		write("template", true, mustTemplate(t, raw).JSON())
	}
	for _, raw := range []string{strings.Replace(record(`{}`), `"subject_kind":"custom_area"`, `"subject_kind":"unknown"`, 1), strings.TrimSuffix(record(`{}`), "}") + `,"owner":"forged"}`, strings.Replace(record(`{}`), `"attributes":{}`, `"attributes":null`, 1)} {
		write("record", false, []byte(raw))
	}
	for _, raw := range []string{`{"schema_version":1,"name":"X","fields":{"x":{"type":"execute"}}}`, `{"schema_version":1,"name":"X","fields":{"x":{"type":"boolean","unit":"m"}}}`} {
		write("template", false, []byte(raw))
	}
}
