package workdashboard

import (
	"net/http/httptest"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"testing"
)

func TestChecklistMarkdownAndUnavailableSourceNeverInventZero(t *testing.T) {
	raw := "# Owner\n- [ ] Implement migration\n  - [X] Tiny public fixture\n## Validation\n* [ ] Physical device\n```md\n- [ ] Example only\n```\n~~~\n- [ ] Another example\n~~~\n+ [x] Recorded result\n"
	want := []ChecklistEntry{{Line: 2, Section: "Owner", Text: "Implement migration"}, {Line: 3, Section: "Owner", Text: "Tiny public fixture", Checked: true}, {Line: 5, Section: "Validation", Text: "Physical device"}, {Line: 12, Section: "Validation", Text: "Recorded result", Checked: true}}
	if got := checklistEntries([]byte(raw)); !reflect.DeepEqual(got, want) {
		t.Fatalf("got %#v want %#v", got, want)
	}
	multiline := "- [ ] Implementation and source,\n  device and operator requirements.\n  - [x] Bounded proof\n    Exact evidence retained.\n\nSeparate historical note.\n  Not part of the checkbox.\n"
	wantMultiline := []ChecklistEntry{{Line: 1, Text: "Implementation and source,\ndevice and operator requirements."}, {Line: 3, Text: "Bounded proof\nExact evidence retained.", Checked: true}}
	if got := checklistEntries([]byte(multiline)); !reflect.DeepEqual(got, wantMultiline) {
		t.Fatalf("lost multiline source obligations or merged independent note: %#v", got)
	}
	for _, fault := range []string{"missing", "outside_symlink", "oversized"} {
		t.Run(fault, func(t *testing.T) {
			root := fixture(t)
			name := filepath.Join(root, "phased-plan/fixture/checklist.md")
			if err := os.Remove(name); err != nil {
				t.Fatal(err)
			}
			if fault == "outside_symlink" {
				outside := filepath.Join(t.TempDir(), "checklist.md")
				os.WriteFile(outside, []byte("- [ ] Private canary"), 0600)
				os.Symlink(outside, name)
			}
			if fault == "oversized" {
				os.WriteFile(name, []byte(strings.Repeat("x", (16<<20)+1)), 0600)
			}
			server := &Server{Root: root}
			request := httptest.NewRequest("GET", "http://127.0.0.1:8820/api/snapshot", nil)
			response := httptest.NewRecorder()
			server.ServeHTTP(response, request)
			if response.Code != 503 || !strings.Contains(response.Body.String(), "source unavailable") || strings.Contains(response.Body.String(), "canary") || response.Header().Get("X-Request-ID") == "" {
				t.Fatal("unavailable checklist fabricated empty remaining work or lost safe correlation", response.Code)
			}
		})
	}
}
