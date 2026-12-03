package httpapi

import (
	"bytes"
	"compress/gzip"
	"errors"
	"net/http"
	"net/http/httptest"
	"testing"
)

func gzipped(t *testing.T, payload []byte) []byte {
	t.Helper()
	var out bytes.Buffer
	z := gzip.NewWriter(&out)
	if _, err := z.Write(payload); err != nil || z.Close() != nil {
		t.Fatal("gzip fixture", err)
	}
	return out.Bytes()
}

// ReadBounded is the one body reader for handlers that classify their own read
// failures: a coded body is limited on the wire and after expansion.
func TestReadBoundedLimitsWireAndDecompressedBytes(t *testing.T) {
	const limit = 4096
	spaces := func(n int) []byte { return bytes.Repeat([]byte(" "), n) }
	for _, tc := range []struct {
		name     string
		encoding string
		body     []byte
		want     int
		overflow bool
		failed   bool
	}{
		{"plain/L-1", "", spaces(limit - 1), limit - 1, false, false},
		{"plain/L", "", spaces(limit), limit, false, false},
		{"plain/L+1", "", spaces(limit + 1), 0, true, false},
		{"identity/L", "identity", spaces(limit), limit, false, false},
		{"gzip/L-1", "gzip", gzipped(t, spaces(limit-1)), limit - 1, false, false},
		{"gzip/L", "gzip", gzipped(t, spaces(limit)), limit, false, false},
		{"gzip/L+1-expands-from-tiny-wire", "gzip", gzipped(t, spaces(limit+1)), 0, true, false},
		{"gzip/hundredfold-expansion", "gzip", gzipped(t, spaces(limit*100)), 0, true, false},
		{"gzip/wire-over-limit", "gzip", bytes.Repeat([]byte{0x1f}, limit+1), 0, true, false},
		{"gzip/not-gzip", "gzip", []byte("{}"), 0, false, true},
		{"gzip/truncated-trailer", "gzip", gzipped(t, spaces(64))[:len(gzipped(t, spaces(64)))-4], 0, false, true},
		{"gzip/empty", "gzip", nil, 0, false, true},
	} {
		t.Run(tc.name, func(t *testing.T) {
			r := httptest.NewRequest("POST", "/", bytes.NewReader(tc.body))
			if tc.encoding != "" {
				r.Header.Set("Content-Encoding", tc.encoding)
			}
			got, err := ReadBounded(httptest.NewRecorder(), r, limit)
			var overflow *http.MaxBytesError
			switch {
			case tc.overflow:
				if !errors.As(err, &overflow) || len(got) != 0 {
					t.Fatalf("want a limit error, got %v (%d bytes)", err, len(got))
				}
			case tc.failed:
				if err == nil || errors.As(err, &overflow) {
					t.Fatalf("want a malformed-stream error, got %v", err)
				}
			default:
				if err != nil || len(got) != tc.want || !bytes.Equal(got, spaces(tc.want)) {
					t.Fatalf("want %d untruncated bytes, got %v (%d)", tc.want, err, len(got))
				}
			}
		})
	}
}

func TestContentCodingSupported(t *testing.T) {
	for value, want := range map[string]bool{"": true, "identity": true, "gzip": true, "br": false, "deflate": false, "GZIP": false, "gzip, gzip": false} {
		r := httptest.NewRequest("POST", "/", nil)
		if value != "" {
			r.Header.Set("Content-Encoding", value)
		}
		if got := ContentCodingSupported(r); got != want {
			t.Fatalf("%q: got %v want %v", value, got, want)
		}
	}
	r := httptest.NewRequest("POST", "/", nil)
	r.Header.Add("Content-Encoding", "gzip")
	r.Header.Add("Content-Encoding", "gzip")
	if ContentCodingSupported(r) {
		t.Fatal("repeated Content-Encoding headers must be refused")
	}
}
