package catalogue

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"fmt"
	"log/slog"
	"os"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/pgtx"
)

// Work is a trusted host binding, never a public job/metadata command. PlanSHA256
// covers the executor's exact recipe/input/output mapping. Its deterministic
// start receipt refuses substitution after a process restart or redelivery.
type Work struct {
	CandidateID, JobID, BundleSHA256, PlanSHA256 string
	Generation                                   int
}
type WorkOutput struct {
	PlanSHA256     string
	EvidenceSHA256 string
	Reviews        []ReviewRef
}
type Worker struct {
	Store Store
	// A dedicated session pool must differ from Store.DB. Its held connection
	// serializes this job across processes without a long/idle SQL transaction.
	Locks   *pgxpool.Pool
	Execute func(context.Context, Job, Preview) (WorkOutput, error)
}

var workerLog = slog.New(slog.NewJSONHandler(os.Stderr, nil))

func (s Store) workerJob(ctx context.Context, p access.Identity, w Work) (Job, Preview, error) {
	tx, a, e := access.BeginStaff(ctx, s.DB, p, false)
	if e != nil {
		return Job{}, Preview{}, e
	}
	defer pgtx.Rollback(tx)
	v, e := owned(ctx, tx, a, w.CandidateID, false)
	if e != nil {
		return Job{}, Preview{}, e
	}
	if v.SHA256 != w.BundleSHA256 {
		return Job{}, Preview{}, ErrGate
	}
	var j Job
	var issuer, subject string
	var expiry time.Time
	e = tx.QueryRow(ctx, `SELECT id::text,candidate_id::text,kind,state,generation,progress,owner_issuer,owner_subject,identity_expires FROM platform.catalogue_jobs WHERE id=$1 AND candidate_id=$2`, w.JobID, w.CandidateID).Scan(&j.ID, &j.CandidateID, &j.Kind, &j.State, &j.Generation, &j.Progress, &issuer, &subject, &expiry)
	if e != nil {
		return Job{}, Preview{}, access.ErrNotFound
	}
	if issuer != a.Issuer || subject != a.Subject || !time.Now().Before(expiry) {
		return Job{}, Preview{}, access.ErrDenied
	}
	if j.Generation != w.Generation || (j.State != "queued" && j.State != "running" && j.State != "complete") {
		return Job{}, Preview{}, ErrState
	}
	return j, v, a.Commit(ctx, tx)
}

// Dispatch keeps one distributed session lock until the synchronous executor and
// its native children finish. Connection loss/current delegation/cancel/restart
// fences cancel the executor; final completion rechecks all guards. It never
// admits/publishes a source, impersonates a renewed actor or approves a review.
func (w Worker) Dispatch(parent context.Context, p access.Identity, work Work) (receipt Receipt, returned error) {
	started := time.Now()
	stage := "binding"
	var entropy [16]byte
	_, _ = rand.Read(entropy[:])
	run := hex.EncodeToString(entropy[:])
	defer func() {
		if returned != nil {
			cause := "worker_unavailable"
			switch {
			case errors.Is(returned, ErrInput):
				cause = "binding_invalid"
			case errors.Is(returned, ErrState):
				cause = "job_fenced"
			case errors.Is(returned, ErrGate):
				cause = "bundle_mismatch"
			case errors.Is(returned, access.ErrIdempotencyConflict):
				cause = "execution_plan_conflict"
			case errors.Is(returned, access.ErrDenied) || errors.Is(returned, access.ErrUnauthenticated):
				cause = "authority_denied"
			case parent.Err() != nil:
				cause = "context_unavailable"
			}
			workerLog.ErrorContext(parent, "catalogue_worker_failed", "operation", "catalogue_worker", "stage", stage, "run_id", run, "duration_seconds", time.Since(started).Seconds(), "error_kind", cause)
		}
	}()
	if w.Locks == nil || w.Execute == nil || w.Store.DB == nil || w.Store.DB == w.Locks || !uuidPattern.MatchString(work.CandidateID) || !uuidPattern.MatchString(work.JobID) || !hashPattern.MatchString(work.BundleSHA256) || !hashPattern.MatchString(work.PlanSHA256) || work.Generation < 1 || work.Generation > MaxAttempts {
		return receipt, ErrInput
	}
	ctx, cancel := context.WithTimeout(parent, 30*time.Minute)
	defer cancel()
	stage = "distributed_claim"
	claim, c := context.WithTimeout(ctx, time.Second)
	conn, e := w.Locks.Acquire(claim)
	c()
	if e != nil {
		return receipt, access.ErrUnavailable
	}
	defer conn.Release()
	var locked bool
	if e = conn.QueryRow(ctx, `SELECT pg_try_advisory_lock(hashtextextended($1,271026))`, work.JobID).Scan(&locked); e != nil || !locked {
		return receipt, ErrState
	}
	defer func() {
		cleanup, c := context.WithTimeout(context.Background(), time.Second)
		defer c()
		var unlocked bool
		if conn.QueryRow(cleanup, `SELECT pg_advisory_unlock(hashtextextended($1,271026))`, work.JobID).Scan(&unlocked) != nil || !unlocked {
			_ = conn.Conn().Close(cleanup)
		}
	}()
	stage = "current_authority"
	j, v, e := w.Store.workerJob(ctx, p, work)
	if e != nil {
		return receipt, e
	}
	key := fmt.Sprintf("worker-%s-%d", work.JobID, work.Generation)
	start := Step{Action: "start", Generation: work.Generation, ExecutionSHA256: work.PlanSHA256}
	if _, e = w.Store.StepJob(ctx, p, key+"-start", work.CandidateID, work.JobID, start); e != nil {
		return receipt, e
	}
	// Redelivered running/completed jobs replay the same start receipt. An
	// unexpected externally-started job has no receipt and cannot be adopted.
	j, v, e = w.Store.workerJob(ctx, p, work)
	if e != nil {
		return receipt, e
	}
	watchDone := make(chan struct{})
	watchExited := make(chan struct{})
	fault := make(chan error, 1)
	go func() {
		defer close(watchExited)
		ticker := time.NewTicker(200 * time.Millisecond)
		defer ticker.Stop()
		for {
			select {
			case <-watchDone:
				return
			case <-ctx.Done():
				return
			case <-ticker.C:
				probe, done := context.WithTimeout(ctx, time.Second)
				_, _, err := w.Store.workerJob(probe, p, work)
				if err == nil {
					err = conn.Ping(probe)
				}
				done()
				if err != nil {
					fault <- err
					cancel()
					return
				}
			}
		}
	}()
	stage = "execute"
	out, e := w.Execute(ctx, j, v)
	close(watchDone)
	<-watchExited
	select {
	case err := <-fault:
		return receipt, err
	default:
	}
	if e != nil {
		return receipt, e
	}
	if ctx.Err() != nil {
		return receipt, ctx.Err()
	}
	if out.PlanSHA256 != work.PlanSHA256 || !hashPattern.MatchString(out.EvidenceSHA256) {
		return receipt, ErrGate
	}
	stage = "completion_fence"
	if _, _, e = w.Store.workerJob(ctx, p, work); e != nil {
		return receipt, e
	}
	return w.Store.StepJob(ctx, p, key+"-complete", work.CandidateID, work.JobID, Step{Action: "complete", Generation: work.Generation, Progress: 100, ResultSHA256: work.BundleSHA256, Reviews: out.Reviews, ExecutionSHA256: work.PlanSHA256, EvidenceSHA256: out.EvidenceSHA256})
}
