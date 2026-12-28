package areas

import (
	"bytes"
	"encoding/json"
	"errors"
	"regexp"
	"testing"
)

// negativeZero and 0 are one number to every reader; Decode keeps 0.
var negativeZero = regexp.MustCompile(`-0([,\]}])`)

// FuzzDecode feeds an area document as a stranger may send or import it. Whatever arrives, it is refused with a declared
// code or kept in a canonical form that means the same and decodes to itself.
func FuzzDecode(f *testing.F) {
	for _, raw := range []string{
		request(`{}`),
		request(`{"a":[1,2.50,-0,0e-9,1e2,null,true],"b":{"c":{"d":"\ud83d\ude00"}},"e":"<&>"}`),
		request(`{"a":1,"a":2}`), request(`{"a":9007199254740993}`), request(`{"a":1e-400}`), request(`{"a":"\ud800"}`), request(`{"a":[[[[[[[[[[1]]]]]]]]]]}`),
		`{"name":"x","address":{"country_iso":"IN","district":null},"category":null,"attributes":{},"geometry":{"type":"MultiPolygon","coordinates":[]}}`,
		`{} {}`, `[`, ``, "\xff",
	} {
		f.Add([]byte(raw))
	}
	f.Fuzz(func(t *testing.T, raw []byte) {
		document, err := Decode(bytes.NewReader(raw))
		if err != nil {
			var refused *Issue
			if !errors.As(err, &refused) || refused.Status < 400 || refused.Status > 499 || refused.Code == "" {
				t.Fatalf("refused without a declared code: %v", err)
			}
			return
		}
		again, err := Decode(bytes.NewReader(document.JSON()))
		if err != nil || !bytes.Equal(again.JSON(), document.JSON()) {
			t.Fatalf("the canonical form is not stable: %v\n%s\n%s", err, document.JSON(), again.JSON())
		}
		var sent, kept any
		if json.Unmarshal(raw, &sent) != nil || json.Unmarshal(document.JSON(), &kept) != nil {
			t.Fatal("accepted, but not JSON")
		}
		a, _ := json.Marshal(sent)
		b, _ := json.Marshal(kept)
		if !bytes.Equal(negativeZero.ReplaceAll(a, []byte("0$1")), b) {
			t.Fatalf("the canonical form changed the content:\n%s\n%s", a, b)
		}
	})
}
