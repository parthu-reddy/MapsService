package main

import (
	"bytes"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestHashBeforeParserAndSafeDiagnostics(t *testing.T) {
	p := filepath.Join(t.TempDir(), "private-source-canary")
	if err := os.WriteFile(p, []byte("not csv private-source-canary"), 0600); err != nil {
		t.Fatal(err)
	}
	var out, logs bytes.Buffer
	if run([]string{"--directory", p, "--sample", p, "--directory-sha256", strings.Repeat("a", 64), "--sample-sha256", strings.Repeat("b", 64)}, &out, &logs) == 0 {
		t.Fatal("wrong digest accepted")
	}
	var r map[string]any
	if json.Unmarshal(logs.Bytes(), &r) != nil || r["operation"] != "postal_source_adapter" || r["stage"] != "hash_before_parser" || r["error_kind"] != "SOURCE_HASH_MISMATCH" || len(r["run_id"].(string)) != 32 || r["elapsed_seconds"].(float64) < 0 {
		t.Fatal("missing actionable diagnostics")
	}
	if !strings.Contains(out.String(), "SOURCE_HASH_MISMATCH") || strings.Contains(out.String()+logs.String(), "private-source-canary") {
		t.Fatal("wrong failure order or unsafe diagnostic")
	}
}
