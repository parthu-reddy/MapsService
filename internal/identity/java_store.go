package identity

import (
	"context"
	"crypto/cipher"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"os"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
)

// RelayState is encrypted at rest; IDs are random browser lookup digests, never
// Java credentials. Generation is compare-and-swap fencing, not cached authority.
type RelayState struct {
	Generation        string    `json:"generation"`
	Credential        string    `json:"credential"`
	CredentialExpires time.Time `json:"credential_expires"`
	Subject           string    `json:"subject"`
	SessionID         string    `json:"session_id"`
	CSRF              string    `json:"csrf"`
	Created           time.Time `json:"created"`
	Expires           time.Time `json:"expires"`
	LastActivity      time.Time `json:"last_activity"`
	PendingLogout     bool      `json:"pending_logout"`
	UpstreamRevoked   bool      `json:"upstream_revoked"`
}

// RelayStore never holds a transaction/lock across Java network I/O. The expected
// generation makes logout/refresh/activity replacement atomic across replicas.
type RelayStore interface {
	Load(context.Context, string) (RelayState, bool, error)
	Create(context.Context, string, RelayState) error
	Replace(context.Context, string, string, RelayState) (bool, error)
	Remove(context.Context, string, string) error
	Pending(context.Context, int) (map[string]RelayState, error)
	// AdmitActor returns zero when admitted, otherwise the whole seconds until
	// the actor's current fixed one-minute window resets (always at least one).
	AdmitActor(context.Context, string, string, int) (int, error)
	// AdmitHeavy is the same fixed one-minute window for a heavy-operation
	// bucket name, shared across replicas. It returns 0 when admitted.
	AdmitHeavy(context.Context, string, int) (int, error)
}

type PostgresRelayStore struct {
	pool        *pgxpool.Pool
	cipher      cipher.AEAD
	capacity    int
	keyID       string
	keys        map[string]cipher.AEAD
	writeLegacy bool
}

func protectedFile(path string, max int64) ([]byte, error) {
	file, err := os.Open(path)
	if err != nil {
		return nil, access.ErrUnavailable
	}
	defer file.Close()
	info, err := file.Stat()
	if err != nil || !info.Mode().IsRegular() || info.Mode().Perm()&0007 != 0 || info.Mode().Perm()&0020 != 0 || info.Size() > max {
		return nil, access.ErrUnavailable
	}
	data, err := io.ReadAll(io.LimitReader(file, max+1))
	if err != nil || int64(len(data)) > max {
		return nil, access.ErrUnavailable
	}
	return data, nil
}

func publicCertificateFile(path string) ([]byte, error) {
	file, err := os.Open(path)
	if err != nil {
		return nil, access.ErrUnavailable
	}
	defer file.Close()
	info, err := file.Stat()
	if err != nil || !info.Mode().IsRegular() || info.Size() > 65536 {
		return nil, access.ErrUnavailable
	}
	data, err := io.ReadAll(io.LimitReader(file, 65537))
	if err != nil || len(data) > 65536 {
		return nil, access.ErrUnavailable
	}
	return data, nil
}

// The caller supplies a dedicated bounded pool and an operator-held 32-byte key.
// Runtime credentials cannot migrate the database or mint actor/resource grants.
func NewPostgresRelayStore(pool *pgxpool.Pool, keyFile string, capacity int) (*PostgresRelayStore, error) {
	if pool == nil || capacity < 1 || capacity > 10000 {
		return nil, access.ErrUnavailable
	}
	key, err := relayCipher(keyFile)
	if err != nil {
		return nil, err
	}
	return &PostgresRelayStore{pool: pool, cipher: key, capacity: capacity}, nil
}

func (s *PostgresRelayStore) seal(id string, state RelayState) ([]byte, error) {
	plain, err := json.Marshal(state)
	if err != nil || len(plain) > 8192 {
		return nil, access.ErrUnavailable
	}
	defer func() {
		for i := range plain {
			plain[i] = 0
		}
	}()
	return s.encrypt(id, plain)
}

func (s *PostgresRelayStore) open(id, generation string, sealed []byte) (RelayState, error) {
	var state RelayState
	plain, err := s.decrypt(id, sealed)
	defer func() {
		for i := range plain {
			plain[i] = 0
		}
	}()
	if err != nil || httpapi.StrictObject(plain, &state) != nil || state.Generation != generation ||
		state.Generation == "" || (state.Credential == "" && !state.UpstreamRevoked) || (state.UpstreamRevoked && !state.PendingLogout) || len(state.Credential) > 4096 || !canonicalUUID.MatchString(state.Subject) || !canonicalUUID.MatchString(state.SessionID) ||
		len(state.CSRF) != 43 || state.Created.IsZero() || !state.CredentialExpires.After(state.Created) || !state.Expires.After(state.Created) || state.Expires.After(state.Created.Add(15*time.Minute)) || state.LastActivity.Before(state.Created) || state.LastActivity.After(state.Expires) {
		return RelayState{}, access.ErrUnavailable
	}
	return state, nil
}

func (s *PostgresRelayStore) Load(ctx context.Context, id string) (RelayState, bool, error) {
	var generation string
	var sealed []byte
	err := s.pool.QueryRow(ctx, `SELECT generation,sealed FROM platform.browser_identity_relays WHERE lookup_hash=$1 AND quarantine_cause IS NULL`, id).Scan(&generation, &sealed)
	if errors.Is(err, pgx.ErrNoRows) {
		return RelayState{}, false, nil
	}
	if err != nil {
		return RelayState{}, false, access.ErrUnavailable
	}
	state, err := s.open(id, generation, sealed)
	return state, err == nil, err
}

func (s *PostgresRelayStore) Create(ctx context.Context, id string, state RelayState) error {
	sealed, err := s.seal(id, state)
	if err != nil {
		return err
	}
	tx, err := s.pool.Begin(ctx)
	if err != nil {
		return access.ErrUnavailable
	}
	defer func() {
		cleanup, cancel := context.WithTimeout(context.Background(), 500*time.Millisecond)
		defer cancel()
		_ = tx.Rollback(cleanup)
	}()
	// Only creation is serialized, under a short database transaction. Admission is
	// global across replicas and cannot become one capacity allowance per process.
	if _, err = tx.Exec(ctx, `SET LOCAL lock_timeout='250ms'; SET LOCAL statement_timeout='500ms'`); err != nil {
		return access.ErrUnavailable
	}
	if _, err = tx.Exec(ctx, `SELECT pg_advisory_xact_lock(5573572481107611)`); err != nil {
		return access.ErrUnavailable
	}
	if _, err = tx.Exec(ctx, `DELETE FROM platform.browser_identity_relays WHERE retain_until <= clock_timestamp()`); err != nil {
		return access.ErrUnavailable
	}
	if _, err = tx.Exec(ctx, `DELETE FROM platform.browser_identity_admission WHERE window_start < clock_timestamp()-interval '1 hour'`); err != nil {
		return access.ErrUnavailable
	}
	if _, err = tx.Exec(ctx, `DELETE FROM platform.heavy_operation_admission WHERE window_start < clock_timestamp()-interval '1 hour'`); err != nil {
		return access.ErrUnavailable
	}
	var count int
	if tx.QueryRow(ctx, `SELECT count(*) FROM platform.browser_identity_relays`).Scan(&count) != nil {
		return access.ErrUnavailable
	}
	if count >= s.capacity {
		return access.ErrOverloaded
	}
	_, err = tx.Exec(ctx, `INSERT INTO platform.browser_identity_relays(lookup_hash,generation,sealed,pending_logout,retain_until) VALUES($1,$2,$3,$4,$5)`,
		id, state.Generation, sealed, state.PendingLogout, retention(state))
	if err != nil || tx.Commit(ctx) != nil {
		return access.ErrUnavailable
	}
	return nil
}

func (s *PostgresRelayStore) Replace(ctx context.Context, id, expected string, state RelayState) (bool, error) {
	sealed, err := s.seal(id, state)
	if err != nil {
		return false, err
	}
	tag, err := s.pool.Exec(ctx, `UPDATE platform.browser_identity_relays SET generation=$3,sealed=$4,pending_logout=$5,retain_until=$6,upstream_revoked=$7 WHERE lookup_hash=$1 AND generation=$2`,
		id, expected, state.Generation, sealed, state.PendingLogout, retention(state), state.UpstreamRevoked)
	if err != nil {
		return false, access.ErrUnavailable
	}
	return tag.RowsAffected() == 1, nil
}
func (s *PostgresRelayStore) Remove(ctx context.Context, id, expected string) error {
	if _, err := s.pool.Exec(ctx, `DELETE FROM platform.browser_identity_relays WHERE lookup_hash=$1 AND generation=$2`, id, expected); err != nil {
		return access.ErrUnavailable
	}
	return nil
}
func (s *PostgresRelayStore) Pending(ctx context.Context, limit int) (map[string]RelayState, error) {
	ctx = javaContext(ctx)
	if limit < 1 || limit > 32 {
		return nil, access.ErrUnavailable
	}
	rows, err := s.pool.Query(ctx, `WITH chosen AS (
SELECT lookup_hash FROM platform.browser_identity_relays
WHERE pending_logout=true AND upstream_revoked=false AND quarantine_cause IS NULL AND retain_until>clock_timestamp() AND lease_until<clock_timestamp()
ORDER BY retain_until LIMIT $1 FOR UPDATE SKIP LOCKED)
UPDATE platform.browser_identity_relays r SET lease_until=clock_timestamp()+($2*interval '1 second')
FROM chosen WHERE r.lookup_hash=chosen.lookup_hash RETURNING r.lookup_hash,r.generation,r.sealed`, limit, 2*limit+1)
	if err != nil {
		return nil, access.ErrUnavailable
	}
	defer rows.Close()
	result := map[string]RelayState{}
	type invalidRow struct{ id, generation, cause string }
	invalid := []invalidRow{}
	for rows.Next() {
		var id, generation string
		var sealed []byte
		if rows.Scan(&id, &generation, &sealed) != nil {
			return nil, access.ErrUnavailable
		}
		state, err := s.open(id, generation, sealed)
		if err != nil || !state.PendingLogout {
			cause := "invalid_envelope"
			if err == nil {
				cause = "invalid_pending_state"
			}
			invalid = append(invalid, invalidRow{id, generation, cause})
			continue
		}
		result[id] = state
	}
	if rows.Err() != nil {
		return nil, access.ErrUnavailable
	}
	// Release the cursor's connection before marking. This also works with a
	// one-connection pool; no SQL checkout is held across per-row work or Java I/O.
	rows.Close()
	for _, row := range invalid {
		started := time.Now()
		tag, err := s.pool.Exec(ctx, `UPDATE platform.browser_identity_relays SET quarantine_cause=$3 WHERE lookup_hash=$1 AND generation=$2 AND quarantine_cause IS NULL`, row.id, row.generation, row.cause)
		cause := row.cause
		if err != nil {
			cause = "dependency_unavailable"
		} else if tag.RowsAffected() == 0 {
			cause = "conflict"
		}
		javaDiagnostic(ctx, "reconcile", "quarantine", cause, started)
	}
	return result, nil
}

func retention(state RelayState) time.Time {
	if state.PendingLogout {
		return state.Expires.Add(time.Hour)
	}
	return state.Expires
}

func (s *PostgresRelayStore) AdmitActor(ctx context.Context, actor, operation string, limit int) (int, error) {
	if limit < 1 || limit > 10000 || len(actor) != 64 {
		return 0, access.ErrUnavailable
	}
	// Keep the conflict row locked until the reset is read. An INSERT that waits
	// for another transaction can refuse on a row absent from its own statement
	// snapshot. A second statement in this transaction sees that committed row;
	// a sibling read in the INSERT's CTE does not.
	tx, err := s.pool.Begin(ctx)
	if err != nil {
		return 0, access.ErrUnavailable
	}
	defer tx.Rollback(context.Background())
	var admitted bool
	var retry int
	err = tx.QueryRow(ctx, `WITH attempt AS (
INSERT INTO platform.browser_identity_admission(actor_hash,operation,window_start,used)
VALUES($1,$2,date_trunc('minute',clock_timestamp()),1)
ON CONFLICT(actor_hash,operation) DO UPDATE SET
window_start=greatest(browser_identity_admission.window_start,excluded.window_start),
used=CASE WHEN browser_identity_admission.window_start<excluded.window_start THEN 1 ELSE browser_identity_admission.used+1 END
WHERE browser_identity_admission.window_start<excluded.window_start OR browser_identity_admission.used<$3
RETURNING used) SELECT (SELECT count(*) FROM attempt)=1`, actor, operation, limit).Scan(&admitted)
	if err != nil {
		return 0, access.ErrUnavailable
	}
	if !admitted {
		err = tx.QueryRow(ctx, `SELECT ceil(extract(epoch FROM window_start+interval '1 minute'-clock_timestamp()))::int
FROM platform.browser_identity_admission WHERE actor_hash=$1 AND operation=$2`, actor, operation).Scan(&retry)
		if err != nil {
			return 0, access.ErrUnavailable
		}
	}
	if tx.Commit(ctx) != nil {
		return 0, access.ErrUnavailable
	}
	if admitted {
		return 0, nil
	}
	return min(max(retry, 1), 60), nil
}

func (s *PostgresRelayStore) AdmitHeavy(ctx context.Context, bucket string, limit int) (int, error) {
	if limit < 1 || limit > 1000000 || bucket == "" || len(bucket) > 512 {
		return 0, access.ErrUnavailable
	}
	sum := sha256.Sum256([]byte(bucket))
	key := hex.EncodeToString(sum[:])
	// Same locked-conflict reasoning as AdmitActor: the refusal reads the reset
	// in a second statement of the transaction that holds the row.
	tx, err := s.pool.Begin(ctx)
	if err != nil {
		return 0, access.ErrUnavailable
	}
	defer tx.Rollback(context.Background())
	if _, err = tx.Exec(ctx, `SET LOCAL lock_timeout='250ms'; SET LOCAL statement_timeout='500ms'`); err != nil {
		return 0, access.ErrUnavailable
	}
	var admitted bool
	err = tx.QueryRow(ctx, `WITH attempt AS (
INSERT INTO platform.heavy_operation_admission(bucket_hash,window_start,used)
VALUES($1,date_trunc('minute',clock_timestamp()),1)
ON CONFLICT(bucket_hash) DO UPDATE SET
window_start=greatest(heavy_operation_admission.window_start,excluded.window_start),
used=CASE WHEN heavy_operation_admission.window_start<excluded.window_start THEN 1 ELSE heavy_operation_admission.used+1 END
WHERE heavy_operation_admission.window_start<excluded.window_start OR heavy_operation_admission.used<$2
RETURNING used) SELECT (SELECT count(*) FROM attempt)=1`, key, limit).Scan(&admitted)
	if err != nil {
		return 0, access.ErrUnavailable
	}
	retry := 0
	if !admitted {
		if err = tx.QueryRow(ctx, `SELECT ceil(extract(epoch FROM window_start+interval '1 minute'-clock_timestamp()))::int FROM platform.heavy_operation_admission WHERE bucket_hash=$1`, key).Scan(&retry); err != nil {
			return 0, access.ErrUnavailable
		}
	}
	if tx.Commit(ctx) != nil {
		return 0, access.ErrUnavailable
	}
	if admitted {
		return 0, nil
	}
	return min(max(retry, 1), 60), nil
}
