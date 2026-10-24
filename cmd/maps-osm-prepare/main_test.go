package main

import (
	"bytes"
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
