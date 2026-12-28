package strictjson

import (
	"errors"
	"strings"
	"testing"
)

type document struct {
	A int            `json:"a"`
	B []any          `json:"b"`
	C map[string]any `json:"c"`
}

func TestDecodeRefusesEveryDocumentWithTwoMeanings(t *testing.T) {
	rules := Rules{Bytes: 64, Depth: 3}
	for name, c := range map[string]struct {
		raw   string
		rules Rules
		ok    bool
	}{
		"plain":                    {`{"a":1,"b":[1,"x",null],"c":{"d":{"e":1}}}`, rules, true},
		"space around it":          {" {\"a\":1}\n", rules, true},
		"same key in two objects":  {`{"b":[{"k":1},{"k":2}]}`, rules, true},
		"as long as allowed":       {`{"a":1}` + strings.Repeat(" ", 57), rules, true},
		"empty":                    {``, rules, false},
		"too long":                 {`{"a":1}` + strings.Repeat(" ", 58), rules, false},
		"no limit set":             {`{"a":1}`, Rules{Depth: 3}, false},
		"not UTF-8":                {"{\"c\":{\"d\":\"\xff\"}}", rules, false},
		"key twice":                {`{"a":1,"a":1}`, rules, false},
		"key twice, once escaped":  {`{"a":1,"\u0061":2}`, rules, false},
		"key twice below":          {`{"c":{"d":1,"d":2}}`, rules, false},
		"key twice in a list":      {`{"b":[{"d":1,"d":2}]}`, rules, false},
		"unknown field":            {`{"z":1}`, rules, false},
		"second value":             {`{"a":1}{"a":2}`, rules, false},
		"text after it":            {`{"a":1}x`, rules, false},
		"cut off":                  {`{"a":1`, rules, false},
		"wrong kind of value":      {`{"a":"1"}`, rules, false},
		"too deep":                 {`{"c":{"d":{"e":{"f":1}}}}`, rules, false},
		"too deep in lists":        {`{"b":[[[1]]]}`, rules, false},
		"null where it may not be": {`{"a":null}`, Rules{Bytes: 64, Depth: 3, NoNull: true}, false},
		"null in a list":           {`{"b":[null]}`, Rules{Bytes: 64, Depth: 3, NoNull: true}, false},
	} {
		var got document
		err := Decode([]byte(c.raw), &got, c.rules)
		if (err == nil) != c.ok || err != nil && !errors.Is(err, ErrDocument) {
			t.Errorf("%s: %v", name, err)
		}
	}
}
