package areas

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strings"
	"testing"
)

const shape = `{"type":"Polygon","coordinates":[[[1,1],[2,1],[2,2],[1,1]]]}`

func request(attributes string) string {
	return `{"name":"ಬೆಂಗಳೂರು é 👋","address":{"formatted":"12, 市場","postal_code":"000001","country_iso":"IN"},"attributes":` + attributes + `,"geometry":` + shape + `}`
}
func expect(t *testing.T, raw string, status int, code string) {
	t.Helper()
	_, err := Decode(strings.NewReader(raw))
	if status == 0 {
		if err != nil {
			t.Fatal(err)
		}
		return
	}
	var p *Issue
	if !errors.As(err, &p) || p.Status != status || p.Code != code {
		t.Fatalf("want %d %s, got %v", status, code, err)
	}
}

func TestTypedAreaDocument(t *testing.T) {
	attrs := `{"null":null,"empty":"","false":false,"zero":0,"date":"2026-10-21","array":[1,true,null],"__proto__":{"constructor":"<script>alert(1)</script>"},"url":"http://127.0.0.1/never-fetch","formula":"=SUM(A1:A2)","ಕನ್ನಡ":"é 👋"}`
	d, err := Decode(strings.NewReader(request(attrs)))
	if err != nil {
		t.Fatal(err)
	}
	var v map[string]json.RawMessage
	if json.Unmarshal(d.JSON(), &v) != nil {
		t.Fatal("canonical JSON")
	}
	var a map[string]json.RawMessage
	_ = json.Unmarshal(v["attributes"], &a)
	for k, want := range map[string]string{"null": "null", "empty": `""`, "false": "false", "zero": "0"} {
		if string(a[k]) != want {
			t.Fatalf("%s lost its type", k)
		}
	}
	if _, ok := a["missing"]; ok {
		t.Fatal("missing became null")
	}
	if !bytes.Contains(d.JSON(), []byte("é")) || !bytes.Contains(d.JSON(), []byte("ಕನ್ನಡ")) {
		t.Fatal("Unicode changed")
	}
	clone := d.JSON()
	clone[0] = '!'
	if d.JSON()[0] != '{' {
		t.Fatal("mutable document")
	}
	first, _ := Decode(strings.NewReader(request(`{"a":1,"b":2}`)))
	second, _ := Decode(strings.NewReader(request(`{ "b":2, "a":1 }`)))
	if !bytes.Equal(first.JSON(), second.JSON()) {
		t.Fatal("object order/whitespace changed canonical body")
	}
	for _, raw := range []string{strings.Replace(request(`{}`), `"name":`, `"owner":"forged","name":`, 1), strings.Replace(request(`{}`), `"postal_code":"000001"`, `"postal_code":1`, 1), strings.Replace(request(`{}`), `"country_iso":"IN"`, `"country_iso":"India"`, 1), strings.Replace(request(`{}`), `"name":"ಬೆಂಗಳೂರು é 👋"`, `"name":" "`, 1), request(`null`), request(`[]`), request(`{}`) + `{}`, strings.Replace(request(`{}`), `"coordinates":[[[1,1],[2,1],[2,2],[1,1]]]`, `"coordinates":null`, 1)} {
		expect(t, raw, 400, "MALFORMED_REQUEST")
	}
	// Both absent and explicit-null optional address/category values survive.
	for _, suffix := range []string{``, `,"address":null,"category":null`} {
		expect(t, `{"name":"x","attributes":{},"geometry":`+shape+suffix+`}`, 0, "")
	}
}

func TestAreaStrictJSONAndNumbers(t *testing.T) {
	for _, a := range []string{`{"a":1,"a":2}`, `{"a":{"x":1,"\u0078":2}}`, `{"a":[{"x":1,"x":2}]}`} {
		expect(t, request(a), 400, "DUPLICATE_KEY")
	}
	expect(t, strings.Replace(request(`{}`), `"formatted":"12, 市場"`, `"formatted":"a","formatted":"b"`, 1), 400, "DUPLICATE_KEY")
	for _, n := range []string{"9007199254740992", "-9007199254740992", "9.007199254740992e15", "1e309", "1e-999999999", "9007199254740992.0000"} {
		expect(t, request(`{"n":`+n+`}`), 422, "UNSAFE_NUMBER")
	}
	for _, n := range []string{"9007199254740991", "-9007199254740991", "1.25", "0e-999999999", "5e-324"} {
		expect(t, request(`{"n":`+n+`}`), 0, "")
	}
	for _, s := range []string{`"\ud800"`, `"\udc00"`, `"\ud800\u0041"`, `"\u0000"`, string([]byte{'"', 0xff, '"'})} {
		expect(t, request(`{"s":`+s+`}`), 400, "MALFORMED_REQUEST")
	}
	expect(t, request(`{"emoji":"\ud83d\udc4b","literal":"\\ud800"}`), 0, "")
}

func TestAreaMetadataInclusiveLimits(t *testing.T) {
	for _, delta := range []int{-1, 0, 1} {
		t.Run(fmt.Sprint(delta), func(t *testing.T) {
			status, code := 0, ""
			if delta == 1 {
				status, code = 422, "TOO_COMPLEX"
			}
			fields := map[string]any{}
			for i := 0; i < MetadataFields+delta; i++ {
				fields[fmt.Sprint(i)] = true
			}
			b, _ := json.Marshal(fields)
			expect(t, request(string(b)), status, code)
			expect(t, request(`{"x":"`+strings.Repeat("a", StringBytes+delta)+`"}`), status, code)
			// UTF-8 bytes, rather than runes, govern string limits.
			expect(t, request(`{"x":"`+strings.Repeat("ಕ", 5461)+strings.Repeat("a", 1+delta)+`"}`), status, code)
			items := make([]int, ArrayItems+delta)
			b, _ = json.Marshal(items)
			expect(t, request(`{"x":`+string(b)+`}`), status, code)
			deep := `true`
			for i := 0; i < MetadataDepth+delta; i++ {
				deep = `{"x":` + deep + `}`
			}
			expect(t, request(`{"x":`+deep+`}`), status, code)
			status, code = 0, ""
			if delta == 1 {
				status, code = 413, "PAYLOAD_TOO_LARGE"
			}
			a := `{"x":true` + strings.Repeat(" ", MetadataBytes-MetadataEnvelopeBytes+delta-len(`{"x":true}`)) + `}`
			expect(t, request(a), status, code)
			r := request(`{}`)
			expect(t, r+strings.Repeat(" ", RequestBytes+delta-len(r)), status, code)
		})
	}
}

func TestAreaLimitsMatchAdoptedContract(t *testing.T) {
	raw, err := os.ReadFile("../../config/contracts/limits.v1.json")
	if err != nil {
		t.Fatal(err)
	}
	var c struct {
		Limits map[string]int `json:"limits"`
	}
	if json.Unmarshal(raw, &c) != nil {
		t.Fatal("limits JSON")
	}
	for k, want := range map[string]int{"area_request_uncompressed_bytes": RequestBytes, "metadata_record_bytes": MetadataBytes, "metadata_top_level_fields": MetadataFields, "metadata_nesting_depth": MetadataDepth, "metadata_string_utf8_bytes": StringBytes, "metadata_array_items": ArrayItems} {
		if c.Limits[k] != want {
			t.Fatalf("%s differs from adopted contract", k)
		}
	}
}
