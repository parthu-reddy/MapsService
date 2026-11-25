package relations

import (
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

type countedReader struct {
	io.Reader
	reads int
}

func (c *countedReader) Read(p []byte) (int, error) {
	c.reads++
	return c.Reader.Read(p)
}

// Compressed request bodies are unsupported at Maps ingress (product decision,
// 25 November 2026): any declared content coding, including identity or an
// empty value, is refused 415 before the body is read or analysis starts.
func TestEncodedRelationRequestsAreRefusedUnread(t *testing.T) {
	h := CandidateHandler(nil, func(*http.Request) Actor { return Actor{ID: "editor", Approved: true} })
	for _, encoding := range []string{"gzip", "br", "deflate", "identity", ""} {
		t.Run("encoding="+encoding, func(t *testing.T) {
			body := &countedReader{Reader: strings.NewReader(`{}`)}
			r := httptest.NewRequest("POST", "/api/v1/spatial/relations", body)
			r.Header.Set("Content-Type", "application/json")
			r.Header["Content-Encoding"] = []string{encoding}
			w := httptest.NewRecorder()
			h.ServeHTTP(w, r)
			if w.Code != 415 || !strings.Contains(w.Body.String(), "UNSUPPORTED_MEDIA_TYPE") || body.reads != 0 {
				t.Fatalf("status=%d reads=%d body=%s", w.Code, body.reads, w.Body.String())
			}
		})
	}
}
