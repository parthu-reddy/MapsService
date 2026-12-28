// Package digest writes a SHA-256 the one way this project stores, compares and serves it: 64 small hexadecimal digits.
package digest

import (
	"crypto/sha256"
	"encoding/hex"
)

// Hex is the SHA-256 of raw.
func Hex[T ~string | ~[]byte](raw T) string {
	sum := sha256.Sum256([]byte(raw))
	return hex.EncodeToString(sum[:])
}
