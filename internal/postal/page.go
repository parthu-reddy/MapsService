package postal

import (
	"crypto/hmac"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"strings"
	"time"
)

const DefaultPageLimit = 32
const SummaryLimit = 100 << 10
const InlineVertexLimit = 20000

type PageOptions struct {
	Corners, Inline bool
	Limit           int
	Cursor          string
}
type pageContext struct {
	Release                    Release
	Adjacency, Algorithm, Code string
	Corners, Inline            bool
	Limit                      int
}
type pageCursor struct {
	Context string `json:"context"`
	After   string `json:"after"`
	Expires int64  `json:"expires"`
}

func digest(v any) string {
	b, _ := json.Marshal(v)
	h := sha256.Sum256(b)
	return hex.EncodeToString(h[:])
}
func (s *Store) sign(b []byte) []byte {
	m := hmac.New(sha256.New, s.key)
	m.Write(b)
	return m.Sum(nil)
}
func (s *Store) seal(b []byte) string {
	return base64.RawURLEncoding.EncodeToString(b) + "." + base64.RawURLEncoding.EncodeToString(s.sign(b))
}
func (s *Store) unseal(raw string, max int) []byte {
	if len(raw) > max {
		return nil
	}
	a, b, ok := strings.Cut(raw, ".")
	if !ok {
		return nil
	}
	body, e := base64.RawURLEncoding.Strict().DecodeString(a)
	if e != nil {
		return nil
	}
	sig, e := base64.RawURLEncoding.Strict().DecodeString(b)
	if e != nil || !hmac.Equal(sig, s.sign(body)) {
		return nil
	}
	return body
}
func (s *Store) encodeCursor(c pageCursor) string { b, _ := json.Marshal(c); return s.seal(b) }
func (s *Store) decodeCursor(raw string, c *pageCursor) error {
	b := s.unseal(raw, 1024)
	if b == nil || json.Unmarshal(b, c) != nil || !ValidCode(c.After) || len(c.Context) != 64 || c.Expires <= time.Now().Unix() || c.Expires > time.Now().Add(5*time.Minute).Unix()+1 {
		return issue(400, "MALFORMED_REQUEST")
	}
	return nil
}
