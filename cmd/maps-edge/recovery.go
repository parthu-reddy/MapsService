package main

import (
	"context"
	"errors"
	"log/slog"
	"os"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/privaterouting"
	"mapsservice.local/maps/internal/recoveryfence"
	"mapsservice.local/maps/internal/securityjournal"
	"mapsservice.local/maps/internal/securityrecovery"
)

// Recovery response buffering: 16 concurrent protected responses of at most
// 1.25 MB each (delivery results are bounded to 1 MiB) stay inside the fence's
// 20 MB aggregate bound.
const recoveryResponseBytes, recoveryResponses = 1_250_000, 16

type recovery struct {
	writer     *securityjournal.Writer
	fence      *recoveryfence.Fence
	reconciler *securityrecovery.Reconciler
}

func (r recovery) close() {
	if r.writer != nil {
		_ = r.writer.Close()
	}
}

func (r recovery) run(ctx context.Context) {
	if r.fence == nil {
		return
	}
	if r.reconciler == nil {
		slog.Error("recovery_reconcile_unavailable", "operation", "recovery_reconcile", "stage", "configuration", "error_kind", "journal_unavailable")
		return
	}
	securityrecovery.Run(ctx, r.fence, r.reconciler, recoveryScopes, 5*time.Second)
}

// configureRecovery installs the security journal (MAPS_SECURITY_JOURNAL_DIR,
// MAPS_SECURITY_JOURNAL_KEY_FILE, optional MAPS_INSTANCE) and, with
// MAPS_RECOVERY_MODE=fenced, a closed recovery fence and its reconciler. A
// fenced edge without a journal stays fenced: nothing can prove it current. An edge
// that cannot read its journal starts fenced in every mode: it still serves what needs
// no proof, refuses revokes and withdrawals, and opens once the journal reads again.
func configureRecovery(repo *areas.Repository, routing *privaterouting.Runtime) (recovery, error) {
	var out recovery
	dir := os.Getenv("MAPS_SECURITY_JOURNAL_DIR")
	mode := os.Getenv("MAPS_RECOVERY_MODE")
	var key []byte
	if dir != "" {
		var err error
		if key, err = securityjournal.ReadKey(os.Getenv("MAPS_SECURITY_JOURNAL_KEY_FILE")); err != nil {
			return out, err
		}
		// The name begins the files this process writes. Replicas of one service
		// share their configuration, so the default is the container hostname.
		instance := os.Getenv("MAPS_INSTANCE")
		if instance == "" {
			if instance, err = os.Hostname(); err != nil {
				return out, err
			}
		}
		ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
		out.writer, err = securityjournal.Open(ctx, dir, instance, key)
		cancel()
		if out.writer == nil {
			return out, err
		}
		if err != nil {
			slog.Error("security_journal_unusable", "operation", "edge_startup", "stage", "security_journal", "error_kind", securityrecovery.Kind(err),
				"effect", "protected_scopes_closed", "requested_mode", mode)
			if mode == "" {
				mode = "fenced"
			}
		}
		access.UseSecurityJournal(out.writer)
	}
	switch mode {
	case "":
		return out, nil
	case "fenced":
	default:
		out.close()
		return recovery{}, errors.New("unknown recovery mode")
	}
	fence, err := recoveryfence.New(recoveryScopes, recoveryResponseBytes, recoveryResponses, slog.Default())
	if err != nil {
		out.close()
		return recovery{}, err
	}
	out.fence = fence
	if dir == "" {
		return out, nil
	}
	rec := &securityrecovery.Reconciler{Dir: dir, Key: key, Logger: slog.Default(), Journal: out.writer}
	// Lost history: the operator starts the edge with the administrator's signed
	// approval. A bad one stops the start; it is never skipped.
	if path := os.Getenv("MAPS_RECOVERY_APPROVAL_FILE"); path != "" {
		if rec.Approval, err = securityrecovery.LoadApproval(path, os.Getenv("MAPS_RECOVERY_APPROVER")); err != nil {
			out.close()
			return recovery{}, err
		}
	}
	if repo != nil {
		rec.Domains = append(rec.Domains, &securityrecovery.Domain{Schema: "spatial", Authority: repo.Authority,
			Withdraw: map[string]securityrecovery.Replayer{"metadata": metadata.SpatialStore{Authority: repo.Authority}.ReplayWithdraw},
			Scope:    func(string) recoveryfence.Scope { return recoveryfence.Areas }})
	}
	if routing != nil {
		withdraw := map[string]securityrecovery.Replayer{}
		if routing.Roads != nil {
			withdraw["metadata"] = routing.Roads.ReplayWithdraw
		}
		rec.Domains = append(rec.Domains, &securityrecovery.Domain{Schema: "routing", Authority: routing.Authority, Withdraw: withdraw,
			Scope: func(kind string) recoveryfence.Scope {
				if kind == "routing_control" {
					return recoveryfence.Controls
				}
				return recoveryfence.Roads
			}})
	}
	out.reconciler = rec
	return out, nil
}
