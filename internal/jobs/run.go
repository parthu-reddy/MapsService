package jobs

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strings"
	"syscall"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/digest"
)

// Version pins the job adapter/config independently of data and release IDs.
const Version = "geojson-staging-job-v1"

type Config struct {
	Workspace, Owner, Release, SourceRoot, Manifest, Format, Compression string
	ScratchBytes                                                         int64
	ParseTimeout                                                         time.Duration
	// Steps pauses after this many newly accepted checkpoints; zero means all.
	Steps   int
	Connect func(context.Context) (*pgx.Conn, error)
}

func (c Config) configSHA() string {
	raw, _ := json.Marshal([]string{Version, c.Format, c.Compression})
	return digest.Hex(raw)
}

func persist(r *os.Root, s *State, status, reason string) error {
	if s.Event >= MaxEvents {
		return fault(429, "HISTORY_QUOTA")
	}
	before := *s
	s.Event++
	s.Status = status
	s.Reason = reason
	s.UpdatedAt = time.Now().UTC().Format(time.RFC3339Nano)
	used, err := diskUsage(r)
	if err != nil {
		return err
	}
	if used > s.PeakScratch {
		s.PeakScratch = used
	}
	// Exact logical bytes, including this event's own encoded counters. A
	// short fixed point handles decimal digit growth without estimating size.
	var raw []byte
	for n := 0; n < 8; n++ {
		raw, _ = json.Marshal(s)
		total := before.TotalWritten + int64(len(raw))
		peak := before.PeakScratch
		if used+int64(len(raw)) > peak {
			peak = used + int64(len(raw))
		}
		if s.TotalWritten == total && s.PeakScratch == peak {
			break
		}
		s.TotalWritten = total
		s.PeakScratch = peak
	}
	raw, _ = json.Marshal(s)
	err = atomicWrite(r, fmt.Sprintf("event-%03d.json", s.Event), raw, s.ScratchLimit)
	if err != nil {
		s.Event--
		s.TotalWritten = before.TotalWritten
		s.PeakScratch = before.PeakScratch
	}
	return err
}

func safeReason(err error) string {
	var i *ingestion.Issue
	if errors.As(err, &i) {
		return i.Code
	}
	if errors.Is(err, syscall.ENOSPC) {
		return "SCRATCH_FULL"
	}
	return "JOB_UNAVAILABLE"
}

// source verifies an immutable acquired object without parsing it. Rechecking
// bytes on a resume is an integrity guard, not replay of a completed import.
func source(c Config) ([]byte, *os.Root, ingestion.Manifest, error) {
	var m ingestion.Manifest
	r, err := os.OpenRoot(c.SourceRoot)
	if err != nil {
		return nil, nil, m, fault(400, "SOURCE_UNAVAILABLE")
	}
	raw, err := readRegular(r, c.Manifest, ingestion.ManifestLimit)
	if err == nil {
		m, err = ingestion.LoadManifest(raw)
	}
	if err != nil || m.Bytes > ingestion.AcquiredLimit {
		r.Close()
		return nil, nil, m, fault(400, "INVALID_MANIFEST")
	}
	body, err := readRegular(r, m.OriginalURI, ingestion.AcquiredLimit)
	if err != nil || int64(len(body)) != m.Bytes || digest.Hex(body) != m.SHA256 {
		r.Close()
		return nil, nil, m, fault(400, "HASH_MISMATCH")
	}
	return raw, r, m, nil
}

func Run(ctx context.Context, c Config) (state State, returned error) {
	return run(ctx, c, nil)
}

// observeCheckpoint is an internal test seam after the durable checkpoint write.
// The public worker always passes nil and exposes no fault-control option.
func run(ctx context.Context, c Config, observeCheckpoint func(string)) (state State, returned error) {
	if c.ScratchBytes == 0 {
		c.ScratchBytes = DefaultScratch
	}
	if c.ParseTimeout == 0 {
		c.ParseTimeout = 5 * time.Second
	}
	if c.ParseTimeout < 0 || c.ParseTimeout > 20*time.Second {
		return state, fault(400, "INVALID_ARGUMENT")
	}
	if c.ScratchBytes < 131072 || c.ScratchBytes > MaxScratch || c.Steps < 0 || c.Steps > 3 || c.Connect == nil {
		return state, fault(400, "INVALID_ARGUMENT")
	}
	root, err := openWorkspace(c.Workspace, c.Owner)
	if err != nil {
		return state, err
	}
	defer root.Close()
	r, lock, err := openCandidate(root, c.Release, true)
	if err != nil {
		return state, err
	}
	defer r.Close()
	defer unlock(lock)
	state, err = readState(r)
	if err != nil {
		return state, err
	}
	raw, input, m, err := source(c)
	if err != nil {
		return state, err
	}
	defer input.Close()
	id := digest.Hex([]byte(c.Release + "\n" + digest.Hex(raw) + "\n" + m.SHA256 + "\n" + c.configSHA()))
	if state.Event > 0 && (state.ID != id || state.Owner != c.Owner || state.ScratchLimit != c.ScratchBytes) {
		return state, fault(409, "JOB_IDENTITY_CONFLICT")
	}
	if state.Status == "succeeded" {
		return state, nil
	}
	if state.Status == "cleaned" {
		return state, fault(409, "CANDIDATE_CLEANED")
	}
	if state.Attempts >= MaxAttempts {
		return state, fault(429, "RETRY_QUOTA")
	}
	var slot *os.File
	for n := 0; n < MaxWorkers; n++ {
		slot, err = lockFile(root, fmt.Sprintf("slot-%d.lock", n))
		if err == nil {
			break
		}
		var i *ingestion.Issue
		if !errors.As(err, &i) || i.Code != "JOB_BUSY" {
			return state, err
		}
	}
	if slot == nil {
		return state, fault(429, "WORKER_QUOTA")
	}
	defer unlock(slot)
	if state.Event == 0 {
		state = State{Version: 1, ID: id, Release: c.Release, Owner: c.Owner, ManifestSHA: digest.Hex(raw), SourceSHA: m.SHA256, ConfigSHA: c.configSHA(), ScratchLimit: c.ScratchBytes}
	}
	// A previous process may have died during a write or with its diagnostic
	// reserve allocated. Reclaim only these unaccepted, fixed scratch names.
	for _, name := range []string{"reserve.bin", "write.tmp"} {
		if err = r.Remove(name); err != nil && !errors.Is(err, os.ErrNotExist) {
			return state, err
		}
	}
	if state.Status == "running" {
		if err = persist(r, &state, "interrupted", "PREVIOUS_WORKER_EXITED"); err != nil {
			return state, err
		}
	}
	state.Attempts++
	if err = persist(r, &state, "running", ""); err != nil {
		return state, err
	}
	defer func() {
		if used, err := diskUsage(r); err == nil && used > state.PeakScratch {
			state.PeakScratch = used
		}
		if info, err := r.Lstat("write.tmp"); err == nil && info.Mode().IsRegular() {
			state.TotalWritten += info.Size()
		}
		_ = r.Remove("reserve.bin")
		if returned == nil {
			return
		}
		status, reason := "failed", safeReason(returned)
		if ctx.Err() != nil {
			status = "cancelled"
			reason = "CANCELLED"
			if errors.Is(ctx.Err(), context.DeadlineExceeded) {
				reason = "TIMEOUT"
			}
			returned = fault(408, reason)
		} else if errors.Is(returned, syscall.ENOSPC) {
			returned = fault(503, "SCRATCH_FULL")
		}
		// Free both reserved diagnostic space and any partial temp before the
		// final status. Failure to retain status is returned explicitly.
		_ = r.Remove("write.tmp")
		if err := persist(r, &state, status, reason); err != nil {
			returned = fault(503, "CHECKPOINT_WRITE_FAILED")
		}
	}()
	if err = r.Remove("reserve.bin"); err != nil && !errors.Is(err, os.ErrNotExist) {
		return state, err
	}
	if err = atomicWrite(r, "reserve.bin", make([]byte, ReserveBytes), c.ScratchBytes); err != nil {
		return state, err
	}
	state.TotalWritten += ReserveBytes
	steps := 0
	checkpoint := func(name string) error {
		previous := state.Checkpoint
		state.Checkpoint = name
		if err := persist(r, &state, "running", ""); err != nil {
			state.Checkpoint = previous
			return err
		}
		steps++
		if observeCheckpoint != nil {
			observeCheckpoint(name)
		}
		return nil
	}
	pause := func() bool { return c.Steps > 0 && steps >= c.Steps }
	if err = ctx.Err(); err != nil {
		return state, err
	}
	if state.Checkpoint == "" {
		if err = checkpoint("acquired"); err != nil {
			return state, err
		}
		if pause() {
			err = persist(r, &state, "paused", "STEP_BUDGET")
			return state, err
		}
	}
	var object ingestion.Object
	if state.Checkpoint == "acquired" {
		if err = persist(r, &state, "running", "PARSING"); err != nil {
			return state, err
		}
		observed := ingestion.Observation{}
		parseCtx, stopParsing := context.WithTimeout(ctx, c.ParseTimeout)
		defer stopParsing()
		parsed, err := ingestion.Validate(parseCtx, input, raw, c.Format, c.Compression, &observed)
		state.ParserStages = observed.Stages
		if parseCtx.Err() != nil {
			return state, fault(408, "PARSER_TIMEOUT")
		}
		if err != nil {
			return state, err
		}
		body, err := json.Marshal(parsed)
		if err != nil {
			return state, err
		}
		if parseCtx.Err() != nil {
			return state, fault(408, "PARSER_TIMEOUT")
		}
		if err = atomicWrite(r, "parsed.json", body, c.ScratchBytes); err != nil {
			return state, err
		}
		state.TotalWritten += int64(len(body))
		state.ParsedSHA = digest.Hex(body)
		if err = checkpoint("parsed"); err != nil {
			return state, err
		}
		if pause() {
			err = persist(r, &state, "paused", "STEP_BUDGET")
			return state, err
		}
	}
	body, err := readRegular(r, "parsed.json", MaxScratch)
	if err != nil || digest.Hex(body) != state.ParsedSHA || json.Unmarshal(body, &object) != nil || object.ManifestSHA != state.ManifestSHA || object.Manifest.SHA256 != state.SourceSHA {
		return state, fault(409, "CHECKPOINT_CORRUPT")
	}
	if err = ctx.Err(); err != nil {
		return state, err
	}
	conn, err := c.Connect(ctx)
	if err != nil {
		return state, fault(503, "DATABASE_UNAVAILABLE")
	}
	defer func() {
		end, cancel := context.WithTimeout(context.Background(), time.Second)
		defer cancel()
		_ = conn.Close(end)
	}()
	state.OutputSHA, err = stage(ctx, conn, c.Release, &object)
	if err != nil {
		return state, err
	}
	if state.Checkpoint != "staged" {
		if err = checkpoint("staged"); err != nil {
			return state, err
		}
	}
	err = persist(r, &state, "succeeded", "")
	return state, err
}

// Database session locking also serializes different worker hosts/workspaces.
// The database object commit is reconciled after a lost checkpoint/response.
// This adapter never updates/deletes candidate features or any serving tables.
func stage(ctx context.Context, conn *pgx.Conn, release string, object *ingestion.Object) (string, error) {
	var locked bool
	if err := conn.QueryRow(ctx, `SELECT pg_try_advisory_lock(hashtextextended($1,74281))`, release).Scan(&locked); err != nil {
		return "", err
	}
	if !locked {
		return "", fault(409, "JOB_BUSY")
	}
	defer func() {
		end, cancel := context.WithTimeout(context.Background(), time.Second)
		defer cancel()
		_, _ = conn.Exec(end, `SELECT pg_advisory_unlock(hashtextextended($1,74281))`, release)
	}()
	var equalObject bool
	err := conn.QueryRow(ctx, `SELECT source_sha256=$3 AND manifest_sha256=$4 AND original_uri=$5 AND source_srid=$6 AND synthetic=$7 AND feature_count=$8 AND NOT production_admitted FROM ingest.objects WHERE release_id=$1 AND source_id=$2`, release, object.Manifest.SourceID, object.Manifest.SHA256, object.ManifestSHA, object.Manifest.OriginalURI, object.SRID, object.Manifest.Synthetic, len(object.Features)).Scan(&equalObject)
	if errors.Is(err, pgx.ErrNoRows) {
		if err = ingestion.Stage(ctx, conn, release, object); err != nil {
			return "", err
		}
	} else if err != nil {
		return "", err
	} else if !equalObject {
		return "", fault(409, "STAGING_CONFLICT")
	}
	var count int
	if err = conn.QueryRow(ctx, `SELECT count(*) FROM ingest.features WHERE release_id=$1 AND source_id=$2`, release, object.Manifest.SourceID).Scan(&count); err != nil {
		return "", err
	}
	if count != len(object.Features) {
		return "", fault(409, "STAGING_CONFLICT")
	}
	// Confirm every persisted source feature before acknowledging a previous
	// commit. An equal row count is insufficient to prove idempotent contents.
	for i, f := range object.Features {
		var equal bool
		err = conn.QueryRow(ctx, `SELECT source_geometry=$4::jsonb AND properties=$5::jsonb AND public.ST_AsEWKB(canonical)=public.ST_AsEWKB(public.ST_Transform(public.ST_SetSRID(public.ST_GeomFromGeoJSON($4::text),$6),4326)) FROM ingest.features WHERE release_id=$1 AND source_id=$2 AND ordinal=$3`, release, object.Manifest.SourceID, i, string(f.Geometry), string(f.Properties), object.SRID).Scan(&equal)
		if err != nil || !equal {
			return "", fault(409, "STAGING_CONFLICT")
		}
	}
	var projection string
	err = conn.QueryRow(ctx, `SELECT jsonb_agg(jsonb_build_array(ordinal,source_geometry,properties,encode(public.ST_AsEWKB(canonical),'hex')) ORDER BY ordinal)::text FROM ingest.features WHERE release_id=$1 AND source_id=$2`, release, object.Manifest.SourceID).Scan(&projection)
	if err != nil {
		return "", err
	}
	return digest.Hex([]byte(projection)), nil
}

func Inspect(workspace, owner, release string) (State, error) {
	r, err := openWorkspace(workspace, owner)
	if err != nil {
		return State{}, err
	}
	defer r.Close()
	c, lock, err := openCandidate(r, release, false)
	if err != nil {
		return State{}, err
	}
	defer c.Close()
	defer unlock(lock)
	return readState(c)
}

// Cleanup is allowlisted and intentionally retains all checkpoint/history
// evidence. It removes only scratch of failed/cancelled inactive jobs, without
// SQL deletes, recursive removal, original-object or serving-path access.
func Cleanup(workspace, owner, release string) (State, error) {
	r, err := openWorkspace(workspace, owner)
	if err != nil {
		return State{}, err
	}
	defer r.Close()
	c, lock, err := openCandidate(r, release, false)
	if err != nil {
		return State{}, err
	}
	defer c.Close()
	defer unlock(lock)
	s, err := readState(c)
	if err != nil {
		return s, err
	}
	if s.Owner != owner || s.Release != release || (s.Status != "failed" && s.Status != "cancelled") {
		return s, fault(409, "CLEANUP_INELIGIBLE")
	}
	f, err := c.Open(".")
	if err != nil {
		return s, err
	}
	entries, err := f.ReadDir(-1)
	f.Close()
	if err != nil {
		return s, err
	}
	for _, entry := range entries {
		name := entry.Name()
		info, err := c.Lstat(name)
		if err != nil || !info.Mode().IsRegular() || !(name == "parsed.json" || name == "write.tmp" || name == "reserve.bin" || name == "job.lock" || strings.HasPrefix(name, "event-")) {
			return s, fault(409, "UNSAFE_WORKSPACE")
		}
	}
	for _, name := range []string{"parsed.json", "write.tmp", "reserve.bin"} {
		if err := c.Remove(name); err != nil && !errors.Is(err, os.ErrNotExist) {
			return s, err
		}
	}
	err = persist(c, &s, "cleaned", "FAILED_INACTIVE_SCRATCH_ONLY")
	return s, err
}
