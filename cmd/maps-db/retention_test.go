package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/releases"
)

func TestRetentionOperatorPolicyIdentityAndPreservation(t *testing.T) {
	// Fixed reviewed-policy operands; no database or ambient environment needed.
	raw := []byte(`{"schema_version":1,"policy_id":"maps-rollback-retention-20261028","authority":"User selected 1 day and 1 prior","selected_at_utc":"2026-10-28T03:30:36Z","rollback_retention_seconds":86400,"minimum_previous_release_sets":1,"active_and_in_use_always_protected":true,"source_uploads_evidence_and_user_records_preserved":true,"production_deletion_authorized":false,"scope":"Read-only planning; native collection remains separate"}`)
	p, rules, err := releases.DecodeRetentionPolicy(raw)
	if err != nil || p.ID != "maps-rollback-retention-20261028" || rules.RollbackWindow != 24*time.Hour || rules.MinimumPrevious != 1 {
		t.Fatal("operator choice rejected", err)
	}
	var fields map[string]json.RawMessage
	_ = json.Unmarshal(raw, &fields)
	for _, field := range []string{"schema_version", "policy_id", "authority", "selected_at_utc", "rollback_retention_seconds", "minimum_previous_release_sets", "active_and_in_use_always_protected", "source_uploads_evidence_and_user_records_preserved", "production_deletion_authorized", "scope"} {
		saved := fields[field]
		for _, null := range []bool{false, true} {
			if null {
				fields[field] = json.RawMessage("null")
			} else {
				delete(fields, field)
			}
			candidate, _ := json.Marshal(fields)
			if _, _, err := releases.DecodeRetentionPolicy(candidate); err == nil {
				t.Fatal("missing/null policy admitted", field)
			}
			fields[field] = saved
		}
	}
	for _, change := range []struct{ from, to string }{
		{`"rollback_retention_seconds":86400`, `"rollback_retention_seconds":86401`},
		{`"rollback_retention_seconds":86400`, `"rollback_retention_seconds":0`},
		{`"minimum_previous_release_sets":1`, `"minimum_previous_release_sets":0`},
		{`"minimum_previous_release_sets":1`, `"minimum_previous_release_sets":1025`},
		{`"active_and_in_use_always_protected":true`, `"active_and_in_use_always_protected":false`},
		{`"source_uploads_evidence_and_user_records_preserved":true`, `"source_uploads_evidence_and_user_records_preserved":false`},
		{`"production_deletion_authorized":false`, `"production_deletion_authorized":true`},
		{`2026-10-28T03:30:36Z`, `2026-10-28T03:30:36+05:30`},
		{`"scope":`, `"unknown":`},
		{`"schema_version":1`, `"schema_version":1,"schema_version":1`},
	} {
		candidate := strings.Replace(string(raw), change.from, change.to, 1)
		if candidate == string(raw) {
			t.Fatal("ineffective boundary fixture")
		}
		if _, _, err := releases.DecodeRetentionPolicy([]byte(candidate)); err == nil {
			t.Fatal("unsafe/ambiguous policy admitted", change.from)
		}
	}
	dir, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	name := filepath.Join(dir, "policy.json")
	if err := os.WriteFile(name, raw, 0600); err != nil {
		t.Fatal(err)
	}
	hash := sha256.Sum256(raw)
	expected := hex.EncodeToString(hash[:])
	if _, _, err := retentionPolicy(name, expected); err != nil {
		t.Fatal("exact policy file rejected", err)
	}
	link := filepath.Join(dir, "link.json")
	if err := os.Symlink(name, link); err != nil {
		t.Fatal(err)
	}
	for _, pair := range [][2]string{{name, strings.Repeat("0", 64)}, {name, strings.ToUpper(expected)}, {link, expected}, {dir, expected}, {"policy.json", expected}} {
		if _, _, err := retentionPolicy(pair[0], pair[1]); err == nil {
			t.Fatal("untrusted policy identity admitted")
		}
	}
	if _, _, err := releases.DecodeRetentionPolicy(append(raw, []byte("{}")...)); err == nil {
		t.Fatal("trailing policy document admitted")
	}
}
