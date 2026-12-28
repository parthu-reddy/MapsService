package httpapi

import (
	"bytes"
	"encoding/json"
	"testing"
)

// FuzzStrictObject: every request body goes through StrictObject. What it accepts is exactly one JSON object, in which no
// object names a member twice, so no second reader can see another value than this one did.
func FuzzStrictObject(f *testing.F) {
	for _, raw := range []string{
		`{}`, ` {"a":1} `, `{"a":{"b":[1,{"c":null}]},"d":"\u0061"}`, `{"a":1,"a":2}`, `{"a":1,"\u0061":2}`, `{"a":{"b":1,"b":2}}`, `{"a":1}{"b":2}`, `{"a":1} x`,
		`[]`, `null`, `{"a":1e999}`, `{"a":[[[[[[[[[1]]]]]]]]]}`, `{"a"`, "{\"a\":\"\xff\"}", ``,
	} {
		f.Add([]byte(raw))
	}
	f.Fuzz(func(t *testing.T, raw []byte) {
		var target map[string]any
		if StrictObject(raw, &target) != nil {
			return
		}
		if trimmed := bytes.TrimSpace(raw); !json.Valid(raw) || len(trimmed) == 0 || trimmed[0] != '{' {
			t.Fatalf("accepted something else than one object: %q", raw)
		}
		// A repeated member is lost by decoding, so the two forms would hold a different number of names.
		round, err := json.Marshal(target)
		if err != nil {
			t.Fatal(err)
		}
		if sent, kept := names(raw), names(round); sent != kept {
			t.Fatalf("%d names were sent, %d were read: %q", sent, kept, raw)
		}
	})
}

// names counts the object members of a JSON text, repeated ones each time.
func names(raw []byte) int {
	d := json.NewDecoder(bytes.NewReader(raw))
	d.UseNumber()
	type level struct{ object, name bool }
	count, open := 0, []level{}
	for {
		token, err := d.Token()
		if err != nil {
			return count
		}
		if top := len(open) - 1; top >= 0 && open[top].object && token != json.Delim('}') {
			if open[top].name {
				count++
			}
			open[top].name = !open[top].name
		}
		switch token {
		case json.Delim('{'), json.Delim('['):
			open = append(open, level{token == json.Delim('{'), true})
		case json.Delim('}'), json.Delim(']'):
			open = open[:len(open)-1]
		}
	}
}
