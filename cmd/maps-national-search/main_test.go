package main

import (
	"bytes"
	"context"
	"encoding/json"
	"strings"
	"testing"
)

func TestNationalCommandSafeReviewRefusal(t *testing.T) {
	for _, args := range [][]string{{}, {"--source", "PRIVATE-location-canary"}, {"--policy", "PRIVATE-canary", "--approval", "missing", "--source", "source", "--recipe", "profile", "--output", "out"}, {"--preflight", "--policy", "PRIVATE-canary", "--approval", "unused", "--source", "source", "--recipe", "profile", "--output", "out"}, {"--preflight", "--policy", "PRIVATE-canary", "--source", "source", "--recipe", "profile", "--output", "out"}} {
		var out, logs bytes.Buffer
		if run(context.Background(), args, &out, &logs) != 1 || strings.Contains(out.String()+logs.String(), "PRIVATE") {
			t.Fatal("unsafe failure", out.String(), logs.String())
		}
		var r, event map[string]any
		if json.Unmarshal(out.Bytes(), &r) != nil || json.Unmarshal(logs.Bytes(), &event) != nil || r["run_id"] != event["run_id"] || event["operation"] != "local_country_search" || event["elapsed_seconds"] == nil || event["stage"] == nil || r["activated"] != false {
			t.Fatal("missing safe correlated diagnostics")
		}
	}
}
