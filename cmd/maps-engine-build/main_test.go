package main

import (
	"bytes"
	"context"
	"encoding/json"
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
