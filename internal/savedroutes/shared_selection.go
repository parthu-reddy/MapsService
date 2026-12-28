package savedroutes

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"errors"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/routinggraph"
)

const stagedSetLimit = 3*MaxPathBytes + 4

type sharedSelections struct{ db *pgxpool.Pool }

// NewSharedSelections uses the existing trusted database boundary, not browser
// state. Writers need maps_route_results; edge readers need only maps_routing.
func NewSharedSelections(db *pgxpool.Pool) *Selections {
	return &Selections{shared: &sharedSelections{db: db}}
}
func selectionLog(ctx context.Context, stage, cause string, started time.Time) {
	logger, id := httpapi.RequestDiagnostics(ctx)
	if id == "" {
		var b [16]byte
		_, _ = rand.Read(b[:])
		id = hex.EncodeToString(b[:])
	}
	logger.Warn("route selection unavailable", "operation", "route_selection", "stage", stage, "cause", cause, "request_id", id, "elapsed_ms", max(int64(0), time.Since(started).Milliseconds()))
}
func encodeSelections(routes []routinggraph.Direction, options routinggraph.ProfileOptions, c Context) ([]byte, error) {
	return encodeBoundSelections(routes, options, c, nil)
}

func encodeBoundSelections(routes []routinggraph.Direction, options routinggraph.ProfileOptions, c Context, bindings map[int]roads.Path) ([]byte, error) {
	if len(routes) < 1 || len(routes) > 3 {
		return nil, ErrInput
	}
	paths := make([]json.RawMessage, 0, len(routes))
	for i, d := range routes {
		c.Alternative = i
		p, err := Select(d, options, c)
		if err != nil {
			return nil, err
		}
		if binding, ok := bindings[i]; ok {
			p, err = p.WithRoadBinding(binding)
			if err != nil {
				return nil, err
			}
		}
		paths = append(paths, p.JSON())
	}
	raw, err := json.Marshal(paths)
	if err != nil || len(raw) > stagedSetLimit {
		return nil, ErrComplex
	}
	return raw, nil
}
func decodeSelections(raw []byte, hash string, alternative int) (Path, error) {
	if len(raw) > stagedSetLimit || digest.Hex(raw) != hash || alternative < 0 || alternative > 2 {
		return Path{}, access.ErrUnavailable
	}
	var paths []json.RawMessage
	if json.Unmarshal(raw, &paths) != nil || len(paths) < 1 || len(paths) > 3 {
		return Path{}, access.ErrUnavailable
	}
	if alternative >= len(paths) {
		return Path{}, ErrInput
	}
	// Validate the entire immutable set, including explicit alternative positions.
	var selected Path
	for i, entry := range paths {
		p, err := restore(entry)
		if err != nil || p.doc.Context.Alternative != i {
			return Path{}, access.ErrUnavailable
		}
		if i == alternative {
			selected = p
		}
	}
	return selected, nil
}

func (s *Selections) PublishContext(parent context.Context, routes []routinggraph.Direction, options routinggraph.ProfileOptions, c Context) (string, error) {
	return s.PublishBoundContext(parent, routes, options, c, nil)
}

// PublishBoundContext stores the exact worker-verified bindings with their
// alternatives in one transaction. The private reader cannot supply a binding.
func (s *Selections) PublishBoundContext(parent context.Context, routes []routinggraph.Direction, options routinggraph.ProfileOptions, c Context, bindings map[int]roads.Path) (token string, err error) {
	if s == nil {
		return "", ErrSelection
	}
	if err = parent.Err(); err != nil {
		return "", err
	}
	if s.shared == nil {
		if len(bindings) != 0 {
			return "", ErrInput
		}
		return s.Publish(routes, options, c)
	}
	started := time.Now()
	stage := "encode"
	defer func() {
		if err != nil {
			selectionLog(parent, stage, "publication_unavailable", started)
		}
	}()
	raw, err := encodeBoundSelections(routes, options, c, bindings)
	if err != nil {
		return "", err
	}
	if s.shared.db == nil {
		return "", access.ErrUnavailable
	}
	var entropy [32]byte
	if _, err = rand.Read(entropy[:]); err != nil {
		return "", access.ErrUnavailable
	}
	token = hex.EncodeToString(entropy[:])
	ctx, cancel := context.WithTimeout(parent, 750*time.Millisecond)
	defer cancel()
	stage = "admission"
	tx, err := s.shared.db.BeginTx(ctx, pgx.TxOptions{})
	if err != nil {
		return "", access.ErrUnavailable
	}
	defer func() {
		clean, done := context.WithTimeout(context.Background(), 300*time.Millisecond)
		defer done()
		_ = tx.Rollback(clean)
	}()
	if _, err = tx.Exec(ctx, `SELECT pg_advisory_xact_lock(1297240916,18)`); err != nil {
		return "", access.ErrUnavailable
	}
	if _, err = tx.Exec(ctx, `DELETE FROM routing.direction_selections WHERE expires_at<=clock_timestamp()`); err != nil {
		return "", access.ErrUnavailable
	}
	for evicted := 0; evicted <= 32; evicted++ {
		var count int
		var size int64
		if err = tx.QueryRow(ctx, `SELECT count(*),COALESCE(sum(octet_length(canonical_paths)),0) FROM routing.direction_selections`).Scan(&count, &size); err != nil {
			return "", access.ErrUnavailable
		}
		if count < 32 && size+int64(len(raw)) <= 8<<20 {
			break
		}
		if evicted == 32 {
			return "", access.ErrUnavailable
		}
		if _, err = tx.Exec(ctx, `DELETE FROM routing.direction_selections WHERE token_sha256=(SELECT token_sha256 FROM routing.direction_selections ORDER BY expires_at,token_sha256 LIMIT 1)`); err != nil {
			return "", access.ErrUnavailable
		}
	}
	stage = "publish"
	if _, err = tx.Exec(ctx, `INSERT INTO routing.direction_selections(token_sha256,canonical_paths,paths_sha256) VALUES($1,$2,$3)`, digest.Hex([]byte(token)), raw, digest.Hex(raw)); err != nil {
		return "", access.ErrUnavailable
	}
	if err = tx.Commit(ctx); err != nil {
		return "", access.ErrUnavailable
	}
	return token, nil
}
func (s *Selections) InspectContext(parent context.Context, token string, alternative int) (out Path, err error) {
	if len(token) != 64 || alternative < 0 || alternative > 2 {
		return Path{}, ErrInput
	}
	if _, err = hex.DecodeString(token); err != nil {
		return Path{}, ErrInput
	}
	if err = parent.Err(); err != nil {
		return Path{}, err
	}
	if s == nil {
		return Path{}, ErrSelection
	}
	if s.shared == nil {
		return s.Inspect(token, alternative)
	}
	if s.shared.db == nil {
		return Path{}, access.ErrUnavailable
	}
	started := time.Now()
	defer func() {
		if err != nil && !errors.Is(err, ErrSelection) && !errors.Is(err, ErrInput) {
			selectionLog(parent, "resolve", "staged_result_unavailable", started)
		}
	}()
	ctx, cancel := context.WithTimeout(parent, 750*time.Millisecond)
	defer cancel()
	var raw []byte
	var hash string
	err = s.shared.db.QueryRow(ctx, `SELECT canonical_paths,paths_sha256 FROM routing.direction_selections WHERE token_sha256=$1 AND expires_at>clock_timestamp()`, digest.Hex([]byte(token))).Scan(&raw, &hash)
	if errors.Is(err, pgx.ErrNoRows) {
		return Path{}, ErrSelection
	}
	if err != nil {
		return Path{}, access.ErrUnavailable
	}
	return decodeSelections(raw, hash, alternative)
}
func (s *Selections) resolveContext(ctx context.Context, ref SelectionReference) (Path, error) {
	if !validReference(ref) {
		return Path{}, ErrInput
	}
	if s == nil {
		return Path{}, ErrSelection
	}
	if s.shared == nil {
		return s.resolve(ref)
	}
	p, err := s.InspectContext(ctx, ref.Token, ref.Alternative)
	if err != nil {
		return Path{}, err
	}
	if !matches(p, ref) {
		return Path{}, ErrInput
	}
	return p, nil
}
