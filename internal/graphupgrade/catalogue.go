package graphupgrade

import (
	"context"
	"encoding/json"
	"errors"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/catalogue"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/releases"
)

// ReviewedProof identifies a complete immutable queue and its actual decisions.
// Digests contain no publication authority and expose no reasons or geometry.
type ReviewedProof struct {
	ID, ProofSHA256, DecisionSHA256 string
	Target                          releases.Fence
}

// WithReviewed holds current release admissions and every referenced subject's
// authority until the consumer commits. Nested reads borrow the same routing
// transaction; the consumer uses its separately scoped catalogue connection.
// A historical queue read alone is deliberately insufficient for publication.
func (s Store) WithReviewed(ctx context.Context, p access.Identity, id string, consume func(context.Context, ReviewedProof) error) error {
	if consume == nil || s.Releases == nil {
		return ErrInput
	}
	view, err := s.Read(ctx, p, id)
	if err != nil {
		return err
	}
	return s.Releases.Hold(ctx, []releases.Fence{view.Source, view.Target}, func(ctx context.Context, _ []releases.Snapshot) error {
		tx, err := s.DB.Begin(ctx)
		if err != nil {
			return access.ErrUnavailable
		}
		defer func() {
			cleanup, cancel := context.WithTimeout(context.Background(), time.Second)
			defer cancel()
			_ = tx.Rollback(cleanup)
		}()
		// This is a held read transaction: releasing locks after a consumer
		// commit cannot turn that already committed effect into a failed result.
		var reviewed ReviewedProof
		err = access.NewRouting(borrowed{tx}).Apply(ctx, p, "history", id, 0, func(ctx context.Context, tx pgx.Tx, _ access.Resource) error {
			reader := s
			reader.DB = borrowed{tx}
			j, err := reader.Read(ctx, p, id)
			if err != nil {
				return err
			}
			if j.Source != view.Source || j.Target != view.Target || j.State != "complete" || len(j.Items) == 0 {
				return ErrState
			}
			type decisionPin struct {
				ID, Action, ReasonSHA256, State string
				Revision                        int64
				Generation                      int
			}
			decisions := []decisionPin{}
			for _, item := range j.Items {
				if item.State == "review_required" || item.Availability == "source_revision_changed" || item.ResultRevision < 1 {
					return ErrState
				}
				var action, reason string
				var result int64
				var generation int
				if err = tx.QueryRow(ctx, `SELECT decision,reason,result_revision,generation FROM routing.graph_upgrade_decisions WHERE job_id=$1 AND resource_id=$2`, id, item.ID).Scan(&action, &reason, &result, &generation); err != nil {
					return access.ErrUnavailable
				}
				if result != item.ResultRevision || generation < 1 || generation > j.Generation ||
					!(action == "accept" && item.Kind == "road_section" && item.State == "matched" ||
						action == "quarantine" && item.Kind != "saved_route" && item.State == "quarantined" ||
						action == "retain" && item.Kind == "saved_route" && item.State == "history_retained") {
					return ErrState
				}
				decisions = append(decisions, decisionPin{item.ID, action, digest.Hex([]byte(reason)), item.State, result, generation})
			}
			proof := catalogueQueueProof(j)
			decision, _ := json.Marshal([]any{"graph-upgrade-decisions-v1", proof, j.Revision, j.Generation, decisions})
			reviewed = ReviewedProof{id, proof, digest.Hex(decision), j.Target}
			return nil
		})
		if err != nil {
			return err
		}
		return consume(ctx, reviewed)
	})
}

// CatalogueReview is constructed by the trusted host for one candidate bundle
// and exact target admission. It never infers that layers belong to a graph,
// approves a road decision, admits a source, or mounts a privileged endpoint.
type CatalogueReview struct {
	Upgrade      Store
	Catalogue    catalogue.Store
	CandidateID  string
	BundleSHA256 string
	Target       releases.Fence
}

func (b CatalogueReview) Resolve(ctx context.Context, p access.Identity, key, job string, ref catalogue.ReviewRef, decision string) (catalogue.Receipt, error) {
	started := time.Now()
	stage := "candidate_binding"
	var result catalogue.Receipt
	view, err := b.Catalogue.Preview(ctx, p, b.CandidateID)
	if err == nil && (view.SHA256 != b.BundleSHA256 || !uuid.MatchString(ref.ID)) {
		err = catalogue.ErrGate
	}
	if err == nil {
		stage = "current_graph_review"
		err = b.Upgrade.WithReviewed(ctx, p, ref.ID, func(ctx context.Context, proof ReviewedProof) error {
			if proof.Target != b.Target || proof.ProofSHA256 != ref.ProofSHA256 || proof.DecisionSHA256 != decision {
				return catalogue.ErrGate
			}
			verified := b.Catalogue
			verified.VerifyRebinding = func(_ context.Context, actual catalogue.ReviewRef, actualDecision string) error {
				if actual != ref || actualDecision != decision {
					return catalogue.ErrGate
				}
				return nil
			}
			stage = "catalogue_resolution"
			var e error
			result, e = verified.ResolveReview(ctx, p, key, b.CandidateID, job, ref, decision)
			return e
		})
	}
	if err != nil {
		// Reuse the safe sink: finite stage/classification, correlation and duration;
		// no candidate, queue, reason, geometry or arbitrary database error text.
		kind := "review_unavailable"
		switch {
		case errors.Is(err, catalogue.ErrGate):
			kind = "review_pin_mismatch"
		case errors.Is(err, ErrState):
			kind = "review_incomplete_or_stale"
		case errors.Is(err, access.ErrDenied) || errors.Is(err, access.ErrNotFound) || errors.Is(err, access.ErrUnauthenticated):
			kind = "authority_denied"
		case errors.Is(err, releases.ErrGate):
			kind = "release_admission_refused"
		case errors.Is(err, access.ErrUnavailable):
			kind = "dependency_unavailable"
		}
		nativeFailure(ctx, started, stage, kind)
	}
	return result, err
}
