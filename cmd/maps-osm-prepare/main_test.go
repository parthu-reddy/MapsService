package main

import (
	"bytes"
	"encoding/json"
	"strings"
	"testing"
)

func TestSafeCommandRejection(t *testing.T) {
	for _, args := range [][]string{nil, {"--unknown-secret-option"}, {"--root", "/unavailable/private-address", "--dsn-file", "/private/token-secret", "--release", "00000000-0000-4000-8000-000000000001"}} {
		var output bytes.Buffer
		if run(args, &output) != 1 || !strings.Contains(output.String(), `"status":"rejected"`) {
			t.Fatal("expected safe nonzero rejection")
		}
		for _, canary := range []string{"private-address", "token-secret", "unknown-secret-option"} {
			if strings.Contains(output.String(), canary) {
				t.Fatal("unsafe diagnostic")
			}
		}
	}
}

func TestPBFDiagnosticCorrelationAndPrivacy(t *testing.T) {
	var output, diagnostic bytes.Buffer
	args := []string{"--format", "osm-pbf", "--root", "/missing-private-pbf-canary", "--output-root", "/private-output-canary", "--dsn-file", "/private-dsn-canary", "--release", "00000000-0000-4000-8000-000000000001"}
	if runWithDiagnostics(args, &output, &diagnostic) != 1 {
		t.Fatal("missing source accepted")
	}
	var response struct {
		RunID string `json:"run_id"`
	}
	var log struct {
		Operation, Stage string
		RunID            string  `json:"run_id"`
		Elapsed          float64 `json:"elapsed_seconds"`
		Error            string  `json:"error_kind"`
	}
	if json.Unmarshal(output.Bytes(), &response) != nil || json.Unmarshal(diagnostic.Bytes(), &log) != nil || len(response.RunID) != 32 || response.RunID != log.RunID || log.Operation != "osm_pbf_prepare" || log.Stage != "acquisition" || log.Elapsed < 0 || log.Error != "dependency_unavailable" {
		t.Fatalf("incomplete diagnostic %s %s", output.String(), diagnostic.String())
	}
	for _, canary := range []string{"private-pbf-canary", "private-output-canary", "private-dsn-canary"} {
		if strings.Contains(output.String()+diagnostic.String(), canary) {
			t.Fatal("private diagnostic", canary)
		}
	}
}
