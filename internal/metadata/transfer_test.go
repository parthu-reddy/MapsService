package metadata

import (
	"bytes"
	"encoding/json"
	"fmt"
	"strings"
	"testing"
)

func TestTransferExactValuesAndSubjects(t *testing.T) {
	for _, kind := range []string{"custom_area", "road_section", "saved_route"} {
		raw := fmt.Sprintf(`{"schema_version":1,"subject_kind":%q,"subject_id":"test-1","subject_revision":"1","attributes":{"exact":0.123456789012345678901,"null":null,"zero":0,"empty":[],"ಕನ್ನಡ":"é","html":"<script>no</script>","formula":"=1+1"},"sources":["unknown is not verified"],"valid_to":null}`, kind)
		d, e := DecodeRecord(strings.NewReader(raw))
		if e != nil {
			t.Fatal(e)
		}
		x, e := NewTransfer("source-1", d, json.RawMessage(`{"graph_release":"G1"}`))
		if e != nil {
			t.Fatal(e)
		}
		y, e := DecodeTransfer(bytes.NewReader(x.JSON()))
		if e != nil || !bytes.Equal(d.JSON(), y.Document().JSON()) || y.SourceKey() != "source-1" {
			t.Fatal("lossy", e)
		}
		b := x.JSON()
		b[0] = '!'
		if x.JSON()[0] != '{' {
			t.Fatal("mutable")
		}
	}
}

func TestTransferRefusesForgedOrMalformedAuthorityAndBounds(t *testing.T) {
	d, e := DecodeRecord(strings.NewReader(`{"schema_version":1,"subject_kind":"road_section","subject_id":"s1","subject_revision":"1","attributes":{}}`))
	if e != nil {
		t.Fatal(e)
	}
	x, e := NewTransfer("source-1", d, json.RawMessage(`{}`))
	if e != nil {
		t.Fatal(e)
	}
	valid := string(x.JSON())
	for _, raw := range []string{
		strings.Replace(valid, `"schema_version":1,`, `"schema_version":2,`, 1),
		strings.Replace(valid, `"source_key":"source-1"`, `"source_key":"source-1","source_key":"x"`, 1),
		strings.Replace(valid, `"context":{}`, `"context":{},"owner":"victim"`, 1),
		strings.Replace(valid, `"context":{}`, `"context":{},"approved":true`, 1),
		strings.Replace(valid, `"attributes":{}`, `"attributes":{"x":1,"x":2}`, 1),
		valid + `{}`, strings.Repeat(" ", TransferBytes+1),
		strings.Replace(valid, `"source-1"`, `"`+strings.Repeat("k", 129)+`"`, 1),
	} {
		if _, e := DecodeTransfer(strings.NewReader(raw)); e == nil {
			t.Fatal("accepted forged/malformed transfer")
		}
	}
	for _, n := range []int{127, 128, 129} {
		_, e := NewTransfer(strings.Repeat("k", n), d, json.RawMessage(`{}`))
		if (e == nil) != (n <= 128) {
			t.Fatal(n, e)
		}
	}
	// Complete expanded input byte limits are independent of canonical size.
	for _, n := range []int{TransferBytes - 1, TransferBytes, TransferBytes + 1} {
		raw := valid + strings.Repeat(" ", n-len(valid))
		_, e := DecodeTransfer(strings.NewReader(raw))
		if (e == nil) != (n <= TransferBytes) {
			t.Fatal(n, e)
		}
	}
}
