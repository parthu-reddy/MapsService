package main

import (
	"bytes"
	"strings"
	"testing"
)

func TestSafeCommandErrors(t *testing.T) {
	for _, args := range [][]string{{}, {"--dsn-file", "postgres://private-password@fixture/db"}, {"--root", "/", "--manifest", "private-payload", "--dsn-file", "private-password", "--release", "bad"}} {
		var out bytes.Buffer
		if run(args, &out) != 1 || strings.Contains(out.String(), "private-password") || strings.Contains(out.String(), "private-payload") {
			t.Fatal("unsafe error output")
		}
	}
}
