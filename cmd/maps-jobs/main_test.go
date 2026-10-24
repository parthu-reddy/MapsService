package main

import (
	"bytes"
	"strings"
	"testing"
)

func TestSafeInvalidArguments(t *testing.T) {
	for _, args := range [][]string{nil, {"other"}, {"run", "--workspace", "/private/secret", "--owner", "fixture", "--timeout", "21s"}, {"init", "--owner", "bad owner", "--workspace", "/unused"}} {
		var out bytes.Buffer
		if run(args, &out) != 1 || strings.Contains(out.String(), "/private/secret") || strings.Contains(out.String(), "bad owner") {
			t.Fatal("invalid command or safe error regression")
		}
	}
}
