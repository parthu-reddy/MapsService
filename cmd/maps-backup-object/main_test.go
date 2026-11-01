package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"os"
	"path/filepath"
	"testing"
)

func TestObjectCLINoClobberPrivateKeysAndFailedOpen(t *testing.T) {
	dir, e := filepath.EvalSymlinks(t.TempDir())
	if e != nil {
		t.Fatal(e)
	}
	key, input, sealed, opened := filepath.Join(dir, "key"), filepath.Join(dir, "input"), filepath.Join(dir, "sealed"), filepath.Join(dir, "opened")
	os.WriteFile(key, bytes.Repeat([]byte{8}, 32), 0600)
	os.WriteFile(input, []byte("owned backup fixture"), 0600)
	var log bytes.Buffer
	seal := []string{"--input", input, "--output", sealed, "--key-file", key, "--context", "base", "seal"}
	if run(seal, &log) != 0 || run(seal, &log) == 0 {
		t.Fatal("seal/no-clobber")
	}
	raw, _ := os.ReadFile(sealed)
	h := sha256.Sum256(raw)
	args := []string{"--input", sealed, "--output", opened, "--key-file", key, "--context", "base", "--expected-sha256", hex.EncodeToString(h[:]), "open"}
	if run(args, &log) != 0 {
		t.Fatal("open")
	}
	restored, _ := os.ReadFile(opened)
	if string(restored) != "owned backup fixture" {
		t.Fatal("bytes")
	}
	os.Remove(opened)
	raw[len(raw)-1] ^= 1
	os.WriteFile(sealed, raw, 0600)
	h = sha256.Sum256(raw)
	args[len(args)-2] = hex.EncodeToString(h[:])
	if run(args, &log) == 0 {
		t.Fatal("authenticated corruption accepted")
	}
	if _, e = os.Stat(opened); !os.IsNotExist(e) {
		t.Fatal("partial output published")
	}
	os.Chmod(key, 0644)
	if run(args, &log) == 0 {
		t.Fatal("public key file")
	}
	if bytes.Contains(log.Bytes(), []byte(input)) {
		t.Fatal("input path in safe diagnostic")
	}
}
