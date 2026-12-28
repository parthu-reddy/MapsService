// Package osmstaging owns regional inactive PostGIS candidates. It has no
// serving, publication, admission or native-engine build capability.
package osmstaging

import (
	"bufio"
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"hash"
	"io"
	"os"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/digest"
)

const Version = "regional-osm-postgis-v1"
const ChunkRows = 1000
const ChunkBytes = 4 << 20
const LineBytes = 2 << 20

type Budget struct {
	Version        string `json:"version"`
	Rows           int64  `json:"rows"`
	InputBytes     int64  `json:"input_bytes"`
	StorageBytes   int64  `json:"storage_bytes"`
	TimeoutSeconds int    `json:"timeout_seconds"`
}

func fail(code string) error {
	return &ingestion.Issue{Status: 409, Code: code, Field: "regional_staging"}
}
func LoadBudget(raw []byte) (Budget, error) {
	var b Budget
	// Flat policy fields must be unique; encoding/json otherwise accepts a
	// duplicated key with a later value, obscuring the exact reviewed budget.
	keys := json.NewDecoder(bytes.NewReader(raw))
	first, e := keys.Token()
	if e != nil || first != json.Delim('{') {
		return b, fail("INVALID_STAGING_BUDGET")
	}
	seen := map[string]bool{}
	for keys.More() {
		key, e := keys.Token()
		if e != nil {
			return b, fail("INVALID_STAGING_BUDGET")
		}
		name, ok := key.(string)
		if !ok || seen[name] {
			return b, fail("INVALID_STAGING_BUDGET")
		}
		seen[name] = true
		var value json.RawMessage
		if keys.Decode(&value) != nil {
			return b, fail("INVALID_STAGING_BUDGET")
		}
	}
	d := json.NewDecoder(io.LimitReader(bytes.NewReader(raw), ingestion.ManifestLimit+1))
	d.DisallowUnknownFields()
	if len(raw) > ingestion.ManifestLimit || d.Decode(&b) != nil || d.Decode(new(any)) != io.EOF || b.Version != Version || b.Rows < 1 || b.Rows > 2000000 || b.InputBytes < 1 || b.InputBytes > 512<<20 || b.StorageBytes < 1 || b.StorageBytes > 2<<30 || b.TimeoutSeconds < 1 || b.TimeoutSeconds > 300 {
		return b, fail("INVALID_STAGING_BUDGET")
	}
	return b, nil
}

type Result struct {
	Status             string `json:"status"`
	Features           int64  `json:"features"`
	Offset             int64  `json:"offset"`
	AccountedBytes     int64  `json:"accounted_bytes"`
	ProductionAdmitted bool   `json:"production_admitted"`
}
type checkpoint struct {
	rows, offset, storage int64
	prefix                string
	complete              bool
}
type Config struct {
	Prepared, Projected *os.Root
	Release             string
	Budget              []byte
	// Zero completes; a positive count pauses after this many committed chunks.
	Chunks  int
	Connect func(context.Context) (*pgx.Conn, error)
	Notify  func(stage string, committed int64)
}

func rollback(tx pgx.Tx) {
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()
	_ = tx.Rollback(ctx)
}
func settings(ctx context.Context, tx pgx.Tx) error {
	_, e := tx.Exec(ctx, `SET LOCAL ROLE maps_ingest; SET LOCAL search_path=pg_catalog; SET LOCAL statement_timeout='10s'; SET LOCAL lock_timeout='2s'; SET LOCAL idle_in_transaction_session_timeout='15s'`)
	return e
}
func readCheckpoint(ctx context.Context, conn *pgx.Conn, release string) (s checkpoint, err error) {
	err = conn.QueryRow(ctx, `SELECT committed_features,committed_offset,accounted_bytes,prefix_sha256,complete FROM ingest.osm_regional_jobs WHERE release_id=$1`, release).Scan(&s.rows, &s.offset, &s.storage, &s.prefix, &s.complete)
	return
}
func hashString(h hash.Hash) string { return hex.EncodeToString(h.Sum(nil)) }

type contextReader struct {
	ctx context.Context
	r   io.Reader
}

func (r contextReader) Read(p []byte) (int, error) {
	if err := r.ctx.Err(); err != nil {
		return 0, err
	}
	return r.r.Read(p)
}

func Run(ctx context.Context, c Config) (result Result, returned error) {
	b, err := LoadBudget(c.Budget)
	if err != nil {
		return result, err
	}
	if c.Prepared == nil || c.Projected == nil || c.Connect == nil || !ingestion.ReleaseID.MatchString(c.Release) || c.Chunks < 0 {
		return result, fail("INVALID_ARGUMENT")
	}
	ctx, cancel := context.WithTimeout(ctx, time.Duration(b.TimeoutSeconds)*time.Second)
	defer cancel()
	notify := func(stage string, n int64) {
		if c.Notify != nil {
			c.Notify(stage, n)
		}
	}
	notify("input", 0)
	p, err := ingestion.OpenRegionalProjection(ctx, c.Prepared, c.Projected, c.Release)
	if err != nil {
		return result, err
	}
	defer p.File.Close()
	if p.Features > b.Rows || p.Bytes > b.InputBytes {
		return result, fail("STAGING_QUOTA")
	}
	identity := digest.Hex([]byte(Version + "\n" + c.Release + "\n" + p.SHA + "\n" + digest.Hex(c.Budget)))
	notify("connect", 0)
	conn, err := c.Connect(ctx)
	if err != nil {
		return result, err
	}
	defer func() {
		cleanup, cancel := context.WithTimeout(context.Background(), time.Second)
		defer cancel()
		_ = conn.Close(cleanup)
	}()
	// A database session lock excludes workers in different processes/workspaces.
	// The dedicated connection is never returned to a pool while holding it.
	notify("ownership", 0)
	var locked bool
	if err = conn.QueryRow(ctx, `SELECT pg_catalog.pg_try_advisory_lock(pg_catalog.hashtextextended($1,4190427))`, c.Release).Scan(&locked); err != nil {
		return result, err
	}
	if !locked {
		return result, fail("WORKER_BUSY")
	}
	notify("initialize", 0)
	tx, err := conn.Begin(ctx)
	if err != nil {
		return result, err
	}
	defer rollback(tx)
	if err = settings(ctx, tx); err != nil {
		return result, err
	}
	_, err = tx.Exec(ctx, `INSERT INTO ingest.osm_regional_jobs(release_id,identity_sha256,projection_manifest,expected_features,input_bytes,max_storage_bytes,prefix_sha256) VALUES($1,$2,$3,$4,$5,$6,$7) ON CONFLICT DO NOTHING`, c.Release, identity, string(p.Manifest), p.Features, p.Bytes, b.StorageBytes, digest.Hex(""))
	if err != nil {
		return result, err
	}
	var stored string
	if err = tx.QueryRow(ctx, `SELECT identity_sha256 FROM ingest.osm_regional_jobs WHERE release_id=$1`, c.Release).Scan(&stored); err != nil {
		return result, err
	}
	if stored != identity {
		return result, fail("STAGING_CONFLICT")
	}
	if err = tx.Commit(ctx); err != nil {
		return result, err
	}
	s, err := readCheckpoint(ctx, conn, c.Release)
	if err != nil {
		return result, err
	}
	notify("checkpoint_verify", s.rows)
	// Verify all committed raw rows with bounded memory before skipping accepted
	// work. This catches duplicate/missing/changed rows without re-inserting them.
	rows, err := conn.Query(ctx, `SELECT ordinal,raw_line FROM ingest.osm_regional_features WHERE release_id=$1 ORDER BY ordinal`, c.Release)
	if err != nil {
		return result, err
	}
	h := sha256.New()
	var count, offset int64
	for rows.Next() {
		var ordinal int64
		var line string
		if err = rows.Scan(&ordinal, &line); err != nil {
			break
		}
		count++
		if ordinal != count || len(line) > LineBytes {
			err = fail("CHECKPOINT_CORRUPT")
			break
		}
		offset += int64(len(line))
		h.Write([]byte(line))
	}
	if err == nil {
		err = rows.Err()
	}
	rows.Close()
	if err != nil {
		return result, err
	}
	if count != s.rows || offset != s.offset || hashString(h) != s.prefix {
		return result, fail("CHECKPOINT_CORRUPT")
	}
	// The file is independently hashed from byte zero. Resume's accepted prefix
	// must agree with the DB checkpoint before any new chunk can commit.
	h = sha256.New()
	if _, err = io.CopyN(h, contextReader{ctx, p.File}, s.offset); err != nil {
		if ctx.Err() != nil {
			return result, ctx.Err()
		}
		return result, fail("CHECKPOINT_CORRUPT")
	}
	if hashString(h) != s.prefix {
		return result, fail("CHECKPOINT_CORRUPT")
	}
	reader := bufio.NewScanner(p.File)
	reader.Buffer(make([]byte, 64<<10), LineBytes+1)
	completedChunks := 0
	setResult := func(status string) Result { return Result{status, s.rows, s.offset, s.storage, false} }
	var chunk []string
	size := 0
	commit := func() error {
		if len(chunk) == 0 {
			return nil
		}
		notify("chunk", s.rows)
		tx, e := conn.Begin(ctx)
		if e != nil {
			return e
		}
		defer rollback(tx)
		if e = settings(ctx, tx); e != nil {
			return e
		}
		var current int64
		if e = tx.QueryRow(ctx, `SELECT committed_offset FROM ingest.osm_regional_jobs WHERE release_id=$1 AND NOT complete FOR UPDATE`, c.Release).Scan(&current); e != nil {
			return e
		}
		if current != s.offset {
			return fail("CHECKPOINT_CORRUPT")
		}
		raw, _ := json.Marshal(chunk)
		_, e = tx.Exec(ctx, `INSERT INTO ingest.osm_regional_features(release_id,ordinal,feature_id,raw_line,payload,canonical)
		 SELECT $1,$2::bigint+n,v::jsonb->>'id',v,v::jsonb,
		 CASE WHEN v::jsonb->'geometry'='null'::jsonb THEN NULL ELSE public.ST_SetSRID(public.ST_GeomFromGeoJSON((v::jsonb->'geometry')::text),4326) END
		 FROM pg_catalog.jsonb_array_elements_text($3::jsonb) WITH ORDINALITY AS x(v,n)`, c.Release, s.rows, string(raw))
		if e != nil {
			return e
		}
		var charge int64
		if e = tx.QueryRow(ctx, `SELECT COALESCE(sum(pg_catalog.pg_column_size(f)+2048),0)::bigint FROM ingest.osm_regional_features f WHERE release_id=$1 AND ordinal>$2`, c.Release, s.rows).Scan(&charge); e != nil {
			return e
		}
		if charge > b.StorageBytes-s.storage {
			return fail("STAGING_QUOTA")
		}
		next := s
		next.rows += int64(len(chunk))
		next.offset += int64(size)
		next.storage += charge
		next.prefix = hashString(h)
		if next.rows > p.Features || next.offset > p.Bytes {
			return fail("PROJECTION_MISMATCH")
		}
		_, e = tx.Exec(ctx, `UPDATE ingest.osm_regional_jobs SET committed_features=$2,committed_offset=$3,prefix_sha256=$4,accounted_bytes=$5 WHERE release_id=$1`, c.Release, next.rows, next.offset, next.prefix, next.storage)
		if e != nil {
			return e
		}
		if e = tx.Commit(ctx); e != nil {
			return e
		}
		s = next
		completedChunks++
		chunk = nil
		size = 0
		notify("checkpoint", s.rows)
		return nil
	}
	for reader.Scan() {
		if ctx.Err() != nil {
			return result, ctx.Err()
		}
		line := append(append([]byte(nil), reader.Bytes()...), '\n')
		if len(line) > LineBytes || !json.Valid(line) {
			return result, fail("PROJECTION_MISMATCH")
		}
		if size+len(line) > ChunkBytes || len(chunk) >= ChunkRows {
			if err = commit(); err != nil {
				return result, err
			}
			if c.Chunks > 0 && completedChunks >= c.Chunks {
				return setResult("paused"), nil
			}
		}
		chunk = append(chunk, string(line))
		size += len(line)
		h.Write(line)
	}
	if err = reader.Err(); err != nil {
		if errors.Is(err, bufio.ErrTooLong) {
			return result, fail("STAGING_LINE_LIMIT")
		}
		return result, err
	}
	if err = commit(); err != nil {
		return result, err
	}
	if s.rows != p.Features || s.offset != p.Bytes || hashString(h) != p.FeatureSHA {
		return result, fail("PROJECTION_MISMATCH")
	}
	notify("completion_verify", s.rows)
	after, err := ingestion.OpenRegionalProjection(ctx, c.Prepared, c.Projected, c.Release)
	if err != nil {
		return result, err
	}
	after.File.Close()
	if after.SHA != p.SHA {
		return result, fail("PROJECTION_MISMATCH")
	}
	if ctx.Err() != nil {
		return result, ctx.Err()
	}
	if !s.complete {
		tx, e := conn.Begin(ctx)
		if e != nil {
			return result, e
		}
		defer rollback(tx)
		if e = settings(ctx, tx); e != nil {
			return result, e
		}
		var count int64
		if e = tx.QueryRow(ctx, `SELECT count(*) FROM ingest.osm_regional_features WHERE release_id=$1`, c.Release).Scan(&count); e != nil {
			return result, e
		}
		if count != p.Features {
			return result, fail("CHECKPOINT_CORRUPT")
		}
		_, e = tx.Exec(ctx, `UPDATE ingest.osm_regional_jobs SET complete=true WHERE release_id=$1`, c.Release)
		if e != nil {
			return result, e
		}
		if e = tx.Commit(ctx); e != nil {
			return result, e
		}
	}
	notify("completed", s.rows)
	return setResult("staged"), nil
}

// SafeCause never exposes driver text, query arguments, paths or source values.
func SafeCause(err error) (string, string) {
	if errors.Is(err, context.Canceled) {
		return "canceled", "CANCELLED"
	}
	if errors.Is(err, context.DeadlineExceeded) {
		return "deadline_exceeded", "DEADLINE_EXCEEDED"
	}
	var i *ingestion.Issue
	if errors.As(err, &i) {
		return "invalid_or_conflicting_input", i.Code
	}
	var p *pgconn.PgError
	if errors.As(err, &p) {
		switch p.Code {
		case "53100":
			return "disk_full", "STAGING_UNAVAILABLE"
		case "57014":
			return "query_canceled", "STAGING_UNAVAILABLE"
		case "55P03":
			return "lock_timeout", "STAGING_UNAVAILABLE"
		case "23505":
			return "conflict", "STAGING_CONFLICT"
		case "23514", "22023", "XX000":
			return "invalid_geometry_or_row", "STAGING_REJECTED"
		}
	}
	return "dependency_unavailable", "STAGING_UNAVAILABLE"
}
