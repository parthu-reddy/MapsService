// Package securityrecovery reconciles a restored database with the independent
// security journal before the recovery fence opens a protected scope
// (docs/development/RECOVERY-SECURITY-FENCE.md). For each scope it supplies the
// fence's three trusted review callbacks:
//
//   - ReconcileHistory loads and authenticates the whole journal, refuses one
//     that lacks a file or does not reach back past the restored database's
//     newest authority event, and replays every journaled revoke and withdrawal through its
//     owning domain with the original internal idempotency key: an applied
//     change replays its stored receipt; a lost one is applied again.
//   - Invalidate drives the outbox until every reconciled resource's delivered
//     invalidation watermark equals its current authority epoch, so search,
//     public metadata and route enrichment projections and epoch-pinned export
//     results reflect the reconciled state.
//   - VerifyCurrent independently reads the effective state: each replayed
//     event is recorded, and where it is still the resource's newest event the
//     grant is absent or the resource is unpublished.
//
// Where history is lost, an administrator's signed approval can stand in for the
// lost part (reapprove.go). It is used only when the operator starts the edge with
// it; what the journal does hold is replayed all the same.
//
// A missing, unauthenticated or non-covering journal, an unknown resource kind
// or a failed replay leaves the scope fenced. Nothing here infers safety from
// the absence of a revocation in the restored data.
package securityrecovery

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"sync"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/recoveryfence"
	"mapsservice.local/maps/internal/securityjournal"
)

var (
	ErrCoverage    = errors.New("security journal does not cover the restore point")
	ErrUnsupported = errors.New("journaled change has no replay adapter")
	ErrReplay      = errors.New("journaled change could not be replayed")
	ErrPending     = errors.New("reconciled invalidations not yet delivered")
	ErrState       = errors.New("effective state contradicts the reconciled history")
)

// Replayer re-applies one journaled withdrawal through its owning domain.
type Replayer func(context.Context, access.Identity, access.Mutation) (access.Receipt, error)

// Domain is one authority ledger: the spatial or the routing schema.
type Domain struct {
	// Schema is the trusted SQL schema, "spatial" or "routing".
	Schema    string
	Authority access.Store
	// Withdraw maps a resource kind to its withdrawal replay. Revokes replay
	// generically through the authority ledger.
	Withdraw map[string]Replayer
	// Scope assigns a resource kind to its fence scope.
	Scope func(kind string) recoveryfence.Scope
}

type outcome struct {
	domain  *Domain
	command access.Mutation
	receipt access.Receipt
	kind    string
	lost    bool
}

// Report is the last completed reconciliation of one scope, for logs/evidence.
type Report struct {
	Scope          string            `json:"scope"`
	JournalSince   time.Time         `json:"journal_since"`
	JournalFiles   map[string]string `json:"journal_files_sha256"`
	Replayed       int               `json:"replayed_lost"`
	AlreadyApplied int               `json:"already_applied"`
	Absent         int               `json:"resource_absent_after_restore"`
}

type Reconciler struct {
	Dir     string
	Key     []byte
	Domains []*Domain
	Logger  *slog.Logger
	// Approval, when set, replaces the history check for the scopes it names
	// (reapprove.go). Journal records that it did.
	Approval *Approval
	Journal  *securityjournal.Writer

	closing  sync.Mutex
	closed   map[string]outcome
	mu       sync.Mutex
	outcomes map[recoveryfence.Scope][]outcome
	reports  map[recoveryfence.Scope]Report
}

type actor struct{ issuer, subject string }

func (a actor) Authority() (string, string, bool, time.Time) {
	return a.issuer, a.subject, true, time.Now().Add(time.Minute)
}

func (r *Reconciler) domain(routing bool) *Domain {
	for _, d := range r.Domains {
		if (d.Schema == "routing") == routing {
			return d
		}
	}
	return nil
}

func (r *Reconciler) query(ctx context.Context, d *Domain, f func(pgx.Tx) error) error {
	tx, err := d.Authority.DB.Begin(ctx)
	if err != nil {
		return access.ErrUnavailable
	}
	defer tx.Rollback(context.WithoutCancel(ctx))
	return f(tx)
}

// Review returns the fence callbacks for one scope. Jobs covers every
// journaled change: export results span both ledgers.
func (r *Reconciler) Review(scope recoveryfence.Scope) recoveryfence.Review {
	logged := func(stage string, f func(context.Context, recoveryfence.Scope) error) func(context.Context) error {
		return func(ctx context.Context) error {
			started := time.Now()
			err := f(ctx, scope)
			if err != nil && r.Logger != nil {
				r.Logger.Warn("recovery_reconcile_failed", "operation", "recovery_reconcile", "stage", stage, "scope", scope.String(), "elapsed_ms", time.Since(started).Milliseconds(), "error_kind", Kind(err))
			}
			return err
		}
	}
	if r.Approval != nil && r.Approval.names(scope) {
		return recoveryfence.Review{
			ReconcileHistory: logged("reapproval", r.reapprove),
			Invalidate:       logged("invalidate", r.invalidate),
			VerifyCurrent:    logged("verify_current", r.verifyReapproved),
		}
	}
	return recoveryfence.Review{
		ReconcileHistory: logged("history", r.reconcile),
		Invalidate:       logged("invalidate", r.invalidate),
		VerifyCurrent:    logged("verify_current", r.verify),
	}
}

// Kind is a safe, payload-free failure class for logs and evidence.
func Kind(err error) string {
	for _, c := range []struct {
		err  error
		kind string
	}{
		{securityjournal.ErrIntegrity, "journal_integrity"}, {securityjournal.ErrUnavailable, "journal_unavailable"},
		{securityjournal.ErrConfiguration, "journal_configuration"}, {ErrCoverage, "journal_coverage"},
		{securityjournal.ErrSpent, "approval_spent"}, {ErrApproval, "approval_invalid"}, {ErrExpired, "approval_expired"}, {ErrLedger, "approval_other_database"},
		{ErrUnreviewed, "approval_incomplete"},
		{ErrUnsupported, "replay_unsupported"}, {ErrReplay, "replay_failed"}, {ErrPending, "invalidation_pending"},
		{ErrState, "state_contradiction"}, {context.DeadlineExceeded, "timeout"}, {context.Canceled, "cancelled"},
		{access.ErrUnavailable, "database_unavailable"},
	} {
		if errors.Is(err, c.err) {
			return c.kind
		}
	}
	return "unclassified"
}

func (r *Reconciler) reconcile(ctx context.Context, scope recoveryfence.Scope) error {
	h, err := securityjournal.Load(ctx, r.Dir, r.Key)
	if err != nil {
		return err
	}
	if h.Unproven(scope.String()) {
		return ErrCoverage
	}
	for _, d := range r.Domains {
		if h.Approval != "" {
			// History before the last loss is not in the journal. The approval that
			// stands in for it covers the database it was made for, and no other copy.
			if err := r.descends(ctx, d, h.Ledgers[d.Schema], func(s string) time.Time { return h.Opened(h.Approval, s) }); errors.Is(err, ErrLedger) {
				return ErrCoverage
			} else if err != nil {
				return err
			}
			continue
		}
		var newest *time.Time
		if err := r.query(ctx, d, func(tx pgx.Tx) error {
			return tx.QueryRow(ctx, `SELECT max(recorded_at) FROM `+d.Schema+`.permission_events`).Scan(&newest)
		}); err != nil {
			return access.ErrUnavailable
		}
		// The journal must already have existed when the restored database's
		// newest authority event was written; otherwise changes between that
		// point and the journal's start are unknowable.
		if newest != nil && h.Since.After(*newest) {
			return ErrCoverage
		}
	}
	outcomes, report, err := r.replay(ctx, scope, h)
	if err != nil {
		return err
	}
	r.store(scope, outcomes, report)
	return nil
}

func (r *Reconciler) store(scope recoveryfence.Scope, outcomes []outcome, report Report) {
	r.mu.Lock()
	defer r.mu.Unlock()
	if r.outcomes == nil {
		r.outcomes, r.reports = map[recoveryfence.Scope][]outcome{}, map[recoveryfence.Scope]Report{}
	}
	r.outcomes[scope], r.reports[scope] = outcomes, report
}

// replay applies every journaled change of the scope through its owning domain,
// with the original key and actor. One that the database still has answers with
// its stored receipt; a lost one is applied again.
func (r *Reconciler) replay(ctx context.Context, scope recoveryfence.Scope, h securityjournal.History) ([]outcome, Report, error) {
	report := Report{Scope: scope.String(), JournalSince: h.Since, JournalFiles: h.Files}
	outcomes := []outcome{}
	for _, line := range h.Entries {
		e := line.Entry
		d := r.domain(e.Routing)
		if d == nil {
			return nil, report, ErrUnsupported
		}
		var kind string
		err := r.query(ctx, d, func(tx pgx.Tx) error {
			return tx.QueryRow(ctx, `SELECT kind FROM `+d.Schema+`.resource_authorities WHERE id=$1`, e.Command.ID).Scan(&kind)
		})
		if errors.Is(err, pgx.ErrNoRows) {
			// Created after the restore point and lost with it: nothing restored
			// can expose it.
			report.Absent++
			continue
		}
		if err != nil {
			return nil, report, access.ErrUnavailable
		}
		if scope != recoveryfence.Jobs && d.Scope(kind) != scope {
			continue
		}
		// original: the acknowledged event survived the restore. applied: some
		// receipt for this keyed command exists (the original or an earlier replay).
		var original bool
		if err := r.query(ctx, d, func(tx pgx.Tx) error {
			return tx.QueryRow(ctx, `SELECT EXISTS(SELECT FROM `+d.Schema+`.permission_events WHERE id=$1)`, e.Receipt.EventID).Scan(&original)
		}); err != nil {
			return nil, report, access.ErrUnavailable
		}
		applied, err := d.Authority.Applied(ctx, e.ActorIssuer, e.ActorSubject, e.Command.Key)
		if err != nil {
			return nil, report, err
		}
		who := actor{e.ActorIssuer, e.ActorSubject}
		c := e.Command
		replaying := access.Replaying(ctx)
		var receipt access.Receipt
		switch c.Action {
		case "revoke":
			c.Guard = func(_ context.Context, _ pgx.Tx, res access.Resource) error {
				if res.Kind != kind {
					return access.ErrNotFound
				}
				return nil
			}
			receipt, err = d.Authority.Mutate(replaying, who, c, nil)
		case "withdraw":
			replay := d.Withdraw[kind]
			if replay == nil {
				return nil, report, ErrUnsupported
			}
			receipt, err = replay(replaying, who, c)
		default:
			return nil, report, ErrUnsupported
		}
		if err != nil || receipt.ResourceID != c.ID || receipt.EventID == "" || original && receipt != e.Receipt {
			return nil, report, fmt.Errorf("%w: %s", ErrReplay, c.Action)
		}
		if applied {
			report.AlreadyApplied++
		} else {
			report.Replayed++
		}
		outcomes = append(outcomes, outcome{d, c, receipt, kind, !applied})
	}
	return outcomes, report, nil
}

func (r *Reconciler) current(scope recoveryfence.Scope) []outcome {
	r.mu.Lock()
	defer r.mu.Unlock()
	return r.outcomes[scope]
}

func (r *Reconciler) invalidate(ctx context.Context, scope recoveryfence.Scope) error {
	policy := access.DispatchPolicy{MaxAttempts: 8, BaseDelay: time.Second, MaxDelay: time.Minute}
	for {
		pending := false
		for _, o := range r.current(scope) {
			var due, dead int
			var watermark, epoch int64
			err := r.query(ctx, o.domain, func(tx pgx.Tx) error {
				return tx.QueryRow(ctx, `SELECT
					(SELECT count(*) FROM `+o.domain.Schema+`.mutation_outbox WHERE resource_id=$1 AND delivered_at IS NULL AND dead_lettered_at IS NULL),
					(SELECT count(*) FROM `+o.domain.Schema+`.mutation_outbox WHERE resource_id=$1 AND dead_lettered_at IS NOT NULL),
					COALESCE((SELECT epoch FROM `+o.domain.Schema+`.resource_invalidations WHERE resource_id=$1),0),
					(SELECT epoch FROM `+o.domain.Schema+`.resource_authorities WHERE id=$1)`, o.command.ID).Scan(&due, &dead, &watermark, &epoch)
			})
			if err != nil {
				return access.ErrUnavailable
			}
			if dead > 0 {
				return ErrPending
			}
			if due > 0 || watermark != epoch {
				pending = true
				if _, err := o.domain.Authority.Dispatch(ctx, policy, 50, o.domain.Authority.InvalidationSink()); err != nil {
					return err
				}
			}
		}
		if !pending {
			return nil
		}
		select {
		case <-ctx.Done():
			return ErrPending
		case <-time.After(50 * time.Millisecond):
		}
	}
}

// settled checks that every applied change still holds in the current state.
func (r *Reconciler) settled(ctx context.Context, scope recoveryfence.Scope) error {
	for _, o := range r.current(scope) {
		err := r.query(ctx, o.domain, func(tx pgx.Tx) error {
			var newest string
			if err := tx.QueryRow(ctx, `SELECT id::text FROM `+o.domain.Schema+`.permission_events WHERE resource_id=$1 ORDER BY epoch DESC LIMIT 1`, o.command.ID).Scan(&newest); err != nil {
				return access.ErrUnavailable
			}
			var recorded bool
			if err := tx.QueryRow(ctx, `SELECT EXISTS(SELECT FROM `+o.domain.Schema+`.permission_events WHERE id=$1 AND resource_id=$2 AND operation=$3)`, o.receipt.EventID, o.command.ID, o.command.Action).Scan(&recorded); err != nil || !recorded {
				return ErrState
			}
			if newest != o.receipt.EventID {
				return nil // a later, retained change legitimately supersedes it
			}
			var unsafe bool
			switch o.command.Action {
			case "revoke":
				if err := tx.QueryRow(ctx, `SELECT EXISTS(SELECT FROM `+o.domain.Schema+`.resource_grants WHERE resource_id=$1 AND issuer=$2 AND subject=$3)`, o.command.ID, o.command.GranteeIssuer, o.command.GranteeSubject).Scan(&unsafe); err != nil {
					return access.ErrUnavailable
				}
				if !unsafe && scope == recoveryfence.Jobs && o.domain.Schema == "spatial" {
					// No completed export of the revoked grantee may still match
					// the current epoch.
					if err := tx.QueryRow(ctx, `SELECT EXISTS(SELECT FROM spatial.delivery_jobs j JOIN spatial.resource_authorities a ON a.id=j.resource_id WHERE j.resource_id=$1 AND j.issuer=$2 AND j.subject=$3 AND j.result_epoch=a.epoch)`, o.command.ID, o.command.GranteeIssuer, o.command.GranteeSubject).Scan(&unsafe); err != nil {
						return access.ErrUnavailable
					}
				}
			case "withdraw":
				if err := tx.QueryRow(ctx, `SELECT publication='published' FROM `+o.domain.Schema+`.resource_authorities WHERE id=$1`, o.command.ID).Scan(&unsafe); err != nil {
					return access.ErrUnavailable
				}
			}
			if unsafe {
				return ErrState
			}
			return nil
		})
		if err != nil {
			return err
		}
	}
	return nil
}

func (r *Reconciler) verify(ctx context.Context, scope recoveryfence.Scope) error {
	if err := r.settled(ctx, scope); err != nil {
		return err
	}
	r.mu.Lock()
	report := r.reports[scope]
	r.mu.Unlock()
	if r.Logger != nil {
		r.Logger.Info("recovery_reconciled", "operation", "recovery_reconcile", "stage", "verified", "scope", report.Scope, "replayed_lost", report.Replayed, "already_applied", report.AlreadyApplied, "resource_absent_after_restore", report.Absent, "journal_files", len(report.JournalFiles), "error_kind", "none")
	}
	return nil
}

// Reports returns the last verified-or-attempted reconciliation per scope.
func (r *Reconciler) Reports() []Report {
	r.mu.Lock()
	defer r.mu.Unlock()
	out := []Report{}
	for _, s := range []recoveryfence.Scope{recoveryfence.Areas, recoveryfence.Roads, recoveryfence.Controls, recoveryfence.Jobs} {
		if rep, ok := r.reports[s]; ok {
			out = append(out, rep)
		}
	}
	return out
}

// Run reconciles each scope until it opens or ctx ends. A failure is logged
// and retried: the callbacks are idempotent, and the fence stays closed.
func Run(ctx context.Context, f *recoveryfence.Fence, r *Reconciler, scopes []recoveryfence.Scope, every time.Duration) {
	logger := r.Logger
	if logger == nil {
		logger = slog.Default()
	}
	for _, scope := range scopes {
		go func() {
			for attempt := 1; ctx.Err() == nil && !f.Ready(scope); attempt++ {
				started := time.Now()
				review, release, mode := r.Review(scope), f.Reconcile, "history"
				if r.Approval != nil && r.Approval.names(scope) {
					release, mode = func(ctx context.Context, t recoveryfence.Ticket, s recoveryfence.Scope, v recoveryfence.Review) error {
						return f.Reapprove(ctx, t, s, v.ReconcileHistory, v.Invalidate, v.VerifyCurrent)
					}, "reapproval"
				}
				if err := release(ctx, f.Ticket(), scope, review); err == nil {
					logger.Info("recovery_scope_opened", "operation", "recovery_reconcile", "stage", "opened", "mode", mode, "scope", scope.String(), "attempt", attempt, "elapsed_ms", time.Since(started).Milliseconds(), "error_kind", "none")
					return
				}
				select {
				case <-ctx.Done():
				case <-time.After(every):
				}
			}
		}()
	}
}
