package main

import (
	"bytes"
	"context"
	"encoding/json"
	"os"
	"strings"
	"testing"
)

func TestSafeStreamCommandDiagnostics(t *testing.T) {
	var out, logs bytes.Buffer
	if run(context.Background(), []string{"--root", "private-canary-geometry"}, &out, &logs) != 1 {
		t.Fatal("invalid command accepted")
	}
	var response, event map[string]any
	if json.Unmarshal(out.Bytes(), &response) != nil || json.Unmarshal(logs.Bytes(), &event) != nil || response["run_id"] != event["run_id"] || len(response["run_id"].(string)) != 32 || event["operation"] != "osm_pbf_stream" || event["stage"] != "arguments" || event["error_kind"] != "invalid_input" || event["elapsed_seconds"] == nil {
		t.Fatal("diagnostic contract")
	}
	if strings.Contains(out.String()+logs.String(), "canary") {
		t.Fatal("private argument leaked")
	}
	// Projection input failures retain generated correlation without exposing the
	// prepared path, config values or arbitrary filesystem error text.
	root := t.TempDir()
	if e := os.WriteFile(root+"/config.json", []byte(`{}`), 0600); e != nil {
		t.Fatal(e)
	}
	out.Reset()
	logs.Reset()
	code := run(context.Background(), []string{"--root", root, "--prepared", root + "/private-canary-geometry", "--config", "config.json", "--output-root", root, "--release", "00000000-0000-4000-8000-000000000440"}, &out, &logs)
	if code != 1 || json.Unmarshal(out.Bytes(), &response) != nil || json.Unmarshal(logs.Bytes(), &event) != nil || response["run_id"] != event["run_id"] || event["stage"] != "projection_input" || event["error_kind"] != "dependency_unavailable" || strings.Contains(out.String()+logs.String(), "canary") {
		t.Fatal("projection diagnostics")
	}

}
