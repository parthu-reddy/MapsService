package main

import (
	"bytes"
	"context"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestSafeCorrelatedDiagnostics(t *testing.T) {
	for _, args := range [][]string{{"--unknown-private-canary"}, {"--prepared", "/private/source-canary", "--output-root", "/private/output-canary", "--policy", "/private/policy-canary"}} {
		var out, logs bytes.Buffer
		if run(context.Background(), args, &out, &logs) != 1 {
			t.Fatal("unexpected success")
		}
		if strings.Contains(out.String()+logs.String(), "canary") {
			t.Fatal("private value logged")
		}
		var response, event map[string]any
		if json.Unmarshal(out.Bytes(), &response) != nil || json.Unmarshal(logs.Bytes(), &event) != nil {
			t.Fatal("invalid diagnostic")
		}
		if len(event["run_id"].(string)) != 32 || event["run_id"] != response["run_id"] || event["operation"] != "native_engine_build" || event["stage"] == nil || event["elapsed_seconds"] == nil || event["error_kind"] == nil {
			t.Fatal(event)
		}
	}
}

func TestCompletedInspectionModeNeverFallsBackToBuild(t *testing.T) {
	policy := `{"version":"valhalla-regional-job-v1","engine_image":"owned/valhalla@sha256:` + strings.Repeat("a", 64) + `","binaries_sha256":{"valhalla_build_tiles":"` + strings.Repeat("b", 64) + `","valhalla_build_config":"` + strings.Repeat("c", 64) + `"},"disk_bytes":8388608,"max_files":64,"attempts":4,"timeout_seconds":10,"id_table_size":1000}`
	dir := t.TempDir()
	name := filepath.Join(dir, "policy.json")
	if e := os.WriteFile(name, []byte(policy), 0600); e != nil {
		t.Fatal(e)
	}
	for _, extra := range [][]string{{"--inspect-completed", ""}, {"--inspect-completed", strings.Repeat("a", 64), "--resume"}} {
		args := []string{"--output-root", dir, "--policy", name, "--release", "00000000-0000-4000-8000-000000000461"}
		args = append(args, extra...)
		var out, logs bytes.Buffer
		if run(context.Background(), args, &out, &logs) != 1 {
			t.Fatal("inspection unexpectedly built")
		}
		var event, response map[string]any
		if json.Unmarshal(logs.Bytes(), &event) != nil || json.Unmarshal(out.Bytes(), &response) != nil || event["operation"] != "native_completed_inspection" || event["stage"] != "completed_inspection" || response["code"] != "INVALID_ENGINE_ARGUMENT" {
			t.Fatal("inspection mode or diagnostics", out.String(), logs.String())
		}
		if strings.Contains(logs.String(), dir) {
			t.Fatal("operator path logged")
		}
	}
}
