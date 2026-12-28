package releases

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"errors"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/pgtx"
)

// Store is constructed only by a trusted host. Engineering accepts synthetic
// operator-registered artifacts exclusively; the zero value never accepts them.
// Neither mode grants source rights, serves files or mounts a product endpoint.
type Store struct {
	DB          access.Beginner
	Engineering bool
}
type Receipt struct {
	EventID           string `json:"event_id"`
	SHA256            string `json:"sha256"`
	CandidateRevision int64  `json:"candidate_revision"`
	ActiveRevision    int64  `json:"active_revision"`
}
type Snapshot struct {
	Revision  int64      `json:"revision"`
	SHA256    string     `json:"sha256,omitempty"`
	Manifest  *Manifest  `json:"manifest,omitempty"`
	Synthetic bool       `json:"synthetic"`
	Public    *PublicMap `json:"public,omitempty"`
}
type candidate struct {
	Manifest                         Manifest
	Revision                         int64
	State, OwnerIssuer, OwnerSubject string
	NativeRetired                    bool
}
type command struct {
	Operation, SHA256 string
	Expected          int64
	Evidence          string
	Body              *Manifest
}

func (s Store) resolve(ctx context.Context, tx pgx.Tx, m Manifest) (err error) {
	started := time.Now()
	stage := "manifest"
	defer func() {
		if err == nil {
			return
		}
		cause := "dependency_unavailable"
		switch {
		case ctx.Err() != nil:
			cause = "context_unavailable"
		case errors.Is(err, ErrGate):
			cause = "admission_gate"
		case errors.Is(err, ErrCompatibility):
			cause = "artifact_incompatible"
		case errors.Is(err, ErrInput):
			cause = "invalid_manifest"
		case errors.Is(err, ErrNativeRetired):
			cause = "native_retired"
		}
		var id [16]byte
		_, _ = rand.Read(id[:])
		retirementLog.Error("release_admission_failed", "operation", "release_admission", "stage", stage, "run_id", hex.EncodeToString(id[:]), "duration_seconds", time.Since(started).Seconds(), "error_kind", cause)
	}()
	if m.Validate() != nil {
		return ErrInput
	}
	resolved := make(map[string]Artifact, len(m.Components))
	// Send the same bounded reads in one protocol batch. Every descriptor,
	// payload, eligibility bit and synthetic fence is still checked afresh under
	// the same sorted shared row locks, in this transaction; nothing is cached.
	order := kinds()
	batch := &pgx.Batch{}
	for _, kind := range order {
		batch.Queue(`SELECT document,payload,payload_sha256,eligible,synthetic FROM platform.release_artifacts WHERE sha256=$1 FOR SHARE`, m.Components[kind].SHA256)
	}
	stage = "component_batch"
	results := tx.SendBatch(ctx, batch)
	defer results.Close()
	nativeGraph := ""
	for _, kind := range order {
		ref := m.Components[kind]
		var raw, payload []byte
		var payloadHash string
		var eligible, synthetic bool
		e := results.QueryRow().Scan(&raw, &payload, &payloadHash, &eligible, &synthetic)
		if errors.Is(e, pgx.ErrNoRows) {
			return ErrGate
		}
		if e != nil {
			return access.ErrUnavailable
		}
		a, e := DecodeArtifact(raw)
		if e != nil || digest.Hex(raw) != ref.SHA256 || a.PayloadSHA256 != payloadHash || len(payload) < 1 || len(payload) > MaxPayloadBytes || digest.Hex(payload) != payloadHash {
			return ErrCompatibility
		}
		if kind == "graph" {
			var native struct {
				GraphRelease string `json:"graph_release"`
			}
			if json.Unmarshal(payload, &native) == nil && nativeIdentity(native.GraphRelease) {
				if nativePayload(payload, &native) != nil {
					return ErrCompatibility
				}
				nativeGraph = native.GraphRelease
			}
		}
		if !eligible || synthetic != s.Engineering {
			return ErrGate
		}
		resolved[kind] = a
	}
	// Drain/close before using this same connection for native retirement.
	if results.Close() != nil {
		return access.ErrUnavailable
	}
	if nativeGraph != "" {
		stage = "native_retirement"
		var retired bool
		if tx.QueryRow(ctx, `SELECT EXISTS(SELECT 1 FROM platform.release_native_retirements WHERE graph_release=$1)`, nativeGraph).Scan(&retired) != nil {
			return access.ErrUnavailable
		}
		if retired {
			return ErrNativeRetired
		}
	}
	stage = "compatibility"
	return Compatible(m, resolved)
}
func load(ctx context.Context, tx pgx.Tx, h string, lock bool) (candidate, error) {
	var v candidate
	var raw []byte
	clause := " FOR SHARE"
	if lock {
		clause = " FOR UPDATE"
	}
	e := tx.QueryRow(ctx, `SELECT document,revision,state,owner_issuer,owner_subject,EXISTS(SELECT 1 FROM platform.release_native_retirements n WHERE n.release_sha256=platform.release_sets.sha256) FROM platform.release_sets WHERE sha256=$1`+clause, h).Scan(&raw, &v.Revision, &v.State, &v.OwnerIssuer, &v.OwnerSubject, &v.NativeRetired)
	if errors.Is(e, pgx.ErrNoRows) {
		return v, access.ErrNotFound
	}
	if e != nil {
		return v, access.ErrUnavailable
	}
	if v.NativeRetired {
		return v, ErrNativeRetired
	}
	m, e := Decode(raw)
	if e != nil || digest.Hex(raw) != h {
		return candidate{}, access.ErrUnavailable
	}
	v.Manifest = m
	return v, nil
}
func precondition(want, have int64) error {
	if want < 1 {
		return access.ErrPreconditionRequired
	}
	if want != have {
		return access.ErrStale
	}
	return nil
}

func (s Store) mutate(ctx context.Context, p access.Identity, key string, c command, publisher bool, work func(context.Context, pgx.Tx, access.Staff, *Receipt, candidate) error) (Receipt, error) {
	if !keyPattern.MatchString(key) || !hashPattern.MatchString(c.SHA256) {
		return Receipt{}, ErrInput
	}
	ctx, cancel := context.WithTimeout(ctx, 6*time.Second)
	defer cancel()
	tx, a, e := access.BeginStaff(ctx, s.DB, p, publisher)
	if e != nil {
		return Receipt{}, e
	}
	defer pgtx.Rollback(tx)
	// One singleton order for prepare/review/publish and durable retry accounting.
	var activeRevision int64
	if e = tx.QueryRow(ctx, `SELECT revision FROM platform.release_active WHERE singleton FOR UPDATE`).Scan(&activeRevision); e != nil {
		return Receipt{}, access.ErrUnavailable
	}
	var v candidate
	if c.Operation != "prepare" {
		v, e = load(ctx, tx, c.SHA256, true)
		if e != nil {
			return Receipt{}, e
		}
		if a.Role != "publisher" && (a.Issuer != v.OwnerIssuer || a.Subject != v.OwnerSubject) {
			return Receipt{}, access.ErrNotFound
		}
	}
	request, _ := json.Marshal(c)
	requestHash := digest.Hex(request)
	keyHash := digest.Hex([]byte(key))
	var previousHash string
	var previous []byte
	e = tx.QueryRow(ctx, `SELECT request_sha256,receipt FROM platform.release_events WHERE actor_issuer=$1 AND actor_subject=$2 AND key_sha256=$3`, a.Issuer, a.Subject, keyHash).Scan(&previousHash, &previous)
	if e == nil {
		if requestHash != previousHash {
			return Receipt{}, access.ErrIdempotencyConflict
		}
		var r Receipt
		if json.Unmarshal(previous, &r) != nil {
			return Receipt{}, access.ErrUnavailable
		}
		return r, a.Commit(ctx, tx)
	}
	if !errors.Is(e, pgx.ErrNoRows) {
		return Receipt{}, access.ErrUnavailable
	}
	var count int
	if e = tx.QueryRow(ctx, `SELECT count(*) FROM platform.release_events`).Scan(&count); e != nil {
		return Receipt{}, access.ErrUnavailable
	}
	if count >= 8192 {
		return Receipt{}, ErrQuota
	}
	eventSeed, _ := json.Marshal([]string{a.Issuer, a.Subject, key})
	r := Receipt{EventID: digest.Hex(eventSeed), SHA256: c.SHA256, CandidateRevision: v.Revision, ActiveRevision: activeRevision}
	if e = work(ctx, tx, a, &r, v); e != nil {
		return Receipt{}, e
	}
	raw, _ := json.Marshal(r)
	_, e = tx.Exec(ctx, `INSERT INTO platform.release_events(id,actor_issuer,actor_subject,key_sha256,request_sha256,operation,release_sha256,receipt) VALUES($1,$2,$3,$4,$5,$6,$7,$8)`, r.EventID, a.Issuer, a.Subject, keyHash, requestHash, c.Operation, c.SHA256, raw)
	if e == nil {
		_, e = tx.Exec(ctx, `INSERT INTO platform.release_outbox(event_id) VALUES($1)`, r.EventID)
	}
	if e != nil {
		return Receipt{}, access.ErrUnavailable
	}
	if e = a.Commit(ctx, tx); e != nil {
		return Receipt{}, e
	}
	return r, nil
}

// Prepare freezes a complete resolved set. It does not admit or activate it.
func (s Store) Prepare(ctx context.Context, p access.Identity, key string, m Manifest) (Receipt, error) {
	if m.Validate() != nil {
		return Receipt{}, ErrInput
	}
	raw, _ := json.Marshal(m)
	h := digest.Hex(raw)
	return s.mutate(ctx, p, key, command{Operation: "prepare", SHA256: h, Body: &m}, false, func(ctx context.Context, tx pgx.Tx, a access.Staff, r *Receipt, _ candidate) error {
		if e := s.resolve(ctx, tx, m); e != nil {
			return e
		}
		var count, total int
		if e := tx.QueryRow(ctx, `SELECT count(*) FILTER(WHERE owner_issuer=$1 AND owner_subject=$2),count(*) FROM platform.release_sets`, a.Issuer, a.Subject).Scan(&count, &total); e != nil {
			return access.ErrUnavailable
		}
		if count >= 128 || total >= 1024 {
			return ErrQuota
		}
		var exists bool
		if e := tx.QueryRow(ctx, `SELECT EXISTS(SELECT FROM platform.release_sets WHERE sha256=$1)`, h).Scan(&exists); e != nil {
			return access.ErrUnavailable
		}
		if exists {
			return access.ErrConflict
		}
		if _, e := tx.Exec(ctx, `INSERT INTO platform.release_sets(sha256,document,owner_issuer,owner_subject) VALUES($1,$2,$3,$4)`, h, raw, a.Issuer, a.Subject); e != nil {
			return access.ErrUnavailable
		}
		r.CandidateRevision = 1
		return nil
	})
}

// Review is distinct from preparation and publication. Rejection atomically
// withdraws an active set; later admission requires a new explicit publication.
func (s Store) Review(ctx context.Context, p access.Identity, key, h string, expected int64, admit bool, evidence string) (Receipt, error) {
	if !hashPattern.MatchString(evidence) {
		return Receipt{}, ErrInput
	}
	op := "reject"
	if admit {
		op = "admit"
	}
	return s.mutate(ctx, p, key, command{Operation: op, SHA256: h, Expected: expected, Evidence: evidence}, true, func(ctx context.Context, tx pgx.Tx, a access.Staff, r *Receipt, v candidate) error {
		if e := precondition(expected, v.Revision); e != nil {
			return e
		}
		if a.Issuer == v.OwnerIssuer && a.Subject == v.OwnerSubject {
			return access.ErrDenied
		}
		state := "rejected"
		if admit {
			if e := s.resolve(ctx, tx, v.Manifest); e != nil {
				return e
			}
			state = "admitted"
		}
		if _, e := tx.Exec(ctx, `UPDATE platform.release_sets SET state=$2,revision=revision+1,review_evidence=$3 WHERE sha256=$1`, h, state, evidence); e != nil {
			return access.ErrUnavailable
		}
		r.CandidateRevision++
		if !admit {
			var active *string
			if e := tx.QueryRow(ctx, `SELECT release_sha256 FROM platform.release_active WHERE singleton`).Scan(&active); e != nil {
				return access.ErrUnavailable
			}
			if active != nil && *active == h {
				if _, e := tx.Exec(ctx, `UPDATE platform.release_active SET release_sha256=NULL,revision=revision+1 WHERE singleton`); e != nil {
					return access.ErrUnavailable
				}
				r.ActiveRevision++
			}
		}
		return nil
	})
}

// Switch re-verifies every required descriptor/payload and atomically moves one
// whole-set pointer. Revert targets must have been active. No user table is written.
func (s Store) Switch(ctx context.Context, p access.Identity, key, h string, expected int64, revert bool) (Receipt, error) {
	op := "publish"
	if revert {
		op = "revert"
	}
	return s.mutate(ctx, p, key, command{Operation: op, SHA256: h, Expected: expected}, true, func(ctx context.Context, tx pgx.Tx, a access.Staff, r *Receipt, v candidate) error {
		if e := precondition(expected, r.ActiveRevision); e != nil {
			return e
		}
		if v.State != "admitted" {
			return ErrGate
		}
		if e := s.resolve(ctx, tx, v.Manifest); e != nil {
			return e
		}
		if revert {
			var used bool
			if e := tx.QueryRow(ctx, `SELECT EXISTS(SELECT FROM platform.release_events WHERE release_sha256=$1 AND operation IN ('publish','revert'))`, h).Scan(&used); e != nil {
				return access.ErrUnavailable
			}
			if !used {
				return ErrGate
			}
		}
		if _, e := tx.Exec(ctx, `UPDATE platform.release_active SET release_sha256=$1,revision=revision+1 WHERE singleton`, h); e != nil {
			return access.ErrUnavailable
		}
		r.ActiveRevision++
		return nil
	})
}

// Current returns one complete release context. Callers retain this value for
// their request; service pool/client pinning and public headers belong to W03.
func (s Store) Current(ctx context.Context) (Snapshot, error) {
	ctx, cancel := context.WithTimeout(ctx, 6*time.Second)
	defer cancel()
	tx, e := s.DB.Begin(ctx)
	if e != nil {
		return Snapshot{}, access.ErrUnavailable
	}
	defer pgtx.Rollback(tx)
	if _, e = tx.Exec(ctx, `SET LOCAL lock_timeout='2s'; SET LOCAL statement_timeout='4s'; SET LOCAL synchronous_commit=off`); e != nil {
		return Snapshot{}, access.ErrUnavailable
	}
	var out Snapshot
	var h *string
	if e = tx.QueryRow(ctx, `SELECT release_sha256,revision FROM platform.release_active WHERE singleton FOR SHARE`).Scan(&h, &out.Revision); e != nil {
		return Snapshot{}, access.ErrUnavailable
	}
	if h != nil {
		v, e := load(ctx, tx, *h, false)
		if e != nil {
			return Snapshot{}, e
		}
		if v.State != "admitted" {
			return Snapshot{}, ErrGate
		}
		if e = s.resolve(ctx, tx, v.Manifest); e != nil {
			return Snapshot{}, e
		}
		// resolve verified and share-locked both rows in this transaction.
		var tiles, style []byte
		if e = tx.QueryRow(ctx, `SELECT (SELECT payload FROM platform.release_artifacts WHERE sha256=$1),(SELECT payload FROM platform.release_artifacts WHERE sha256=$2)`, v.Manifest.Components["tiles"].SHA256, v.Manifest.Components["style"].SHA256).Scan(&tiles, &style); e != nil {
			return Snapshot{}, access.ErrUnavailable
		}
		out.Public = DecodePublicMap(tiles, style)
		out.SHA256 = *h
		out.Manifest = &v.Manifest
		out.Synthetic = s.Engineering
	}
	if e = tx.Commit(ctx); e != nil {
		return Snapshot{}, access.ErrUnavailable
	}
	return out, nil
}
