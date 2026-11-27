// Package machinecredentials is the operator lifecycle of the internal export
// worker credential (spatial.machine_credentials, scope jobs:execute). It is an
// operator procedure run with operator database authority, never a product
// endpoint: Maps offers no machine credential to external clients (27 November
// 2026 decision). Token values are returned once and never logged or stored.
package machinecredentials

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"regexp"
	"time"

	"github.com/jackc/pgx/v5"
)

// Bounds of one rotation. The old credential keeps working for at most
// MaxOverlap after a rotation, so a worker can pick up the new value without
// a gap, and never longer.
const (
	MaxLifetime = 24 * time.Hour
	MinLifetime = time.Minute
	MaxOverlap  = 15 * time.Minute
)

var (
	ErrInput    = errors.New("MACHINE_CREDENTIAL_INPUT_INVALID")
	ErrNotFound = errors.New("MACHINE_CREDENTIAL_NOT_FOUND")
	ErrInactive = errors.New("MACHINE_CLIENT_INACTIVE")
	uuidPattern = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)
	hashPattern = regexp.MustCompile(`^[0-9a-f]{64}$`)
)

// Beginner is satisfied by *pgx.Conn and *pgxpool.Pool.
type Beginner interface {
	Begin(context.Context) (pgx.Tx, error)
}

// Rotation reports the new credential's digest and the bounded overlap.
type Rotation struct {
	Client        string    `json:"client_id"`
	TokenSHA256   string    `json:"token_sha256"`
	ExpiresAt     time.Time `json:"expires_at"`
	OverlapEndsAt time.Time `json:"overlap_ends_at"`
	RotatedOut    int64     `json:"rotated_out"`
}

func digest(token string) string { s := sha256.Sum256([]byte(token)); return hex.EncodeToString(s[:]) }

func begin(ctx context.Context, db Beginner) (pgx.Tx, error) {
	tx, err := db.Begin(ctx)
	if err != nil {
		return nil, err
	}
	if _, err = tx.Exec(ctx, `SET LOCAL lock_timeout='3s'; SET LOCAL statement_timeout='5s'`); err != nil {
		_ = tx.Rollback(ctx)
		return nil, err
	}
	return tx, nil
}

// Rotate issues one new jobs:execute credential for an active client and cuts
// every other live credential of that client to expire within overlap. The
// returned token is the only copy; the database keeps its SHA-256.
func Rotate(ctx context.Context, db Beginner, client string, lifetime, overlap time.Duration) (string, Rotation, error) {
	if !uuidPattern.MatchString(client) || lifetime < MinLifetime || lifetime > MaxLifetime || overlap < 0 || overlap > MaxOverlap || overlap >= lifetime {
		return "", Rotation{}, ErrInput
	}
	var raw [32]byte
	if _, err := rand.Read(raw[:]); err != nil {
		return "", Rotation{}, err
	}
	token := hex.EncodeToString(raw[:])
	clear(raw[:])
	tx, err := begin(ctx, db)
	if err != nil {
		return "", Rotation{}, err
	}
	defer func() { _ = tx.Rollback(context.Background()) }()
	// The client row lock serialises concurrent rotations of one client.
	var active bool
	err = tx.QueryRow(ctx, `SELECT active FROM spatial.machine_clients WHERE id=$1 FOR UPDATE`, client).Scan(&active)
	if errors.Is(err, pgx.ErrNoRows) {
		return "", Rotation{}, ErrNotFound
	}
	if err != nil {
		return "", Rotation{}, err
	}
	if !active {
		return "", Rotation{}, ErrInactive
	}
	out := Rotation{Client: client, TokenSHA256: digest(token)}
	if err = tx.QueryRow(ctx, `INSERT INTO spatial.machine_credentials(token_sha256,client_id,scope,expires_at) VALUES($1,$2,'jobs:execute',clock_timestamp()+make_interval(secs=>$3::double precision)) RETURNING expires_at`, out.TokenSHA256, client, lifetime.Seconds()).Scan(&out.ExpiresAt); err != nil {
		return "", Rotation{}, err
	}
	tag, err := tx.Exec(ctx, `UPDATE spatial.machine_credentials SET expires_at=LEAST(expires_at,clock_timestamp()+make_interval(secs=>$3::double precision)) WHERE client_id=$1 AND token_sha256<>$2 AND NOT revoked AND expires_at>clock_timestamp()`, client, out.TokenSHA256, overlap.Seconds())
	if err != nil {
		return "", Rotation{}, err
	}
	out.RotatedOut = tag.RowsAffected()
	if err = tx.QueryRow(ctx, `SELECT clock_timestamp()+make_interval(secs=>$1::double precision)`, overlap.Seconds()).Scan(&out.OverlapEndsAt); err != nil {
		return "", Rotation{}, err
	}
	if err = tx.Commit(ctx); err != nil {
		return "", Rotation{}, err
	}
	return token, out, nil
}

// Revoke ends one credential, named by its SHA-256, at once. The worker check
// reads the row on every request, so the next request is refused.
func Revoke(ctx context.Context, db Beginner, tokenSHA256 string) error {
	if !hashPattern.MatchString(tokenSHA256) {
		return ErrInput
	}
	tx, err := begin(ctx, db)
	if err != nil {
		return err
	}
	defer func() { _ = tx.Rollback(context.Background()) }()
	tag, err := tx.Exec(ctx, `UPDATE spatial.machine_credentials SET revoked=true WHERE token_sha256=$1`, tokenSHA256)
	if err != nil {
		return err
	}
	if tag.RowsAffected() != 1 {
		return ErrNotFound
	}
	return tx.Commit(ctx)
}
