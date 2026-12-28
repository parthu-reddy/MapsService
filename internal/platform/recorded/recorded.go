// Package recorded holds a handler to the answers it gave before: tests send many requests and compare every status,
// header, body, store call and log line with a stored list. For tests only; no product code imports it.
package recorded

import (
	"bytes"
	"encoding/json"
	"fmt"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"regexp"
	"slices"
	"strings"
	"testing"
	"unicode"
	"unicode/utf8"

	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/httpapi"
)

// Values that differ in every run.
var changing = regexp.MustCompile(`"request_id":"[^"]*"`)

// Answer is all that a caller, the store and an operator can see of one request. calls are the store's.
func Answer(h http.Handler, r *http.Request, calls *[]string) (line string) {
	*calls = nil
	var logs bytes.Buffer
	w := httptest.NewRecorder()
	func() {
		defer func() {
			if p := recover(); p != nil {
				line = fmt.Sprintf("panic %v ", p)
			}
		}()
		httpapi.NewTelemetry("recorded", &logs).Wrap(h).ServeHTTP(w, r)
	}()
	headers := []string{}
	for name, values := range w.Result().Header { // as sent: a header set after the body never arrives
		if name != "X-Request-Id" && name != "Traceparent" {
			headers = append(headers, name+"="+strings.Join(values, "|"))
		}
	}
	slices.Sort(headers)
	line += fmt.Sprintf("%d %v calls%q", w.Code, headers, *calls)
	for _, raw := range bytes.Split(bytes.TrimSpace(logs.Bytes()), []byte("\n")) {
		var entry map[string]any
		if json.Unmarshal(raw, &entry) == nil {
			for _, key := range []string{"event", "operation", "stage", "error_kind", "context_state"} {
				if v, ok := entry[key]; ok {
					line += fmt.Sprintf(" %s=%v", key, v)
				}
			}
		}
	}
	return line + " " + body(w.Body.Bytes())
}

// body is a text as it is, and the length and hash of anything else, such as a tile.
func body(raw []byte) string {
	if text := strings.TrimSpace(string(raw)); utf8.ValidString(text) && !strings.ContainsFunc(text, unicode.IsControl) {
		return changing.ReplaceAllString(text, `"request_id":"-"`)
	}
	return fmt.Sprintf("%d bytes %s", len(raw), digest.Hex(raw))
}

// Compare fails on the first lines that differ from testdata/NAME. MAPS_RECORD_ANSWERS=1 writes the file instead, for a
// change of behaviour that is wanted: read its diff.
func Compare(t *testing.T, name string, lines []string) {
	t.Helper()
	path, got := filepath.Join("testdata", name), strings.Join(lines, "\n")+"\n"
	if os.Getenv("MAPS_RECORD_ANSWERS") == "1" {
		if err := os.MkdirAll("testdata", 0o755); err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(path, []byte(got), 0o644); err != nil {
			t.Fatal(err)
		}
		return
	}
	raw, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	want := strings.Split(strings.TrimSuffix(string(raw), "\n"), "\n")
	if len(want) != len(lines) {
		t.Errorf("%d answers, %d recorded", len(lines), len(want))
	}
	shown := 0
	for i := range min(len(want), len(lines)) {
		if want[i] != lines[i] && shown < 5 {
			t.Errorf("answer %d changed\n was %s\n is  %s", i+1, want[i], lines[i])
			shown++
		}
	}
}
