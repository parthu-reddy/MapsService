package areas

import (
	"bytes"
	"compress/gzip"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

// A missing validator cannot perform any SQL/GEOS. Precise refusals instead of
// 503 establish that byte, parser and geometry budgets precede expensive work
// on both validation and repair routes, including real chunked HTTP transport.
func TestAreaAbuseBeforeNativeWorkOverHTTP(t *testing.T) {
	server := httptest.NewServer(EditorHandler(nil))
	defer server.Close()
	client := server.Client()
	client.Timeout = 5 * time.Second
	doc := `{"name":"bounded","attributes":{},"geometry":{"type":"Polygon","coordinates":[[[77.6,12.97],[77.61,12.97],[77.61,12.98],[77.6,12.97]]]}}`
	compressed := func(raw []byte) []byte {
		var b bytes.Buffer
		z := gzip.NewWriter(&b)
		_, _ = z.Write(raw)
		_ = z.Close()
		return b.Bytes()
	}
	type attack struct {
		name, raw, encoding, code string
		status                    int
	}
	attacks := []attack{
		{"duplicate", strings.Replace(doc, `"name":`, `"name":"other","name":`, 1), "", "DUPLICATE_KEY", 400},
		{"trailing", doc + `{}`, "", "MALFORMED_REQUEST", 400},
		{"invalid-utf8", strings.Replace(doc, "bounded", string([]byte{255}), 1), "", "MALFORMED_REQUEST", 400},
		{"compressed-bomb", string(compressed(bytes.Repeat([]byte(" "), RequestBytes+1))), "gzip", "UNSUPPORTED_MEDIA_TYPE", 415},
		{"raw-overflow", strings.Repeat(" ", RequestBytes+1), "", "PAYLOAD_TOO_LARGE", 413},
		{"broken-gzip", "broken", "gzip", "UNSUPPORTED_MEDIA_TYPE", 415},
		{"identity-encoding", doc, "identity", "UNSUPPORTED_MEDIA_TYPE", 415},
		{"unknown-encoding", doc, "br", "UNSUPPORTED_MEDIA_TYPE", 415},
	}
	for _, kind := range []struct {
		name  string
		count int
	}{{"vertices", 25001}, {"parts", 101}, {"holes", 101}} {
		attacks = append(attacks, attack{kind.name, `{"name":"bounded","attributes":{},"geometry":` + complexityGeometry(kind.name, kind.count) + `}`, "", "TOO_COMPLEX", 422})
	}
	for _, path := range []string{"validate", "repair"} {
		for _, known := range []bool{true, false} {
			for _, a := range attacks {
				t.Run(fmt.Sprintf("%s/%s/length=%t", path, a.name, known), func(t *testing.T) {
					var body io.Reader = strings.NewReader(a.raw)
					if !known {
						body = struct{ io.Reader }{body}
					}
					r, err := http.NewRequest("POST", server.URL+"/api/v1/area-editor/"+path, body)
					if err != nil {
						t.Fatal(err)
					}
					r.Header.Set("Content-Type", "application/json")
					if a.encoding != "" {
						r.Header.Set("Content-Encoding", a.encoding)
					}
					response, err := client.Do(r)
					if err != nil {
						t.Fatal(err)
					}
					defer response.Body.Close()
					raw, err := io.ReadAll(response.Body)
					var issue struct {
						Code string `json:"code"`
					}
					if err != nil || json.Unmarshal(raw, &issue) != nil || response.StatusCode != a.status || issue.Code != a.code {
						t.Fatalf("status=%d body=%s error=%v", response.StatusCode, raw, err)
					}
					if response.Header.Get("Cache-Control") != "no-store" {
						t.Fatal("sensitive input cached")
					}
				})
			}
		}
	}
	// Boundary payloads keep valid JSON/geometry and vary only whitespace. A
	// valid uncompressed import at L-1/L shows the transport stays usable.
	base := `{"format":"maps-area-v1","crs":"EPSG:4326","document":` + doc + `}`
	for _, size := range []int{RequestBytes - 1, RequestBytes} {
		t.Run(fmt.Sprint("accepted-byte-boundary-", size), func(t *testing.T) {
			raw := []byte(base + strings.Repeat(" ", size-len(base)))
			r, _ := http.NewRequest("POST", server.URL+"/api/v1/area-editor/import", bytes.NewReader(raw))
			r.Header.Set("Content-Type", "application/json")
			response, err := client.Do(r)
			if err != nil {
				t.Fatal(err)
			}
			defer response.Body.Close()
			if response.StatusCode != 200 {
				b, _ := io.ReadAll(response.Body)
				t.Fatalf("status=%d body=%s", response.StatusCode, b)
			}
		})
	}
}
