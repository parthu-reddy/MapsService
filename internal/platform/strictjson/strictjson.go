// Package strictjson reads a JSON document that this project wrote or an operator reviewed: configurations, manifests and
// receipts. Such a document must mean one thing only, so everything that encoding/json accepts in silence is refused.
package strictjson

import (
	"bytes"
	"encoding/json"
	"errors"
	"io"
	"unicode/utf8"
)

// ErrDocument is every refusal. It never quotes the document.
var ErrDocument = errors.New("invalid JSON document")

// Rules are what one kind of document allows.
type Rules struct {
	Bytes  int  // the longest document; it must be set
	Depth  int  // how many levels below the document's own value a value may stand
	NoNull bool // null is refused wherever it stands
}

// Decode reads raw into target. It refuses text that is not UTF-8, a key that comes twice in one object, a field that target
// does not have, and anything after the first value.
func Decode(raw []byte, target any, rules Rules) error {
	if len(raw) == 0 || len(raw) > rules.Bytes || !utf8.Valid(raw) {
		return ErrDocument
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	d.UseNumber()
	if !rules.accept(d, 0) {
		return ErrDocument
	}
	if _, err := d.Token(); err != io.EOF {
		return ErrDocument
	}
	d = json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(target) != nil {
		return ErrDocument
	}
	return nil
}

func (r Rules) accept(d *json.Decoder, depth int) bool {
	token, err := d.Token()
	if err != nil || depth > r.Depth || token == nil && r.NoNull {
		return false
	}
	open, ok := token.(json.Delim)
	if !ok {
		return true
	}
	keys := map[string]bool{}
	for d.More() {
		if open == '{' {
			token, err = d.Token()
			key, ok := token.(string)
			if err != nil || !ok || keys[key] {
				return false
			}
			keys[key] = true
		}
		if !r.accept(d, depth+1) {
			return false
		}
	}
	_, err = d.Token()
	return err == nil
}
