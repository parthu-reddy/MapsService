package digest

import (
	"encoding/json"
	"testing"
)

// The expected values are the published SHA-256 test vectors (FIPS 180-4 examples), not a calculation of this package.
func TestHexIsThePublishedSHA256(t *testing.T) {
	for text, want := range map[string]string{
		"":    "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
		"abc": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
	} {
		if Hex(text) != want || Hex([]byte(text)) != want || Hex(json.RawMessage(text)) != want {
			t.Fatalf("%q: %s", text, Hex(text))
		}
	}
}
