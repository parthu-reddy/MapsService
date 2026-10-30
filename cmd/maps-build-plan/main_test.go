package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"syscall"
	"testing"
)

const draft = `{"schema_version":1,"scope":"basemap","source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","source_bytes":11,"system_reserve_bytes":10,"proposed_preparation_target_bytes":150,"additional_source_copy_bytes":11,"retained_previous_bytes":null,"stages":[{"name":"input_preparation","output_bytes":null,"peak_scratch_bytes":null},{"name":"basemap","output_bytes":null,"peak_scratch_bytes":null}]}`

func commandFixture(t *testing.T) (string, []string) {
	t.Helper()
	root, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	p := filepath.Join(root, "PRIVATE-canary-plan.json")
	if err := os.WriteFile(p, []byte(draft), 0600); err != nil {
		t.Fatal(err)
	}
	h := sha256.Sum256([]byte(draft))
	return root, []string{"--plan", p, "--plan-sha256", hex.EncodeToString(h[:]), "--filesystem", root}
}

func TestDraftCommandIsReadOnlyAndCannotAuthorizeBuild(t *testing.T) {
	root, args := commandFixture(t)
	before, err := os.ReadDir(root)
	if err != nil {
		t.Fatal(err)
	}
	info, _ := os.Stat(args[1])
	var out, logs bytes.Buffer
	if run(args, &out, &logs) != 0 {
		t.Fatal(out.String(), logs.String())
	}
	var response struct {
		Status     string `json:"status"`
		RunID      string `json:"run_id"`
		Assessment struct {
			Available int64    `json:"observed_available_bytes"`
			Missing   []string `json:"unmeasured_components"`
			Required  *int64   `json:"estimated_required_free_bytes"`
			Launch    bool     `json:"launch_authorized"`
		} `json:"assessment"`
	}
	var log map[string]any
	if json.Unmarshal(out.Bytes(), &response) != nil || json.Unmarshal(logs.Bytes(), &log) != nil || response.Status != "estimates_incomplete" || len(response.Assessment.Missing) != 5 || response.Assessment.Required != nil || response.Assessment.Available < 0 || response.Assessment.Launch || len(response.RunID) != 32 || log["run_id"] != response.RunID || log["operation"] != "national_disk_preflight" || log["elapsed_seconds"] == nil {
		t.Fatal("untruthful assessment or diagnostics", out.String(), logs.String())
	}
	after, _ := os.ReadDir(root)
	afterInfo, _ := os.Stat(args[1])
	raw, _ := os.ReadFile(args[1])
	if !reflect.DeepEqual(before, after) || !info.ModTime().Equal(afterInfo.ModTime()) || string(raw) != draft || strings.Contains(out.String()+logs.String(), "PRIVATE-canary") {
		t.Fatal("preflight mutated files or exposed path")
	}
}

func TestCommandRefusesChangedLinkedOversizedAndSpecialInputs(t *testing.T) {
	root, args := commandFixture(t)
	for name, change := range map[string]func([]string){
		"hash":       func(a []string) { a[3] = strings.Repeat("b", 64) },
		"relative":   func(a []string) { a[1] = "PRIVATE-canary-relative" },
		"filesystem": func(a []string) { a[5] = a[1] },
		"unknown":    func(a []string) { a[0] = "--PRIVATE-canary-unknown" },
		"linked": func(a []string) {
			link := filepath.Join(root, "plan-link")
			if err := os.Symlink(args[1], link); err != nil {
				t.Fatal(err)
			}
			a[1] = link
		},
		"fifo": func(a []string) {
			fifo := filepath.Join(root, "PRIVATE-canary-fifo")
			if err := syscall.Mkfifo(fifo, 0600); err != nil {
				t.Fatal(err)
			}
			a[1] = fifo
		},
		"oversized": func(a []string) {
			p := filepath.Join(root, "too-big")
			if err := os.WriteFile(p, bytes.Repeat([]byte(" "), 65537), 0600); err != nil {
				t.Fatal(err)
			}
			a[1] = p
		},
	} {
		t.Run(name, func(t *testing.T) {
			a := append([]string{}, args...)
			change(a)
			var out, logs bytes.Buffer
			if run(a, &out, &logs) != 1 || strings.Contains(out.String()+logs.String(), "canary") {
				t.Fatal("unsafe command or leaked diagnostics", out.String(), logs.String())
			}
			var response, event map[string]any
			if json.Unmarshal(out.Bytes(), &response) != nil || json.Unmarshal(logs.Bytes(), &event) != nil || response["run_id"] != event["run_id"] || response["launch_authorized"] != false || event["stage"] == nil || event["error_kind"] == nil || event["elapsed_seconds"] == nil {
				t.Fatal("missing correlated safe failure", out.String(), logs.String())
			}
		})
	}
}

type failedOutput struct{}

func (failedOutput) Write([]byte) (int, error) { return 0, errors.New("PRIVATE-canary-writer") }

func TestCommandOutputFailureIsSafelyClassified(t *testing.T) {
	_, args := commandFixture(t)
	var logs bytes.Buffer
	if run(args, failedOutput{}, &logs) != 1 || !strings.Contains(logs.String(), `"error_kind":"output_unavailable"`) || strings.Contains(logs.String(), "canary") {
		t.Fatal(logs.String())
	}
}
