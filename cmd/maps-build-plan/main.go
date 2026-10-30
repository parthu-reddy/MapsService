// maps-build-plan performs a read-only disk planning check. It never starts a job.
package main

import (
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"flag"
	"io"
	"math"
	"os"
	"path/filepath"
	"syscall"
	"time"

	"mapsservice.local/maps/internal/buildplan"
)

func openCanonical(path string, directory bool) (*os.File, error) {
	if !filepath.IsAbs(path) || filepath.Clean(path) != path {
		return nil, buildplan.ErrPlan
	}
	resolved, err := filepath.EvalSymlinks(path)
	if err != nil || resolved != path {
		return nil, buildplan.ErrPlan
	}
	f, err := os.OpenFile(path, os.O_RDONLY|syscall.O_NOFOLLOW|syscall.O_NONBLOCK, 0)
	if err != nil {
		return nil, buildplan.ErrPlan
	}
	info, err := f.Stat()
	if err != nil || directory && !info.IsDir() || !directory && (!info.Mode().IsRegular() || info.Size() < 1 || info.Size() > buildplan.MaxPlanBytes) {
		f.Close()
		return nil, buildplan.ErrPlan
	}
	return f, nil
}

func run(args []string, out, logs io.Writer) int {
	started := time.Now()
	var random [16]byte
	if _, err := rand.Read(random[:]); err != nil {
		return 1
	}
	runID := hex.EncodeToString(random[:])
	stage := "arguments"
	fail := func(cause string) int {
		_ = json.NewEncoder(logs).Encode(map[string]any{"operation": "national_disk_preflight", "stage": stage, "run_id": runID, "elapsed_seconds": time.Since(started).Seconds(), "error_kind": cause})
		_ = json.NewEncoder(out).Encode(map[string]any{"status": "rejected", "run_id": runID, "cause": cause, "launch_authorized": false})
		return 1
	}
	f := flag.NewFlagSet("maps-build-plan", flag.ContinueOnError)
	f.SetOutput(io.Discard)
	var planPath, expected, filesystem string
	f.StringVar(&planPath, "plan", "", "absolute canonical storage plan file")
	f.StringVar(&expected, "plan-sha256", "", "exact reviewed plan hash")
	f.StringVar(&filesystem, "filesystem", "", "existing canonical output filesystem directory")
	if f.Parse(args) != nil || f.NArg() != 0 {
		return fail("invalid_arguments")
	}
	digest, err := hex.DecodeString(expected)
	if err != nil || len(digest) != 32 || hex.EncodeToString(digest) != expected {
		return fail("invalid_plan_hash")
	}
	stage = "read_plan"
	file, err := openCanonical(planPath, false)
	if err != nil {
		return fail("plan_unavailable")
	}
	defer file.Close()
	raw, err := io.ReadAll(io.LimitReader(file, buildplan.MaxPlanBytes+1))
	if err != nil || len(raw) > buildplan.MaxPlanBytes {
		return fail("plan_unavailable")
	}
	stage = "verify_plan"
	hash := sha256.Sum256(raw)
	if hex.EncodeToString(hash[:]) != expected {
		return fail("plan_hash_mismatch")
	}
	plan, err := buildplan.Decode(raw)
	if err != nil {
		return fail("invalid_plan")
	}
	stage = "observe_filesystem"
	dir, err := openCanonical(filesystem, true)
	if err != nil {
		return fail("filesystem_unavailable")
	}
	defer dir.Close()
	var disk syscall.Statfs_t
	if syscall.Fstatfs(int(dir.Fd()), &disk) != nil || disk.Bsize <= 0 || uint64(disk.Bavail) > math.MaxInt64/uint64(disk.Bsize) {
		return fail("filesystem_measurement_unavailable")
	}
	available := int64(uint64(disk.Bavail) * uint64(disk.Bsize))
	stage = "evaluate"
	assessment, err := buildplan.Assess(plan, available)
	if err != nil {
		return fail("invalid_storage_arithmetic")
	}
	status := "estimates_complete"
	if len(assessment.Missing) != 0 {
		status = "estimates_incomplete"
	}
	result := struct {
		Status     string               `json:"status"`
		RunID      string               `json:"run_id"`
		PlanSHA256 string               `json:"plan_sha256"`
		Assessment buildplan.Assessment `json:"assessment"`
	}{status, runID, expected, assessment}
	if json.NewEncoder(out).Encode(result) != nil {
		return fail("output_unavailable")
	}
	_ = json.NewEncoder(logs).Encode(map[string]any{"operation": "national_disk_preflight", "stage": "complete", "run_id": runID, "elapsed_seconds": time.Since(started).Seconds(), "result": status})
	return 0
}

func main() { os.Exit(run(os.Args[1:], os.Stdout, os.Stderr)) }
