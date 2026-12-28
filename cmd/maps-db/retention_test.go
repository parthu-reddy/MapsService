package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"net"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"sync/atomic"
	"testing"
	"time"

	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/releases"
	"mapsservice.local/maps/internal/releasestartup"
)

const reviewedRetentionPolicy = `{"schema_version":1,"policy_id":"maps-rollback-retention-20261028","authority":"User selected 1 day and 1 prior","selected_at_utc":"2026-10-28T03:30:36Z","rollback_retention_seconds":86400,"minimum_previous_release_sets":1,"active_and_in_use_always_protected":true,"source_uploads_evidence_and_user_records_preserved":true,"production_deletion_authorized":false,"scope":"Read-only planning; native collection remains separate"}`

func TestRetentionOperatorPolicyIdentityAndPreservation(t *testing.T) {
	// Fixed reviewed-policy operands; no database or ambient environment needed.
	raw := []byte(reviewedRetentionPolicy)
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

func TestRetentionActualOperatorPrivateInputsBeforeDatabase(t *testing.T) {
	dir, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	public := filepath.Join(dir, "public")
	if err := os.Mkdir(public, 0700); err != nil {
		t.Fatal(err)
	}
	dsn := filepath.Join(public, "ACTUAL-OPERATOR-DSN")
	key := filepath.Join(dir, "PRIVATE-TLS-KEY")
	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	var connections atomic.Int32
	done := make(chan struct{})
	go func() {
		defer close(done)
		for {
			conn, err := listener.Accept()
			if err != nil {
				return
			}
			connections.Add(1)
			conn.Close()
		}
	}()
	defer func() { listener.Close(); <-done }()
	text := "postgres://operator:synthetic@" + listener.Addr().String() + "/maps?sslmode=disable&sslkey=" + url.QueryEscape(key)
	if err := os.WriteFile(dsn, []byte(text), 0600); err != nil {
		t.Fatal(err)
	}
	cfg, err := database.ToolConfig(dsn, "maps-db", true)
	if err != nil {
		t.Fatal(err)
	}
	envKey := filepath.Join(dir, "PRIVATE-ENVIRONMENT-KEY")
	t.Setenv("PGSSLKEY", envKey)
	files, err := retentionPrivateFiles(dsn, cfg)
	if err != nil {
		t.Fatal(err)
	}
	for _, want := range []string{dsn, key, envKey} {
		found := false
		for _, name := range files {
			found = found || name == want
		}
		if !found {
			t.Fatal("actual private input not protected")
		}
	}
	if _, err := retentionPrivateFiles(dsn, nil); err == nil {
		t.Fatal("missing parsed configuration accepted")
	}
	service := filepath.Join(dir, "service.conf")
	if err := os.WriteFile(service, []byte("[owned]\nsslmode=disable\n"), 0600); err != nil {
		t.Fatal(err)
	}
	serviceDSN := filepath.Join(dir, "service-dsn")
	if err := os.WriteFile(serviceDSN, []byte(text+"&service=owned&servicefile="+url.QueryEscape(service)), 0600); err != nil {
		t.Fatal(err)
	}
	serviceConfig, err := database.ToolConfig(serviceDSN, "maps-db", true)
	if err != nil {
		t.Fatal("owned service fixture", err)
	}
	if _, err := retentionPrivateFiles(serviceDSN, serviceConfig); err == nil {
		t.Fatal("indirect service private paths accepted")
	}
	t.Setenv("PGSERVICE", "owned")
	if _, err := retentionPrivateFiles(dsn, cfg); err == nil {
		t.Fatal("ambient service private paths accepted")
	}
	t.Setenv("PGSERVICE", "")
	// The owned listener records connection attempts and immediately closes;
	// it contains no database or other project's service.
	c := releasestartup.Config{Version: 1, Mode: "engineering", Listen: "127.0.0.1:8810", PublicURL: "http://127.0.0.1:8810/", WebDirectory: public,
		DatabaseFile: filepath.Join(dir, "serving-dsn"), CursorKeyFile: filepath.Join(dir, "serving-key"), DescriptorsDirectory: public, GraphDirectory: public, MapDirectory: public, AssetsDirectory: public, SearchDirectory: public, ProfileCorpusFile: filepath.Join(public, "corpus.json"), CoverageRelease: "fixture", PostalRelease: "fixture", DiscoveryRelease: "fixture"}
	configPath, policyPath := filepath.Join(dir, "native.json"), filepath.Join(dir, "policy.json")
	raw, _ := json.Marshal(c)
	if err := os.WriteFile(configPath, raw, 0600); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(policyPath, []byte(reviewedRetentionPolicy), 0600); err != nil {
		t.Fatal(err)
	}
	digest := func(raw []byte) string { h := sha256.Sum256(raw); return hex.EncodeToString(h[:]) }
	stdout, err := os.Create(filepath.Join(dir, "stdout"))
	if err != nil {
		t.Fatal(err)
	}
	stderr, err := os.Create(filepath.Join(dir, "stderr"))
	if err != nil {
		t.Fatal(err)
	}
	result := func() int {
		oldOut, oldErr := os.Stdout, os.Stderr
		os.Stdout, os.Stderr = stdout, stderr
		defer func() { os.Stdout, os.Stderr = oldOut, oldErr }()
		return runRetention(dsn, true, true, policyPath, digest([]byte(reviewedRetentionPolicy)), configPath, digest(raw), 1<<20)
	}()
	stdout.Close()
	stderr.Close()
	logs, _ := os.ReadFile(filepath.Join(dir, "stderr"))
	var event map[string]any
	if result != 1 || json.Unmarshal(logs, &event) != nil || event["stage"] != "native_private_files" || event["operation"] != "release_retention_inspection" || event["duration_seconds"] == nil || event["error_kind"] != "inspection_refused" {
		t.Fatal("private preflight did not fail safely before database", result, string(logs))
	}
	if connections.Load() != 0 {
		t.Fatal("private-file refusal attempted a database connection")
	}
	for _, canary := range []string{dsn, key, envKey, "synthetic"} {
		if strings.Contains(string(logs), canary) {
			t.Fatal("private operator input in diagnostic")
		}
	}
}
