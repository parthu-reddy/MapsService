package releases

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"io"
	"log/slog"
	"os"
	"strings"
	"time"

	"github.com/jackc/pgx/v5/pgconn"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/pgtx"
)

// GeneratedCacheMarker identifies an explicitly disposable payload cache. This
// is not the native bundle store, a source intake directory or a user-data root.
const GeneratedCacheMarker = "mapsservice-generated-release-payloads-v1\n"

const MaxGCFiles = 128
const MaxGCReferences = 4096

type GCPolicy struct {
	Before   time.Time
	MaxBytes int64
	DryRun   bool
}

type GCResult struct {
	Retained []string `json:"retained"`
	Eligible []string `json:"eligible"`
	Deleted  []string `json:"deleted"`
	Bytes    int64    `json:"deleted_bytes"`
}

// CollectGenerated collects only hash-named disposable payload copies in an
// explicitly marked, trusted host-owned cache. All registered descriptors and
// payloads are retained, even when rejected or expired. Thus active, rollback,
// candidate and old-session references cannot be weakened by this operation.
// Unknown native bundle references are outside this cache's contract.
//
// This engineering-only operation is unmounted. It does not delete registry
// rows, native graph/archive files, source objects or user records. The host
// must keep this root exclusive to immutable, generated payload copies.
// DB must be a separate operator connection; domain roles gain no GC privilege.
func (s Store) CollectGenerated(parent context.Context, root *os.Root, policy GCPolicy, log *slog.Logger) (result GCResult, err error) {
	result = GCResult{Retained: []string{}, Eligible: []string{}, Deleted: []string{}}
	started := time.Now()
	stage := "policy"
	cause := "invalid_policy"
	if log == nil {
		log = slog.Default()
	}
	var entropy [16]byte
	if _, e := rand.Read(entropy[:]); e != nil {
		return result, access.ErrUnavailable
	}
	runID := hex.EncodeToString(entropy[:])
	defer func() {
		if err != nil {
			log.Error("release_gc_failed", "operation", "release_generated_gc", "stage", stage, "run_id", runID, "duration_seconds", time.Since(started).Seconds(), "error_kind", cause, "deleted_files", len(result.Deleted))
		}
	}()
	if !s.Engineering || root == nil || s.DB == nil || policy.Before.IsZero() || policy.MaxBytes < 1 || policy.MaxBytes > MaxGCFiles*MaxPayloadBytes {
		return result, ErrInput
	}
	ctx, cancel := context.WithTimeout(parent, 6*time.Second)
	defer cancel()
	stage, cause = "registry", "registry_unavailable"
	tx, e := s.DB.Begin(ctx)
	if e != nil {
		return result, access.ErrUnavailable
	}
	defer pgtx.Rollback(tx)
	// Registry insertion/admission changes cannot race the complete reference
	// snapshot and file effects. Publication of an existing descriptor remains
	// safe because every registered payload is protected, regardless of state.
	if _, e = tx.Exec(ctx, `SET LOCAL lock_timeout='2s'; SET LOCAL statement_timeout='4s'; SET LOCAL idle_in_transaction_session_timeout='8s'; LOCK TABLE platform.release_artifacts IN SHARE MODE`); e != nil {
		var pg *pgconn.PgError
		if errors.As(e, &pg) && pg.Code == "42501" {
			cause = "registry_denied"
		}
		return result, access.ErrUnavailable
	}
	var databaseNow time.Time
	if e = tx.QueryRow(ctx, `SELECT clock_timestamp()`).Scan(&databaseNow); e != nil {
		return result, access.ErrUnavailable
	}
	if policy.Before.After(databaseNow) {
		stage, cause = "policy", "future_cutoff"
		return result, ErrInput
	}
	protected := map[string]bool{}
	rows, e := tx.Query(ctx, `SELECT sha256,document,payload_sha256 FROM platform.release_artifacts LIMIT 4097`)
	if e != nil {
		return result, access.ErrUnavailable
	}
	count := 0
	for rows.Next() {
		var hash, payload string
		var raw []byte
		if rows.Scan(&hash, &raw, &payload) != nil {
			rows.Close()
			return result, access.ErrUnavailable
		}
		count++
		if count > MaxGCReferences {
			rows.Close()
			cause = "reference_limit"
			return result, ErrQuota
		}
		a, decodeErr := DecodeArtifact(raw)
		if decodeErr != nil || digest.Hex(raw) != hash || a.PayloadSHA256 != payload {
			rows.Close()
			cause = "reference_integrity"
			return result, ErrCompatibility
		}
		protected[hash], protected[payload] = true, true
	}
	e = rows.Err()
	rows.Close()
	if e != nil {
		return result, access.ErrUnavailable
	}
	stage, cause = "inventory", "invalid_cache"
	marker, e := root.Lstat(".maps-generated-payloads")
	if e != nil || !marker.Mode().IsRegular() || marker.Size() != int64(len(GeneratedCacheMarker)) {
		return result, ErrInput
	}
	markerBytes, e := root.ReadFile(".maps-generated-payloads")
	if e != nil || string(markerBytes) != GeneratedCacheMarker {
		return result, ErrInput
	}
	dir, e := root.Open(".")
	if e != nil {
		return result, ErrInput
	}
	entries, e := dir.ReadDir(MaxGCFiles + 2)
	dir.Close()
	if e != nil && e != io.EOF || len(entries) > MaxGCFiles+1 {
		cause = "file_limit"
		return result, ErrQuota
	}
	type file struct {
		name string
		info os.FileInfo
	}
	eligible := []file{}
	var bytes int64
	for _, entry := range entries {
		if ctx.Err() != nil {
			cause = "cancelled"
			return result, access.ErrUnavailable
		}
		name := entry.Name()
		if name == ".maps-generated-payloads" {
			continue
		}
		hash := strings.TrimSuffix(name, ".blob")
		info, statErr := root.Lstat(name)
		if !hashPattern.MatchString(hash) || name != hash+".blob" || statErr != nil || !info.Mode().IsRegular() || info.Size() < 1 || info.Size() > MaxPayloadBytes {
			return result, ErrInput
		}
		f, openErr := root.Open(name)
		if openErr != nil {
			return result, ErrInput
		}
		opened, statErr := f.Stat()
		raw, readErr := io.ReadAll(io.LimitReader(f, MaxPayloadBytes+1))
		f.Close()
		if statErr != nil || !os.SameFile(info, opened) || readErr != nil || int64(len(raw)) != info.Size() || digest.Hex(raw) != hash {
			cause = "payload_integrity"
			return result, ErrCompatibility
		}
		if protected[hash] || !info.ModTime().Before(policy.Before) {
			result.Retained = append(result.Retained, hash)
			continue
		}
		bytes += info.Size()
		if bytes > policy.MaxBytes {
			cause = "byte_limit"
			return result, ErrQuota
		}
		eligible = append(eligible, file{name, info})
		result.Eligible = append(result.Eligible, hash)
	}
	// Validate the entire selection before any filesystem mutation. A bad file
	// or budget cannot produce an apparently successful partial sweep.
	stage, cause = "remove", "file_changed"
	for _, item := range eligible {
		if ctx.Err() != nil {
			cause = "cancelled"
			return result, access.ErrUnavailable
		}
		now, statErr := root.Lstat(item.name)
		if statErr != nil || !now.Mode().IsRegular() || !os.SameFile(now, item.info) || now.Size() != item.info.Size() || !now.ModTime().Equal(item.info.ModTime()) {
			return result, ErrCompatibility
		}
		if !policy.DryRun {
			if e = root.Remove(item.name); e != nil {
				cause = "remove_unavailable"
				return result, access.ErrUnavailable
			}
			result.Deleted = append(result.Deleted, strings.TrimSuffix(item.name, ".blob"))
			result.Bytes += item.info.Size()
		}
	}
	if ctx.Err() != nil {
		cause = "cancelled"
		return result, access.ErrUnavailable
	}
	return result, nil
}
