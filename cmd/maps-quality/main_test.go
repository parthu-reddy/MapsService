package main

import (
	"bytes"
	"strings"
	"testing"
)

func TestSafeCommandErrors(t *testing.T) {
	for _, args := range [][]string{nil, {"unknown"}, {"inspect", "--dsn-file", "postgres://do-not-print"}, {"review", "--unknown"}} {
		var out bytes.Buffer
		if run(args, &out) == 0 || !strings.Contains(out.String(), "INVALID_ARGUMENT") || strings.Contains(out.String(), "do-not-print") {
			t.Fatal("unsafe diagnostic", out.String())
		}
	}
}
