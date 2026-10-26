package main

import (
	"bytes"
	"context"
	"encoding/json"
	"strings"
	"testing"
)

func TestCommandPrivateFailureCorrelation(t *testing.T) {
	var out, log bytes.Buffer
	if run(context.Background(), []string{"--dsn-file", "private-canary", "--release", "bad-canary"}, &out, &log) == 0 {
		t.Fatal("invalid arguments accepted")
	}
	var reply, event map[string]any
	if json.Unmarshal(out.Bytes(), &reply) != nil || json.Unmarshal(log.Bytes(), &event) != nil || reply["run_id"] != event["run_id"] || len(reply["run_id"].(string)) != 32 || event["operation"] != "osm_regional_staging" || event["stage"] != "arguments" || event["elapsed_seconds"] == nil || event["error_kind"] == nil || strings.Contains(out.String()+log.String(), "canary") {
		t.Fatal("diagnostic contract")
	}
}
