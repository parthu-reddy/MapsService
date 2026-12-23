package main

import (
	"bytes"
	"context"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestRefusesBeforeWriting(t *testing.T) {
	out, e := filepath.EvalSymlinks(t.TempDir())
	if e != nil {
		t.Fatal(e)
	}
	// No PostgreSQL listens in an empty directory.
	socket := filepath.Join(out, "PRIVATE-canary")
	if e := os.Mkdir(socket, 0700); e != nil {
		t.Fatal(e)
	}
	index := filepath.Join(out, "index")
	sha := strings.Repeat("a", 64)
	valid := []string{"--socket", socket, "--source-sha256", sha, "--recipe-sha256", sha, "--output", index}
	without := func(flag string) []string {
		args := []string{}
		for i := 0; i < len(valid); i += 2 {
			if valid[i] != flag {
				args = append(args, valid[i], valid[i+1])
			}
		}
		return args
	}
	for name, c := range map[string]struct {
		args []string
		code string
	}{
		"nothing":         {nil, "INVALID_ARGUMENTS"},
		"no socket":       {without("--socket"), "INVALID_ARGUMENTS"},
		"no source":       {without("--source-sha256"), "INVALID_ARGUMENTS"},
		"no recipe":       {without("--recipe-sha256"), "INVALID_ARGUMENTS"},
		"no output":       {without("--output"), "INVALID_ARGUMENTS"},
		"extra argument":  {append(valid[:8:8], "more"), "INVALID_ARGUMENTS"},
		"a host name":     {append(without("--socket"), "--socket", "db.example"), "INVALID_ARGUMENTS"},
		"socket options":  {append(without("--socket"), "--socket", "/tmp user=postgres"), "INVALID_ARGUMENTS"},
		"short digest":    {append(without("--source-sha256"), "--source-sha256", "abc"), "INVALID_ARGUMENTS"},
		"relative output": {append(without("--output"), "--output", "index"), "INVALID_ARGUMENTS"},
		"output exists":   {append(without("--output"), "--output", socket), "OUTPUT_EXISTS"},
		"no database":     {valid, "DATABASE_UNAVAILABLE"},
	} {
		var stdout, logs bytes.Buffer
		if code := run(context.Background(), c.args, &stdout, &logs); code != 1 {
			t.Error(name, "exit", code)
		}
		var result struct{ Status, Code string }
		if json.Unmarshal(stdout.Bytes(), &result) != nil || result.Status != "rejected" || result.Code != c.code {
			t.Errorf("%s: %s", name, stdout.String())
		}
		var row map[string]any
		lines := bytes.Split(bytes.TrimSpace(logs.Bytes()), []byte("\n"))
		if json.Unmarshal(lines[len(lines)-1], &row) != nil || row["operation"] != "suggest_build" || row["stage"] == nil || row["run_id"] == nil || row["elapsed_seconds"] == nil || row["error_kind"] != c.code {
			t.Errorf("%s: log %s", name, logs.String())
		}
		if strings.Contains(logs.String()+stdout.String(), "canary") {
			t.Error(name, "printed a path")
		}
		if _, e := os.Lstat(index); !os.IsNotExist(e) {
			t.Fatal(name, "left an output directory")
		}
	}
}
