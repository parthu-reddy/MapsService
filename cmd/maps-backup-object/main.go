// maps-backup-object seals/opens explicitly owned inactive backup objects.
// No database, publication, key provisioning or HTTP service is activated.
package main

import (
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"flag"
	"io"
	"os"
	"path/filepath"
	"time"

	"mapsservice.local/maps/internal/backupobject"
)

func run(args []string, out io.Writer) int {
	started := time.Now()
	id := make([]byte, 16)
	rand.Read(id)
	stage := "arguments"
	report := func(code string, status string) int {
		json.NewEncoder(out).Encode(map[string]any{"operation": "backup_object", "stage": stage, "run_id": hex.EncodeToString(id), "duration_seconds": time.Since(started).Seconds(), "error_kind": code, "status": status, "activated": false})
		if code == "none" {
			return 0
		}
		return 1
	}
	f := flag.NewFlagSet("maps-backup-object", flag.ContinueOnError)
	f.SetOutput(io.Discard)
	var input, output, keyfile, context, expected string
	f.StringVar(&input, "input", "", "")
	f.StringVar(&output, "output", "", "")
	f.StringVar(&keyfile, "key-file", "", "")
	f.StringVar(&context, "context", "", "")
	f.StringVar(&expected, "expected-sha256", "", "")
	if f.Parse(args) != nil || f.NArg() != 1 || (f.Arg(0) != "seal" && f.Arg(0) != "open") || input == "" || output == "" {
		return report("invalid_arguments", "rejected")
	}
	stage = "private_key"
	info, e := os.Lstat(keyfile)
	if e != nil || !info.Mode().IsRegular() || info.Mode().Perm()&0077 != 0 || info.Size() != 32 {
		return report("key_unavailable", "rejected")
	}
	keyHandle, e := os.Open(keyfile)
	if e != nil {
		return report("key_unavailable", "rejected")
	}
	actual, e := keyHandle.Stat()
	if e != nil || !os.SameFile(info, actual) {
		keyHandle.Close()
		return report("key_unavailable", "rejected")
	}
	key, e := io.ReadAll(io.LimitReader(keyHandle, 33))
	keyHandle.Close()
	if e != nil || len(key) != 32 {
		return report("key_unavailable", "rejected")
	}
	defer clear(key)
	stage = "new_output"
	parent, e := filepath.EvalSymlinks(filepath.Dir(output))
	abs, e2 := filepath.Abs(filepath.Dir(output))
	if e != nil || e2 != nil || parent != abs {
		return report("output_refused", "rejected")
	}
	if _, e = os.Lstat(output); !os.IsNotExist(e) {
		return report("output_refused", "rejected")
	}
	stage = "read_object"
	info, e = os.Lstat(input)
	if e != nil || !info.Mode().IsRegular() || info.Size() > backupobject.MaxObject+(1<<20) {
		return report("object_unavailable", "rejected")
	}
	source, e := os.Open(input)
	if e != nil {
		return report("object_unavailable", "rejected")
	}
	defer source.Close()
	if actual, e = source.Stat(); e != nil || !os.SameFile(info, actual) {
		return report("object_unavailable", "rejected")
	}
	target, e := os.CreateTemp(parent, ".backup-partial-")
	if e != nil {
		return report("output_refused", "rejected")
	}
	defer target.Close()
	defer os.Remove(target.Name())
	stage = "authenticate"
	hash := sha256.New()
	if f.Arg(0) == "seal" {
		e = backupobject.Seal(source, target, key, context)
	} else {
		want, err := hex.DecodeString(expected)
		if err != nil || len(want) != 32 {
			return report("expected_digest_required", "rejected")
		}
		e = backupobject.Open(io.TeeReader(source, hash), target, key, context)
		if hex.EncodeToString(hash.Sum(nil)) != expected {
			return report("object_integrity", "rejected")
		}
	}
	if e != nil {
		return report("object_integrity", "rejected")
	}
	stage = "commit_new_output"
	if target.Sync() != nil || target.Close() != nil {
		return report("output_refused", "rejected")
	}
	if os.Link(target.Name(), output) != nil {
		return report("output_refused", "rejected")
	}
	dir, e := os.Open(parent)
	if e != nil {
		return report("output_sync", "rejected")
	}
	e = dir.Sync()
	dir.Close()
	if e != nil {
		return report("output_sync", "rejected")
	}
	stage = "complete"
	return report("none", "verified_inactive_object")
}
func main() { os.Exit(run(os.Args[1:], os.Stdout)) }
