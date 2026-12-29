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

	"github.com/jackc/pgx/v5"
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
func (s Store) CollectGenerated(parent context.Context, root *os.Root, policy GCPolicy, log *slog.Logger) (GCResult, error) {
	started := time.Now()
	if log == nil {
		log = slog.Default()
	}
	g := &generatedSweep{root: root, policy: policy, stage: "policy", cause: "invalid_policy", protected: map[string]bool{},
		result: GCResult{Retained: []string{}, Eligible: []string{}, Deleted: []string{}}}
	var entropy [16]byte
	if _, err := rand.Read(entropy[:]); err != nil {
		return g.result, access.ErrUnavailable
	}
	err := g.run(parent, s)
	if err != nil {
		log.Error("release_gc_failed", "operation", "release_generated_gc", "stage", g.stage, "run_id", hex.EncodeToString(entropy[:]), "duration_seconds", time.Since(started).Seconds(), "error_kind", g.cause, "deleted_files", len(g.result.Deleted))
	}
	return g.result, err
}

const generatedMarkerName = ".maps-generated-payloads"

// generatedSweep is one collection over one marked cache of payload copies.
type generatedSweep struct {
	root         *os.Root
	policy       GCPolicy
	stage, cause string          // named by the log line of a failure
	protected    map[string]bool // hashes that a registered descriptor names
	eligible     []generatedFile
	bytes        int64
	result       GCResult
}
type generatedFile struct {
	hash string
	info os.FileInfo
}

func (f generatedFile) name() string { return f.hash + ".blob" }

// failed names the cause for the log and answers with err.
func (g *generatedSweep) failed(cause string, err error) error {
	g.cause = cause
	return err
}

func (g *generatedSweep) run(parent context.Context, s Store) error {
	if !s.Engineering || g.root == nil || s.DB == nil || g.policy.Before.IsZero() || g.policy.MaxBytes < 1 || g.policy.MaxBytes > MaxGCFiles*MaxPayloadBytes {
		return ErrInput
	}
	ctx, cancel := context.WithTimeout(parent, 6*time.Second)
	defer cancel()
	g.stage, g.cause = "registry", "registry_unavailable"
	tx, err := s.DB.Begin(ctx)
	if err != nil {
		return access.ErrUnavailable
	}
	defer pgtx.Rollback(tx)
	if err = g.fence(ctx, tx); err != nil {
		return err
	}
	if err = g.readReferences(ctx, tx); err != nil {
		return err
	}
	g.stage, g.cause = "inventory", "invalid_cache"
	entries, err := g.listCache()
	if err != nil {
		return err
	}
	// Validate the entire selection before any filesystem mutation. A bad file
	// or budget cannot produce an apparently successful partial sweep.
	for _, entry := range entries {
		if ctx.Err() != nil {
			return g.failed("cancelled", access.ErrUnavailable)
		}
		if entry.Name() == generatedMarkerName {
			continue
		}
		if err = g.selectFile(entry.Name()); err != nil {
			return err
		}
	}
	g.stage, g.cause = "remove", "file_changed"
	for _, file := range g.eligible {
		if ctx.Err() != nil {
			return g.failed("cancelled", access.ErrUnavailable)
		}
		if err = g.remove(file); err != nil {
			return err
		}
	}
	if ctx.Err() != nil {
		return g.failed("cancelled", access.ErrUnavailable)
	}
	return nil
}

// fence holds the registry still: insertion/admission changes cannot race the
// complete reference snapshot and file effects. Publication of an existing
// descriptor remains safe because every registered payload is protected,
// regardless of state.
func (g *generatedSweep) fence(ctx context.Context, tx pgx.Tx) error {
	if _, err := tx.Exec(ctx, `SET LOCAL lock_timeout='2s'; SET LOCAL statement_timeout='4s'; SET LOCAL idle_in_transaction_session_timeout='8s'; LOCK TABLE platform.release_artifacts IN SHARE MODE`); err != nil {
		var pg *pgconn.PgError
		if errors.As(err, &pg) && pg.Code == "42501" {
			g.cause = "registry_denied"
		}
		return access.ErrUnavailable
	}
	var databaseNow time.Time
	if err := tx.QueryRow(ctx, `SELECT clock_timestamp()`).Scan(&databaseNow); err != nil {
		return access.ErrUnavailable
	}
	if g.policy.Before.After(databaseNow) {
		g.stage = "policy"
		return g.failed("future_cutoff", ErrInput)
	}
	return nil
}

func (g *generatedSweep) readReferences(ctx context.Context, tx pgx.Tx) error {
	rows, err := tx.Query(ctx, `SELECT sha256,document,payload_sha256 FROM platform.release_artifacts LIMIT 4097`)
	if err != nil {
		return access.ErrUnavailable
	}
	defer rows.Close()
	count := 0
	for rows.Next() {
		var hash, payload string
		var raw []byte
		if rows.Scan(&hash, &raw, &payload) != nil {
			return access.ErrUnavailable
		}
		count++
		if count > MaxGCReferences {
			return g.failed("reference_limit", ErrQuota)
		}
		a, err := DecodeArtifact(raw)
		if err != nil || digest.Hex(raw) != hash || a.PayloadSHA256 != payload {
			return g.failed("reference_integrity", ErrCompatibility)
		}
		g.protected[hash], g.protected[payload] = true, true
	}
	if rows.Err() != nil {
		return access.ErrUnavailable
	}
	return nil
}

func (g *generatedSweep) listCache() ([]os.DirEntry, error) {
	marker, err := g.root.Lstat(generatedMarkerName)
	if err != nil || !marker.Mode().IsRegular() || marker.Size() != int64(len(GeneratedCacheMarker)) {
		return nil, ErrInput
	}
	raw, err := g.root.ReadFile(generatedMarkerName)
	if err != nil || string(raw) != GeneratedCacheMarker {
		return nil, ErrInput
	}
	dir, err := g.root.Open(".")
	if err != nil {
		return nil, ErrInput
	}
	defer dir.Close()
	entries, err := dir.ReadDir(MaxGCFiles + 2)
	if err != nil && err != io.EOF || len(entries) > MaxGCFiles+1 {
		return nil, g.failed("file_limit", ErrQuota)
	}
	return entries, nil
}

// selectFile verifies one payload copy and keeps it if anything registered names it or it is too new.
func (g *generatedSweep) selectFile(name string) error {
	file := generatedFile{hash: strings.TrimSuffix(name, ".blob")}
	info, err := g.root.Lstat(name)
	if !hashPattern.MatchString(file.hash) || name != file.name() || err != nil || !info.Mode().IsRegular() || info.Size() < 1 || info.Size() > MaxPayloadBytes {
		return ErrInput
	}
	file.info = info
	f, err := g.root.Open(name)
	if err != nil {
		return ErrInput
	}
	defer f.Close()
	opened, statErr := f.Stat()
	raw, readErr := io.ReadAll(io.LimitReader(f, MaxPayloadBytes+1))
	if statErr != nil || !os.SameFile(info, opened) || readErr != nil || int64(len(raw)) != info.Size() || digest.Hex(raw) != file.hash {
		return g.failed("payload_integrity", ErrCompatibility)
	}
	if g.protected[file.hash] || !info.ModTime().Before(g.policy.Before) {
		g.result.Retained = append(g.result.Retained, file.hash)
		return nil
	}
	g.bytes += info.Size()
	if g.bytes > g.policy.MaxBytes {
		return g.failed("byte_limit", ErrQuota)
	}
	g.eligible = append(g.eligible, file)
	g.result.Eligible = append(g.result.Eligible, file.hash)
	return nil
}

func (g *generatedSweep) remove(file generatedFile) error {
	now, err := g.root.Lstat(file.name())
	if err != nil || !now.Mode().IsRegular() || !os.SameFile(now, file.info) || now.Size() != file.info.Size() || !now.ModTime().Equal(file.info.ModTime()) {
		return ErrCompatibility
	}
	if g.policy.DryRun {
		return nil
	}
	if g.root.Remove(file.name()) != nil {
		return g.failed("remove_unavailable", access.ErrUnavailable)
	}
	g.result.Deleted = append(g.result.Deleted, file.hash)
	g.result.Bytes += file.info.Size()
	return nil
}
