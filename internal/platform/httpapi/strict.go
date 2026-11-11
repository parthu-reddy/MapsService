package httpapi

import (
	"bytes"
	"encoding/json"
	"errors"
	"unicode/utf8"
)

// StrictObject shares the existing bounded-depth/duplicate grammar with trusted
// cross-service wire clients. Callers enforce their own byte limit before use.
// It does not construct a principal or accept unknown fields.
func StrictObject(data []byte, target any) error {
	if !utf8.Valid(data) {
		return errors.New("invalid JSON encoding")
	}
	if err := uniqueObject(data); err != nil {
		return err
	}
	d := json.NewDecoder(bytes.NewReader(data))
	d.DisallowUnknownFields()
	return d.Decode(target)
}
