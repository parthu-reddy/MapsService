package main

import (
	"bytes"
	"context"
	"encoding/json"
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
}
