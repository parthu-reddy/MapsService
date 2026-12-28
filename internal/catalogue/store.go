package catalogue

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
)

// Store has no implicit serving mount or filesystem resolver. The spatial
// service capability hosts this platform domain; actor provisioning is operator-only.
type Store struct {
	DB              access.Beginner
	VerifyRebinding func(context.Context, ReviewRef, string) error
}
type actor struct {
	issuer, subject, role string
	expires               time.Time
	identity              access.Identity
}
type Receipt struct {
	EventID           string `json:"event_id"`
	CandidateID       string `json:"candidate_id"`
	CandidateRevision int64  `json:"candidate_revision"`
	ActiveRevision    int64  `json:"active_revision,omitempty"`
	JobID             string `json:"job_id,omitempty"`
	Generation        int    `json:"generation,omitempty"`
}
type Decision struct {
	Rights           bool   `json:"rights"`
	QA               bool   `json:"qa"`
	PublicFields     bool   `json:"public_fields"`
	CompatibleAssets bool   `json:"compatible_assets"`
	EvidenceSHA256   string `json:"evidence_sha256"`
	Health           string `json:"health"`
}
type Preview struct {
	ID                string    `json:"id"`
	Revision          int64     `json:"revision"`
	Bundle            Bundle    `json:"bundle"`
	SHA256            string    `json:"sha256"`
	State             string    `json:"state"`
	Health            string    `json:"health"`
	Review            *Decision `json:"review"`
	PendingJobs       int       `json:"pending_jobs"`
	UnresolvedReviews int       `json:"unresolved_reviews"`
}
type Public struct {
	ActiveRevision int64   `json:"active_revision"`
	Bundle         *Bundle `json:"bundle"`
	SHA256         string  `json:"sha256,omitempty"`
	Health         string  `json:"health"`
}

func rollback(tx pgx.Tx) {
	ctx, c := context.WithTimeout(context.Background(), time.Second)
	defer c()
	_ = tx.Rollback(ctx)
}
func (s Store) begin(ctx context.Context, p access.Identity, publisher bool) (pgx.Tx, actor, error) {
	a := actor{}
	if p == nil {
		return nil, a, access.ErrUnauthenticated
	}
	p, err := access.Current(ctx, p)
	if err != nil {
		return nil, a, err
	}
	var mfa bool
	a.issuer, a.subject, mfa, a.expires = p.Authority()
	a.identity = p
	if a.issuer == "" || a.subject == "" {
		return nil, a, access.ErrUnauthenticated
	}
	tx, e := s.DB.Begin(ctx)
	if e != nil {
		return nil, a, access.ErrUnavailable
	}
	fail := func() (pgx.Tx, actor, error) { rollback(tx); return nil, a, access.ErrDenied }
	if _, e = tx.Exec(ctx, `SET LOCAL lock_timeout='2s'; SET LOCAL statement_timeout='4s'; SET LOCAL idle_in_transaction_session_timeout='8s'`); e != nil {
		rollback(tx)
		return nil, a, access.ErrUnavailable
	}
	var active, approved bool
	e = tx.QueryRow(ctx, `SELECT role,active,approved FROM spatial.actor_authorities WHERE issuer=$1 AND subject=$2 FOR SHARE`, a.issuer, a.subject).Scan(&a.role, &active, &approved)
	if errors.Is(e, pgx.ErrNoRows) {
		return fail()
	}
	if e != nil {
		rollback(tx)
		return nil, a, access.ErrUnavailable
	}
	if !active || !approved || (a.role != "editor" && a.role != "publisher") || a.role == "publisher" && !mfa || publisher && a.role != "publisher" {
		return fail()
	}
	return tx, a, nil
}
func commit(ctx context.Context, tx pgx.Tx, a actor) error {
	if _, err := access.Current(ctx, a.identity); err != nil {
		return err
	}
	if tx.Commit(ctx) != nil {
		return access.ErrUnavailable
	}
	return nil
}
func id(parts ...string) string {
	b, _ := json.Marshal(parts)
	h := digest.Hex(b)
	return fmt.Sprintf("%s-%s-8%s-a%s-%s", h[:8], h[8:12], h[13:16], h[17:20], h[20:32])
}
func owned(ctx context.Context, tx pgx.Tx, a actor, candidate string, lock bool) (Preview, error) {
	var out Preview
	var raw, review []byte
	var oi, os string
	clause := " FOR SHARE"
	if lock {
		clause = " FOR UPDATE"
	}
	e := tx.QueryRow(ctx, `SELECT id::text,owner_issuer,owner_subject,document,bundle_sha256,state,revision,health,review_document FROM platform.layer_catalogue WHERE id=$1`+clause, candidate).Scan(&out.ID, &oi, &os, &raw, &out.SHA256, &out.State, &out.Revision, &out.Health, &review)
	if errors.Is(e, pgx.ErrNoRows) {
		return out, access.ErrNotFound
	}
	if e != nil {
		return out, access.ErrUnavailable
	}
	if a.role != "publisher" && (oi != a.issuer || os != a.subject) {
		return Preview{}, access.ErrNotFound
	}
	b, e := Decode(raw)
	if e != nil || digest.Hex(raw) != out.SHA256 {
		return Preview{}, access.ErrUnavailable
	}
	out.Bundle = b
	if review != nil {
		out.Review = &Decision{}
		if json.Unmarshal(review, out.Review) != nil {
			return Preview{}, access.ErrUnavailable
		}
	}
	e = tx.QueryRow(ctx, `SELECT (SELECT count(*) FROM platform.catalogue_jobs WHERE candidate_id=$1 AND state<>'complete'),(SELECT count(*) FROM platform.catalogue_reviews r JOIN platform.catalogue_jobs j ON j.id=r.job_id WHERE j.candidate_id=$1 AND r.state='review_required')`, candidate).Scan(&out.PendingJobs, &out.UnresolvedReviews)
	if e != nil {
		return Preview{}, access.ErrUnavailable
	}
	return out, nil
}

type command struct {
	Operation, ID string
	Expected      int64
	Body          any
}

func (s Store) mutate(ctx context.Context, p access.Identity, key string, c command, publisher, create bool, work func(context.Context, pgx.Tx, actor, *Receipt, Preview) error) (Receipt, error) {
	if !keyPattern.MatchString(key) || !uuidPattern.MatchString(c.ID) {
		return Receipt{}, ErrInput
	}
	ctx, cancel := context.WithTimeout(ctx, 6*time.Second)
	defer cancel()
	tx, a, e := s.begin(ctx, p, publisher)
	if e != nil {
		return Receipt{}, e
	}
	defer rollback(tx)
	keyHash := digest.Hex([]byte(key))
	request, _ := json.Marshal(c)
	requestHash := digest.Hex(request)
	if _, e = tx.Exec(ctx, `SELECT pg_advisory_xact_lock(hashtextextended($1,12204))`, digest.Hex([]byte(fmt.Sprintf("%q/%q/%s", a.issuer, a.subject, keyHash)))); e != nil {
		return Receipt{}, access.ErrUnavailable
	}
	if c.Operation == "publish" || c.Operation == "revert" || c.Operation == "review" {
		if _, e = tx.Exec(ctx, `SELECT revision FROM platform.catalogue_active WHERE singleton FOR UPDATE`); e != nil {
			return Receipt{}, access.ErrUnavailable
		}
	}
	var before Preview
	if !create {
		before, e = owned(ctx, tx, a, c.ID, true)
		if e != nil {
			return Receipt{}, e
		}
	}
	var previousHash string
	var previous []byte
	e = tx.QueryRow(ctx, `SELECT request_sha256,receipt FROM platform.catalogue_events WHERE actor_issuer=$1 AND actor_subject=$2 AND key_sha256=$3`, a.issuer, a.subject, keyHash).Scan(&previousHash, &previous)
	if e == nil {
		if previousHash != requestHash {
			return Receipt{}, access.ErrIdempotencyConflict
		}
		var r Receipt
		if json.Unmarshal(previous, &r) != nil {
			return Receipt{}, access.ErrUnavailable
		}
		return r, commit(ctx, tx, a)
	}
	if !errors.Is(e, pgx.ErrNoRows) {
		return Receipt{}, access.ErrUnavailable
	}
	r := Receipt{EventID: id(a.issuer, a.subject, key), CandidateID: c.ID, CandidateRevision: before.Revision}
	if e = work(ctx, tx, a, &r, before); e != nil {
		return Receipt{}, e
	}
	var bundleHash string
	if e = tx.QueryRow(ctx, `SELECT bundle_sha256 FROM platform.layer_catalogue WHERE id=$1`, c.ID).Scan(&bundleHash); e != nil {
		return Receipt{}, access.ErrUnavailable
	}
	raw, _ := json.Marshal(r)
	_, e = tx.Exec(ctx, `INSERT INTO platform.catalogue_events(id,actor_issuer,actor_subject,key_sha256,request_sha256,operation,candidate_id,bundle_sha256,receipt) VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9)`, r.EventID, a.issuer, a.subject, keyHash, requestHash, c.Operation, c.ID, bundleHash, raw)
	if e == nil {
		_, e = tx.Exec(ctx, `INSERT INTO platform.catalogue_outbox(event_id) VALUES($1)`, r.EventID)
	}
	if e != nil {
		return Receipt{}, access.ErrUnavailable
	}
	if e = commit(ctx, tx, a); e != nil {
		return Receipt{}, e
	}
	return r, nil
}
func precondition(expected, actual int64) error {
	if expected < 1 {
		return access.ErrPreconditionRequired
	}
	if expected != actual {
		return access.ErrStale
	}
	return nil
}
func (s Store) Create(ctx context.Context, p access.Identity, key string, b Bundle) (Receipt, error) {
	raw, e := canonical(b)
	if e != nil {
		return Receipt{}, e
	}
	if p == nil {
		return Receipt{}, access.ErrUnauthenticated
	}
	i, u, _, _ := p.Authority()
	candidate := id(i, u, "candidate", key)
	return s.mutate(ctx, p, key, command{"create", candidate, 0, b}, false, true, func(ctx context.Context, tx pgx.Tx, a actor, r *Receipt, _ Preview) error {
		if _, e := tx.Exec(ctx, `SELECT pg_advisory_xact_lock(12204128)`); e != nil {
			return access.ErrUnavailable
		}
		var count, total int
		if e := tx.QueryRow(ctx, `SELECT count(*) FILTER(WHERE owner_issuer=$1 AND owner_subject=$2),count(*) FROM platform.layer_catalogue`, a.issuer, a.subject).Scan(&count, &total); e != nil {
			return access.ErrUnavailable
		}
		if count >= 128 || total >= 1024 {
			return ErrQuota
		}
		_, e := tx.Exec(ctx, `INSERT INTO platform.layer_catalogue(id,owner_issuer,owner_subject,document,bundle_sha256) VALUES($1,$2,$3,$4,$5)`, candidate, a.issuer, a.subject, raw, digest.Hex(raw))
		r.CandidateRevision = 1
		return e
	})
}
func (s Store) Preview(ctx context.Context, p access.Identity, candidate string) (Preview, error) {
	if !uuidPattern.MatchString(candidate) {
		return Preview{}, access.ErrNotFound
	}
	ctx, c := context.WithTimeout(ctx, 6*time.Second)
	defer c()
	tx, a, e := s.begin(ctx, p, false)
	if e != nil {
		return Preview{}, e
	}
	defer rollback(tx)
	v, e := owned(ctx, tx, a, candidate, false)
	if e != nil {
		return Preview{}, e
	}
	if e = commit(ctx, tx, a); e != nil {
		return Preview{}, e
	}
	return v, nil
}

// Review records a publisher's explicit evidence on this exact immutable bundle.
// The reviewer cannot approve their own candidate. Preview/file existence and
// job success are never substitutes for rights, QA and compatible-asset review.
func (s Store) Review(ctx context.Context, p access.Identity, key, candidate string, expected int64, d Decision) (Receipt, error) {
	if !hashPattern.MatchString(d.EvidenceSHA256) || (d.Health != "healthy" && d.Health != "degraded" && d.Health != "unavailable" && d.Health != "unknown") {
		return Receipt{}, ErrInput
	}
	return s.mutate(ctx, p, key, command{"review", candidate, expected, d}, true, false, func(ctx context.Context, tx pgx.Tx, a actor, r *Receipt, v Preview) error {
		if e := precondition(expected, v.Revision); e != nil {
			return e
		}
		var author bool
		if e := tx.QueryRow(ctx, `SELECT owner_issuer=$2 AND owner_subject=$3 FROM platform.layer_catalogue WHERE id=$1`, candidate, a.issuer, a.subject).Scan(&author); e != nil {
			return access.ErrUnavailable
		}
		if author {
			return access.ErrDenied
		}
		state := "rejected"
		if d.Rights && d.QA && d.PublicFields && d.CompatibleAssets && d.Health == "healthy" && v.Bundle.public() && v.PendingJobs == 0 && v.UnresolvedReviews == 0 {
			state = "admitted"
		}
		raw, _ := json.Marshal(d)
		_, e := tx.Exec(ctx, `UPDATE platform.layer_catalogue SET state=$2,revision=revision+1,review_evidence=$3,health=$4,review_document=$5 WHERE id=$1`, candidate, state, d.EvidenceSHA256, d.Health, raw)
		r.CandidateRevision = v.Revision + 1
		if e == nil && state == "rejected" {
			var active *string
			var revision int64
			if e = tx.QueryRow(ctx, `SELECT candidate_id::text,revision FROM platform.catalogue_active WHERE singleton`).Scan(&active, &revision); e != nil {
				return access.ErrUnavailable
			}
			if active != nil && *active == candidate {
				_, e = tx.Exec(ctx, `UPDATE platform.catalogue_active SET candidate_id=NULL,revision=revision+1 WHERE singleton`)
				r.ActiveRevision = revision + 1
			}
		}
		return e
	})
}

// Switch atomically changes the entire compatible bundle. It does not touch
// user edits or public object storage. Revert targets must have been active.
func (s Store) Switch(ctx context.Context, p access.Identity, key, candidate string, expected int64, revert bool) (Receipt, error) {
	op := "publish"
	if revert {
		op = "revert"
	}
	// All switches lock the singleton row before candidate
	// locking, matching public read lock order.
	return s.mutate(ctx, p, key, command{op, candidate, expected, nil}, true, false, func(ctx context.Context, tx pgx.Tx, a actor, r *Receipt, v Preview) error {
		var revision int64
		if e := tx.QueryRow(ctx, `SELECT revision FROM platform.catalogue_active WHERE singleton FOR UPDATE`).Scan(&revision); e != nil {
			return access.ErrUnavailable
		}
		if e := precondition(expected, revision); e != nil {
			return e
		}
		if !eligible(v) {
			return ErrGate
		}
		if revert {
			var exists bool
			if e := tx.QueryRow(ctx, `SELECT EXISTS(SELECT FROM platform.catalogue_events WHERE candidate_id=$1 AND operation IN ('publish','revert'))`, candidate).Scan(&exists); e != nil {
				return access.ErrUnavailable
			}
			if !exists {
				return ErrGate
			}
		}
		_, e := tx.Exec(ctx, `UPDATE platform.catalogue_active SET candidate_id=$1,revision=revision+1 WHERE singleton`, candidate)
		r.ActiveRevision = revision + 1
		return e
	})
}
func (s Store) Public(ctx context.Context) (Public, error) {
	out := Public{Health: "unavailable"}
	ctx, c := context.WithTimeout(ctx, 6*time.Second)
	defer c()
	tx, e := s.DB.Begin(ctx)
	if e != nil {
		return out, access.ErrUnavailable
	}
	defer rollback(tx)
	if _, e = tx.Exec(ctx, `SET LOCAL lock_timeout='2s'; SET LOCAL statement_timeout='4s'`); e != nil {
		return out, access.ErrUnavailable
	}
	var candidate *string
	if e = tx.QueryRow(ctx, `SELECT candidate_id::text,revision FROM platform.catalogue_active WHERE singleton FOR SHARE`).Scan(&candidate, &out.ActiveRevision); e != nil {
		return out, access.ErrUnavailable
	}
	if candidate != nil {
		v, e := owned(ctx, tx, actor{role: "publisher"}, *candidate, false)
		if e != nil {
			return Public{}, e
		}
		if eligible(v) {
			out.Bundle = &v.Bundle
			out.SHA256 = v.SHA256
			out.Health = v.Health
		}
	}
	if tx.Commit(ctx) != nil {
		return Public{}, access.ErrUnavailable
	}
	return out, nil
}

// Candidates is a bounded private inventory. Anonymous clients use Public;
// editors see their own candidates, publishers inspect the global review set.
func (s Store) Candidates(ctx context.Context, p access.Identity, after string, limit int) ([]Preview, error) {
	if limit < 1 || limit > 20 || after != "" && !uuidPattern.MatchString(after) {
		return nil, ErrInput
	}
	ctx, c := context.WithTimeout(ctx, 6*time.Second)
	defer c()
	tx, a, e := s.begin(ctx, p, false)
	if e != nil {
		return nil, e
	}
	defer rollback(tx)
	rows, e := tx.Query(ctx, `SELECT id::text FROM platform.layer_catalogue WHERE ($1='publisher' OR (owner_issuer=$2 AND owner_subject=$3)) AND ($4='' OR id::text>$4) ORDER BY id LIMIT $5`, a.role, a.issuer, a.subject, after, limit)
	if e != nil {
		return nil, access.ErrUnavailable
	}
	ids := []string{}
	for rows.Next() {
		var id string
		if e = rows.Scan(&id); e != nil {
			rows.Close()
			return nil, access.ErrUnavailable
		}
		ids = append(ids, id)
	}
	e = rows.Err()
	rows.Close()
	if e != nil {
		return nil, access.ErrUnavailable
	}
	out := []Preview{}
	for _, id := range ids {
		v, e := owned(ctx, tx, a, id, false)
		if e != nil {
			return nil, e
		}
		out = append(out, v)
	}
	return out, commit(ctx, tx, a)
}

func eligible(v Preview) bool {
	d := v.Review
	return v.State == "admitted" && v.Health == "healthy" && v.Bundle.public() && v.PendingJobs == 0 && v.UnresolvedReviews == 0 && d != nil && d.Rights && d.QA && d.PublicFields && d.CompatibleAssets && d.Health == "healthy" && hashPattern.MatchString(d.EvidenceSHA256)
}
