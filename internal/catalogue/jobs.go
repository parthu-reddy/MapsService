package catalogue

import (
	"context"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/pgtx"
)

type ReviewRef struct {
	ID          string `json:"id"`
	ProofSHA256 string `json:"proof_sha256"`
}
type Job struct {
	ID          string `json:"id"`
	CandidateID string `json:"candidate_id"`
	Kind        string `json:"kind"`
	State       string `json:"state"`
	Generation  int    `json:"generation"`
	Progress    int    `json:"progress"`
}
type Step struct {
	Action          string      `json:"action"`
	Generation      int         `json:"generation"`
	Progress        int         `json:"progress"`
	ResultSHA256    string      `json:"result_sha256,omitempty"`
	Reviews         []ReviewRef `json:"reviews,omitempty"`
	ExecutionSHA256 string      `json:"execution_sha256,omitempty"`
	EvidenceSHA256  string      `json:"evidence_sha256,omitempty"`
}

func (s Store) Enqueue(ctx context.Context, p access.Identity, key, candidate, kind string, expected int64) (Receipt, error) {
	if kind != "build" && kind != "rebinding" {
		return Receipt{}, ErrInput
	}
	return s.mutate(ctx, p, key, command{"enqueue", candidate, expected, kind}, false, false, func(ctx context.Context, tx pgx.Tx, a access.Staff, r *Receipt, v Preview) error {
		if e := precondition(expected, v.Revision); e != nil {
			return e
		}
		if v.State == "admitted" || v.PendingJobs > 0 {
			return ErrState
		}
		if _, e := tx.Exec(ctx, `SELECT pg_advisory_xact_lock(1220432)`); e != nil {
			return access.ErrUnavailable
		}
		var n, history int
		if e := tx.QueryRow(ctx, `SELECT count(*) FILTER(WHERE state<>'complete'),count(*) FILTER(WHERE candidate_id=$1) FROM platform.catalogue_jobs`, candidate).Scan(&n, &history); e != nil {
			return access.ErrUnavailable
		}
		if n >= MaxJobs || history >= 32 {
			return ErrQuota
		}
		jid := id(a.Issuer, a.Subject, "job", key)
		_, e := tx.Exec(ctx, `INSERT INTO platform.catalogue_jobs(id,candidate_id,owner_issuer,owner_subject,identity_expires,kind) VALUES($1,$2,$3,$4,$5,$6)`, jid, candidate, a.Issuer, a.Subject, a.Expires, kind)
		if e != nil {
			return access.ErrUnavailable
		}
		_, e = tx.Exec(ctx, `UPDATE platform.layer_catalogue SET revision=revision+1,state='candidate',review_evidence=NULL,review_document=NULL,health='unknown' WHERE id=$1`, candidate)
		r.JobID = jid
		r.Generation = 1
		r.CandidateRevision = v.Revision + 1
		return e
	})
}

// StepJob is a trusted worker/domain boundary. Start/checkpoint/complete must
// use the original captured actor, within its original delegation expiry, with
// fresh current authority. A service identity never inherits the user's grants.
// Generation fences completions from workers cancelled/restarted in the meantime.
func (s Store) StepJob(ctx context.Context, p access.Identity, key, candidate, jid string, step Step) (Receipt, error) {
	if !uuidPattern.MatchString(jid) || step.Generation < 1 || step.Generation > MaxAttempts || len(step.Reviews) > MaxReviews {
		return Receipt{}, ErrInput
	}
	if step.ExecutionSHA256 != "" && !hashPattern.MatchString(step.ExecutionSHA256) || step.EvidenceSHA256 != "" && (!hashPattern.MatchString(step.EvidenceSHA256) || step.Action != "complete" || step.ExecutionSHA256 == "") {
		return Receipt{}, ErrInput
	}
	switch step.Action {
	case "start", "cancel", "restart":
		if step.Progress != 0 || step.ResultSHA256 != "" || len(step.Reviews) > 0 {
			return Receipt{}, ErrInput
		}
	case "checkpoint":
		if step.Progress < 0 || step.Progress > 99 || step.ResultSHA256 != "" || len(step.Reviews) > 0 {
			return Receipt{}, ErrInput
		}
	case "complete":
		if step.Progress != 100 || !hashPattern.MatchString(step.ResultSHA256) {
			return Receipt{}, ErrInput
		}
	default:
		return Receipt{}, ErrInput
	}
	seen := map[string]bool{}
	for _, r := range step.Reviews {
		if !uuidPattern.MatchString(r.ID) || !hashPattern.MatchString(r.ProofSHA256) || seen[r.ID] {
			return Receipt{}, ErrInput
		}
		seen[r.ID] = true
	}
	body := struct {
		JobID string
		Step  Step
	}{jid, step}
	return s.mutate(ctx, p, key, command{"job-" + step.Action, candidate, 0, body}, false, false, func(ctx context.Context, tx pgx.Tx, a access.Staff, r *Receipt, v Preview) error {
		j := Job{}
		var oi, os string
		var expires time.Time
		e := tx.QueryRow(ctx, `SELECT id::text,candidate_id::text,kind,state,generation,progress,owner_issuer,owner_subject,identity_expires FROM platform.catalogue_jobs WHERE id=$1 AND candidate_id=$2 FOR UPDATE`, jid, candidate).Scan(&j.ID, &j.CandidateID, &j.Kind, &j.State, &j.Generation, &j.Progress, &oi, &os, &expires)
		if e != nil {
			return access.ErrNotFound
		}
		if j.Generation != step.Generation {
			return ErrState
		}
		if step.Action != "cancel" && (a.Issuer != oi || a.Subject != os || !time.Now().Before(expires)) {
			return access.ErrDenied
		}
		state := j.State
		generation := j.Generation
		progress := j.Progress
		var result *string
		switch step.Action {
		case "start":
			if state != "queued" {
				return ErrState
			}
			state = "running"
		case "checkpoint":
			if state != "running" || step.Progress < progress {
				return ErrState
			}
			progress = step.Progress
		case "cancel":
			if state != "queued" && state != "running" {
				return ErrState
			}
			state = "cancelled"
		case "restart":
			if state != "cancelled" {
				return ErrState
			}
			if generation >= MaxAttempts {
				return ErrQuota
			}
			state = "queued"
			generation++
			progress = 0
		case "complete":
			if state != "running" {
				return ErrState
			}
			if step.ResultSHA256 != v.SHA256 {
				return ErrGate
			}
			if j.Kind != "rebinding" && len(step.Reviews) > 0 {
				return ErrInput
			}
			state = "complete"
			progress = 100
			result = &step.ResultSHA256
			for _, ref := range step.Reviews {
				if _, e = tx.Exec(ctx, `INSERT INTO platform.catalogue_reviews(job_id,review_id,proof_sha256) VALUES($1,$2,$3)`, jid, ref.ID, ref.ProofSHA256); e != nil {
					return access.ErrUnavailable
				}
			}
		}
		_, e = tx.Exec(ctx, `UPDATE platform.catalogue_jobs SET state=$2,generation=$3,progress=$4,result_sha256=$5 WHERE id=$1`, jid, state, generation, progress, result)
		if e != nil {
			return access.ErrUnavailable
		}
		_, e = tx.Exec(ctx, `UPDATE platform.layer_catalogue SET revision=revision+1 WHERE id=$1`, candidate)
		r.JobID = jid
		r.Generation = generation
		r.CandidateRevision = v.Revision + 1
		return e
	})
}

// ResolveReview requires a trusted current road-review verifier. A catalogue
// decision cannot create/approve/rebind road metadata itself. Nil fails closed.
func (s Store) ResolveReview(ctx context.Context, p access.Identity, key, candidate, jid string, ref ReviewRef, decision string) (Receipt, error) {
	if !uuidPattern.MatchString(jid) || !uuidPattern.MatchString(ref.ID) || !hashPattern.MatchString(ref.ProofSHA256) || !hashPattern.MatchString(decision) {
		return Receipt{}, ErrInput
	}
	body := struct {
		JobID    string
		Ref      ReviewRef
		Decision string
	}{jid, ref, decision}
	return s.mutate(ctx, p, key, command{"resolve-review", candidate, 0, body}, true, false, func(ctx context.Context, tx pgx.Tx, a access.Staff, r *Receipt, v Preview) error {
		var state, proof string
		e := tx.QueryRow(ctx, `SELECT r.state,r.proof_sha256 FROM platform.catalogue_reviews r JOIN platform.catalogue_jobs j ON j.id=r.job_id WHERE r.job_id=$1 AND r.review_id=$2 AND j.candidate_id=$3 FOR UPDATE OF r`, jid, ref.ID, candidate).Scan(&state, &proof)
		if e != nil {
			return access.ErrNotFound
		}
		if state != "review_required" || proof != ref.ProofSHA256 {
			return ErrState
		}
		if s.VerifyRebinding == nil {
			return ErrGate
		}
		if e = s.VerifyRebinding(ctx, ref, decision); e != nil {
			return ErrGate
		}
		_, e = tx.Exec(ctx, `UPDATE platform.catalogue_reviews SET state='reviewed',decision_sha256=$3 WHERE job_id=$1 AND review_id=$2`, jid, ref.ID, decision)
		if e != nil {
			return access.ErrUnavailable
		}
		_, e = tx.Exec(ctx, `UPDATE platform.layer_catalogue SET revision=revision+1 WHERE id=$1`, candidate)
		r.JobID = jid
		r.CandidateRevision = v.Revision + 1
		return e
	})
}

type ReviewItem struct {
	JobID       string    `json:"job_id"`
	CandidateID string    `json:"candidate_id"`
	Ref         ReviewRef `json:"review"`
	State       string    `json:"state"`
}

func (s Store) ReviewQueue(ctx context.Context, p access.Identity, after string, limit int) ([]ReviewItem, error) {
	cursor := []string{"", ""}
	if after != "" {
		cursor = strings.Split(after, "_")
		if len(cursor) != 2 || !uuidPattern.MatchString(cursor[0]) || !uuidPattern.MatchString(cursor[1]) {
			return nil, ErrInput
		}
	}
	if limit < 1 || limit > 20 {
		return nil, ErrInput
	}
	ctx, c := context.WithTimeout(ctx, 6*time.Second)
	defer c()
	tx, a, e := access.BeginStaff(ctx, s.DB, p, true)
	if e != nil {
		return nil, e
	}
	defer pgtx.Rollback(tx)
	rows, e := tx.Query(ctx, `SELECT r.job_id::text,j.candidate_id::text,r.review_id::text,r.proof_sha256,r.state FROM platform.catalogue_reviews r JOIN platform.catalogue_jobs j ON j.id=r.job_id WHERE r.state='review_required' AND ($1='' OR (r.job_id::text,r.review_id::text)>($1,$2)) ORDER BY r.job_id,r.review_id LIMIT $3`, cursor[0], cursor[1], limit)
	if e != nil {
		return nil, access.ErrUnavailable
	}
	out := []ReviewItem{}
	for rows.Next() {
		var v ReviewItem
		if e = rows.Scan(&v.JobID, &v.CandidateID, &v.Ref.ID, &v.Ref.ProofSHA256, &v.State); e != nil {
			rows.Close()
			return nil, access.ErrUnavailable
		}
		out = append(out, v)
	}
	e = rows.Err()
	rows.Close()
	if e != nil {
		return nil, access.ErrUnavailable
	}
	return out, a.Commit(ctx, tx)
}
func (s Store) Jobs(ctx context.Context, p access.Identity, candidate string) ([]Job, error) {
	if !uuidPattern.MatchString(candidate) {
		return nil, ErrInput
	}
	ctx, c := context.WithTimeout(ctx, 6*time.Second)
	defer c()
	tx, a, e := access.BeginStaff(ctx, s.DB, p, false)
	if e != nil {
		return nil, e
	}
	defer pgtx.Rollback(tx)
	if _, e = owned(ctx, tx, a, candidate, false); e != nil {
		return nil, e
	}
	rows, e := tx.Query(ctx, `SELECT id::text,candidate_id::text,kind,state,generation,progress FROM platform.catalogue_jobs WHERE candidate_id=$1 ORDER BY id LIMIT 33`, candidate)
	if e != nil {
		return nil, access.ErrUnavailable
	}
	out := []Job{}
	for rows.Next() {
		var j Job
		if e = rows.Scan(&j.ID, &j.CandidateID, &j.Kind, &j.State, &j.Generation, &j.Progress); e != nil {
			rows.Close()
			return nil, access.ErrUnavailable
		}
		out = append(out, j)
	}
	e = rows.Err()
	rows.Close()
	if e != nil {
		return nil, access.ErrUnavailable
	}
	if len(out) > 32 {
		return nil, ErrQuota
	}
	return out, a.Commit(ctx, tx)
}
