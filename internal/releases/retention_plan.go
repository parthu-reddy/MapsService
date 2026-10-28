package releases

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"log/slog"
	"sort"
	"time"

	"mapsservice.local/maps/internal/access"
)

const MaxRetentionSets = 1024

// RetentionRules is trusted host policy, never browser input. The current
// operator selection is24hours and at least1previous distinct release set.
type RetentionRules struct {
	RollbackWindow  time.Duration
	MinimumPrevious int
}
type RetainedSet struct {
	SHA256     string         `json:"sha256"`
	Revision   int64          `json:"revision"`
	Reasons    []string       `json:"reasons"`
	Components map[string]Ref `json:"components"`
}
type ComponentReferences struct {
	DescriptorSHA256 string   `json:"descriptor_sha256"`
	PayloadSHA256    string   `json:"payload_sha256"`
	AllSets          []string `json:"all_sets"`
	ProtectedSets    []string `json:"protected_sets"`
}
type RetentionInventory struct {
	Active                   string                `json:"active"`
	ActiveRevision           int64                 `json:"active_revision"`
	DatabaseTime             time.Time             `json:"database_time"`
	MinimumPreviousAvailable int                   `json:"minimum_previous_available"`
	MinimumPreviousSatisfied bool                  `json:"minimum_previous_satisfied"`
	Protected                []RetainedSet         `json:"protected"`
	OutsideRollbackPolicy    []string              `json:"outside_rollback_policy"`
	Components               []ComponentReferences `json:"components"`
}

func (r RetentionRules) valid() bool {
	return r.RollbackWindow >= time.Second && r.RollbackWindow <= 24*time.Hour && r.MinimumPrevious >= 1 && r.MinimumPrevious <= MaxRetentionSets
}

// InspectRetention freezes the publication pointer, reviewed sets and component
// descriptor references while the trusted bounded inventory callback runs. Its
// output is a rollback-policy inventory, not permission to delete files. Native
// file ownership, all saved/session/in-flight references, drain and storage
// fences remain mandatory for a collector. No user or registry row is mutated.
func (s Store) InspectRetention(parent context.Context, rules RetentionRules, fn func(context.Context, RetentionInventory) error) (err error) {
	if !s.Engineering || s.DB == nil || !rules.valid() || fn == nil {
		return ErrInput
	}
	ctx, cancel := context.WithTimeout(parent, 6*time.Second)
	defer cancel()
	started := time.Now()
	stage := "begin"

	var entropy [16]byte
	if _, err = rand.Read(entropy[:]); err != nil {
		return access.ErrUnavailable
	}
	runID := hex.EncodeToString(entropy[:])
	defer func() {
		if err == nil {
			return
		}
		cause := "input_rejected"
		switch {
		case ctx.Err() != nil:
			cause = "context_unavailable"
		case errors.Is(err, access.ErrUnavailable):
			cause = "dependency_unavailable"
		case errors.Is(err, ErrCompatibility):
			cause = "reference_integrity"
		case errors.Is(err, ErrQuota):
			cause = "reference_limit"
		case stage == "callback":
			cause = "callback_rejected"
		}
		slog.ErrorContext(ctx, "release_retention_inventory_failed", "operation", "release_retention_inventory", "stage", stage, "error_kind", cause, "run_id", runID, "duration_seconds", time.Since(started).Seconds())
	}()

	tx, err := s.DB.Begin(ctx)
	if err != nil {
		return access.ErrUnavailable
	}
	defer rollback(tx)
	if _, err = tx.Exec(ctx, `SET LOCAL lock_timeout='2s';SET LOCAL statement_timeout='4s';SET LOCAL idle_in_transaction_session_timeout='8s'`); err != nil {
		return access.ErrUnavailable
	}
	stage = "publication"
	var active *string
	var revision int64
	if err = tx.QueryRow(ctx, `SELECT release_sha256,revision FROM platform.release_active WHERE singleton FOR SHARE`).Scan(&active, &revision); err != nil {
		return access.ErrUnavailable
	}
	journal, err := readPublicationJournal(ctx, tx, active, revision)
	if err != nil {
		return err
	}
	stage = "sets"
	rows, err := tx.Query(ctx, `SELECT sha256,document,revision,state FROM platform.release_sets ORDER BY sha256 LIMIT 1025 FOR SHARE`)
	if err != nil {
		return access.ErrUnavailable
	}
	sets := map[string]candidate{}
	for rows.Next() {
		var hash string
		var raw []byte
		var set candidate
		if rows.Scan(&hash, &raw, &set.Revision, &set.State) != nil {
			rows.Close()
			return access.ErrUnavailable
		}
		m, e := Decode(raw)
		if e != nil || digest(raw) != hash || set.Revision < 1 || len(sets) >= MaxRetentionSets {
			rows.Close()
			return access.ErrUnavailable
		}
		set.Manifest = m
		sets[hash] = set
	}
	err = rows.Err()
	rows.Close()
	if err != nil {
		return access.ErrUnavailable
	}
	var now time.Time
	if err = tx.QueryRow(ctx, `SELECT clock_timestamp()`).Scan(&now); err != nil {
		return access.ErrUnavailable
	}
	out, err := planRetention(sets, journal, active, revision, now, rules)
	if err != nil {
		return err
	}
	stage = "components"
	// One bounded batch, not a per-set or per-component database query fan-out.
	references := map[string]*ComponentReferences{}
	for hash, set := range sets {
		for _, ref := range set.Manifest.Components {
			x := references[ref.SHA256]
			if x == nil {
				x = &ComponentReferences{DescriptorSHA256: ref.SHA256, AllSets: []string{}, ProtectedSets: []string{}}
				references[ref.SHA256] = x
			}
			x.AllSets = append(x.AllSets, hash)
		}
	}
	if len(references) > MaxGCReferences {
		return ErrQuota
	}
	ids := make([]string, 0, len(references))
	for id := range references {
		ids = append(ids, id)
	}
	sort.Strings(ids)
	artifacts, err := tx.Query(ctx, `SELECT sha256,document,payload_sha256 FROM platform.release_artifacts WHERE sha256=ANY($1::text[]) ORDER BY sha256 FOR SHARE`, ids)
	if err != nil {
		return access.ErrUnavailable
	}
	found := map[string]Artifact{}
	for artifacts.Next() {
		var id, payload string
		var raw []byte
		if artifacts.Scan(&id, &raw, &payload) != nil {
			artifacts.Close()
			return access.ErrUnavailable
		}
		a, e := DecodeArtifact(raw)
		if e != nil || digest(raw) != id || a.PayloadSHA256 != payload {
			artifacts.Close()
			return ErrCompatibility
		}
		found[id] = a
		references[id].PayloadSHA256 = payload
	}
	err = artifacts.Err()
	artifacts.Close()
	if err != nil {
		return access.ErrUnavailable
	}
	if len(found) != len(references) {
		return ErrCompatibility
	}
	protected := map[string]bool{}
	for _, p := range out.Protected {
		protected[p.SHA256] = true
	}
	for _, set := range sets {
		descriptors := map[string]Artifact{}
		for kind, ref := range set.Manifest.Components {
			a := found[ref.SHA256]
			if a.Kind != kind || a.Release != ref.Release {
				return ErrCompatibility
			}
			descriptors[kind] = a
		}
		if Compatible(set.Manifest, descriptors) != nil {
			return ErrCompatibility
		}
	}
	for _, id := range ids {
		x := references[id]
		sort.Strings(x.AllSets)
		for _, hash := range x.AllSets {
			if protected[hash] {
				x.ProtectedSets = append(x.ProtectedSets, hash)
			}
		}
		out.Components = append(out.Components, *x)
	}
	stage = "callback"
	if ctx.Err() != nil {
		return access.ErrUnavailable
	}
	err = fn(ctx, out)
	if err != nil {
		return err
	}
	if ctx.Err() != nil {
		return access.ErrUnavailable
	}
	return nil
}

func planRetention(sets map[string]candidate, journal []publication, active *string, revision int64, now time.Time, rules RetentionRules) (RetentionInventory, error) {
	out := RetentionInventory{ActiveRevision: revision, DatabaseTime: now, Protected: []RetainedSet{}, OutsideRollbackPolicy: []string{}, Components: []ComponentReferences{}}
	if !rules.valid() || now.IsZero() {
		return out, ErrInput
	}
	if active != nil {
		out.Active = *active
		if _, ok := sets[*active]; !ok {
			return out, access.ErrUnavailable
		}
	}
	latest := map[string]int{}
	for i, p := range journal {
		if p.at.After(now) {
			return out, access.ErrUnavailable
		}
		if _, ok := sets[p.receipt.SHA256]; !ok {
			return out, access.ErrUnavailable
		}
		latest[p.receipt.SHA256] = i
	}
	prior := map[string]bool{}
	for i := len(journal) - 1; i >= 0 && len(prior) < rules.MinimumPrevious; i-- {
		hash := journal[i].receipt.SHA256
		if hash != out.Active {
			set := sets[hash]
			event := journal[latest[hash]]
			if set.State == "admitted" && set.Revision == event.receipt.CandidateRevision {
				prior[hash] = true
			}
		}
	}
	out.MinimumPreviousAvailable = len(prior)
	out.MinimumPreviousSatisfied = len(prior) >= rules.MinimumPrevious
	hashes := make([]string, 0, len(sets))
	for hash := range sets {
		hashes = append(hashes, hash)
	}
	sort.Strings(hashes)
	for _, hash := range hashes {
		set := sets[hash]
		reasons := []string{}
		if hash == out.Active {
			reasons = append(reasons, "active")
		}
		if prior[hash] {
			reasons = append(reasons, "minimum_previous")
		}
		index, published := latest[hash]
		if !published {
			reasons = append(reasons, "unpublished_candidate")
		} else {
			event := journal[index]
			if set.State != "admitted" {
				reasons = append(reasons, "prior_review_unavailable")
			}
			if event.receipt.CandidateRevision != set.Revision {
				reasons = append(reasons, "review_generation_changed")
			}
			// Retirement is the next publication event, not collection/startup time.
			// Keep exact cutoff equality; only strictly older sets leave this policy.
			if index+1 == len(journal) {
				reasons = append(reasons, "latest_publication")
			} else if !journal[index+1].at.Add(rules.RollbackWindow).Before(now) {
				reasons = append(reasons, "rollback_window")
			}
		}
		if len(reasons) > 0 {
			out.Protected = append(out.Protected, RetainedSet{hash, set.Revision, reasons, set.Manifest.Components})
		} else {
			out.OutsideRollbackPolicy = append(out.OutsideRollbackPolicy, hash)
		}
	}
	return out, nil
}
