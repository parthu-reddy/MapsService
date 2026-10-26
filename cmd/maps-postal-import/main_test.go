package main

import (
	"bytes"
	"encoding/json"
	"strings"
	"testing"
)

func TestSafeCommandRejection(t *testing.T) {
	for _, args := range [][]string{nil, {"--unknown-secret-option"}, {"--root", "/unavailable/private-address", "--dsn-file", "/private/token-secret", "--release", "00000000-0000-4000-8000-000000000001"}} {
		var output, logs bytes.Buffer
		if runWithLogs(args, &output, &logs) != 1 || !strings.Contains(output.String(), `"status":"rejected"`) {
			t.Fatal("expected safe nonzero rejection")
		}
		var record map[string]any
		if json.Unmarshal(logs.Bytes(), &record) != nil || record["operation"] != "postal_import" || record["stage"] == "" || len(record["run_id"].(string)) != 32 || record["elapsed_seconds"].(float64) < 0 || record["error_kind"] == "" {
			t.Fatal("missing structured diagnostic")
		}
		for _, canary := range []string{"private-address", "token-secret", "unknown-secret-option"} {
			if strings.Contains(output.String()+logs.String(), canary) {
				t.Fatal("unsafe diagnostic")
			}
		}
	}
}
