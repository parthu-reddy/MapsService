// Package graphupgrade owns bounded, private graph-upgrade orchestration. It
// never changes release pointers, record publication, saved paths or approvals.
package graphupgrade

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"regexp"
	"strings"
	"time"
	"unicode/utf8"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/releases"
	"mapsservice.local/maps/internal/roads"
)

const MaxItems = 128
const MaxJobs = 32
const MaxAttempts = 8

var ErrInput = errors.New("INVALID_GRAPH_UPGRADE")
var ErrState = errors.New("GRAPH_UPGRADE_STATE_CONFLICT")
var ErrQuota = errors.New("GRAPH_UPGRADE_QUOTA")
var uuid = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)
var keyPattern = regexp.MustCompile(`^[A-Za-z0-9_-]{16,128}$`)

type Admission interface {
	Hold(context.Context, []releases.Fence, func(context.Context, []releases.Snapshot) error) error
}
type ProfileBinding struct {
	ArtifactSHA256 string
	NativeID       string
}
type Store struct {
	DB                           access.Beginner
	Releases                     Admission
	Target                       *roads.Catalog
	SourceProfile, TargetProfile ProfileBinding
	native                       *nativeBinding
}
type Ref struct {
	ID       string `json:"id"`
	Revision int64  `json:"revision"`
}
type Plan struct {
	Source releases.Fence `json:"source"`
	Target releases.Fence `json:"target"`
	Items  []Ref          `json:"items"`
}
type Item struct {
	ID             string `json:"id"`
	Kind           string `json:"kind"`
	SourceRevision int64  `json:"source_revision"`
	SourceSHA256   string `json:"source_sha256"`
	State          string `json:"state"`
	Availability   string `json:"availability"`
	ResultRevision int64  `json:"result_revision,omitempty"`
}
type Job struct {
	ID         string         `json:"id"`
	Revision   int64          `json:"revision"`
	State      string         `json:"state"`
	Generation int            `json:"generation"`
	Source     releases.Fence `json:"source"`
	Target     releases.Fence `json:"target"`
	Catalog    string         `json:"catalog_sha256"`
	Items      []Item         `json:"items"`
	Admission  string         `json:"admission"`
}
type Decision struct {
	Action    string
	Reason    string
	Candidate *roads.Request
}

func hash(b []byte) string { v := sha256.Sum256(b); return hex.EncodeToString(v[:]) }
func command(p access.Identity, op, key string) (string, string, error) {
	if !keyPattern.MatchString(key) {
		return "", "", ErrInput
	}
	if p == nil {
		return "", "", access.ErrUnauthenticated
	}
	i, a, _, _ := p.Authority()
	raw, _ := json.Marshal([]string{i, a, op, key})
	h := hash(raw)
	return fmt.Sprintf("%s-%s-8%s-a%s-%s", h[:8], h[8:12], h[13:16], h[17:20], h[20:32]), hash([]byte(op + "\x00" + key)), nil
}
func validate(p Plan) error {
	if len(p.Items) < 1 || len(p.Items) > MaxItems {
		return ErrQuota
	}
	seen := map[string]bool{}
	for _, v := range p.Items {
		if !uuid.MatchString(v.ID) || v.Revision < 1 || seen[v.ID] {
			return ErrInput
		}
		seen[v.ID] = true
	}
	return nil
}
func (s Store) hold(ctx context.Context, p Plan, fn func(context.Context, []releases.Snapshot) error) error {
	if s.Releases == nil || s.Target == nil {
		return releases.ErrGate
	}
	return s.Releases.Hold(ctx, []releases.Fence{p.Source, p.Target}, func(ctx context.Context, sets []releases.Snapshot) error {
		if len(sets) != 2 || sets[0].Manifest == nil || sets[1].Manifest == nil {
			return releases.ErrGate
		}
		if s.native != nil {
			if err := s.native.matches(ctx, sets, s); err != nil {
				return err
			}
		}
		var cd roads.CatalogDocument
		if json.Unmarshal(s.Target.JSON(), &cd) != nil {
			return releases.ErrCompatibility
		}
		a, b := sets[0].Manifest.Components, sets[1].Manifest.Components
		if s.graphID(sets, 0) == s.graphID(sets, 1) || s.graphID(sets, 1) != cd.Graph || s.SourceProfile.ArtifactSHA256 != a["profiles"].SHA256 || s.TargetProfile.ArtifactSHA256 != b["profiles"].SHA256 || s.SourceProfile.NativeID == "" || s.TargetProfile.NativeID != cd.Profile {
			return releases.ErrCompatibility
		}
		return fn(ctx, sets)
	})
}

// source locks current authority/grants before returning any private bytes. It
// is called within a routing transaction; all locks survive the queue commit.
func source(ctx context.Context, tx pgx.Tx, p access.Identity, ref Ref, permission string) (Item, string, string, error) {
	var out Item
	out.ID = ref.ID
	out.SourceRevision = ref.Revision
	e := access.NewRouting(borrowed{tx}).Apply(ctx, p, permission, ref.ID, 0, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if r.Revision != ref.Revision {
			return access.ErrStale
		}
		out.Kind = r.Kind
		return nil
	})
	if e != nil {
		return out, "", "", e
	}
	var raw []byte
	var g, pr, h string
	switch out.Kind {
	case "road_section":
		e = tx.QueryRow(ctx, `SELECT canonical_document,document_sha256,graph_release,profile_release FROM routing.road_section_revisions WHERE section_id=$1 AND revision=$2`, ref.ID, ref.Revision).Scan(&raw, &h, &g, &pr)
	case "saved_route":
		e = tx.QueryRow(ctx, `SELECT p.canonical_document,p.document_sha256,p.graph_release,p.profile_release FROM routing.saved_routes o JOIN routing.saved_route_revisions v ON (v.route_id,v.revision)=(o.id,o.current_revision) JOIN routing.path_revisions p ON (p.route_id,p.revision)=(o.id,v.path_revision) WHERE o.id=$1 AND v.state='active'`, ref.ID).Scan(&raw, &h, &g, &pr)
	case "routing_control":
		e = tx.QueryRow(ctx, `SELECT canonical_document,document_sha256,graph_release,profile_release FROM routing.control_revisions WHERE control_id=$1 AND revision=$2`, ref.ID, ref.Revision).Scan(&raw, &h, &g, &pr)
	default:
		return out, "", "", ErrInput
	}
	if e != nil || hash(raw) != h {
		return out, "", "", access.ErrUnavailable
	}
	out.SourceSHA256 = h
	out.State = "review_required"
	return out, g, pr, nil
}

func (s Store) Enqueue(ctx context.Context, p access.Identity, key string, plan Plan) (access.Receipt, error) {
	if e := validate(plan); e != nil {
		return access.Receipt{}, e
	}
	id, k, e := command(p, "upgrade:enqueue:v1", key)
	if e != nil {
		return access.Receipt{}, e
	}
	body, _ := json.Marshal([]any{plan, s.Target.Hash()})
	var receipt access.Receipt
	e = s.hold(ctx, plan, func(ctx context.Context, sets []releases.Snapshot) error {
		var err error
		guard := func(ctx context.Context, tx pgx.Tx, _ access.Resource) error {
			for _, ref := range plan.Items {
				var kind string
				if err := access.NewRouting(borrowed{tx}).Apply(ctx, p, "history", ref.ID, 0, func(_ context.Context, _ pgx.Tx, r access.Resource) error { kind = r.Kind; return nil }); err != nil {
					return err
				}
				if err := s.nativeSubject(ctx, tx, p, ref, kind); err != nil {
					return err
				}
			}
			return nil
		}
		receipt, err = access.NewRouting(s.DB).Mutate(ctx, p, access.Mutation{ID: id, Key: k, Action: "create", Kind: "graph_upgrade", Body: body, Guard: guard}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
			if _, e := tx.Exec(ctx, `SELECT pg_advisory_xact_lock(130004)`); e != nil {
				return e
			}
			var n int
			if tx.QueryRow(ctx, `SELECT count(*) FROM routing.graph_upgrade_jobs`).Scan(&n) != nil {
				return access.ErrUnavailable
			}
			if n >= MaxJobs {
				return ErrQuota
			}
			_, _, _, expires := p.Authority()
			if _, e := tx.Exec(ctx, `INSERT INTO routing.graph_upgrade_jobs(id,source_set,source_review,target_set,target_review,target_catalog,delegated_until) VALUES($1,$2,$3,$4,$5,$6,$7)`, id, plan.Source.SHA256, plan.Source.Revision, plan.Target.SHA256, plan.Target.Revision, s.Target.Hash(), expires); e != nil {
				return e
			}
			for _, ref := range plan.Items {
				item, g, pr, e := source(ctx, tx, p, ref, "history")
				if e != nil {
					return e
				}
				if g != s.graphID(sets, 0) || pr != s.SourceProfile.NativeID {
					return releases.ErrCompatibility
				}
				if _, e = tx.Exec(ctx, `INSERT INTO routing.graph_upgrade_items(job_id,resource_id,kind,source_revision,source_sha256) VALUES($1,$2,$3,$4,$5)`, id, item.ID, item.Kind, item.SourceRevision, item.SourceSHA256); e != nil {
					return e
				}
			}
			return nil
		})
		return err
	})
	return receipt, e
}

// borrowed is private to this orchestrator. Domain adapters execute inside its
// outer transaction; only that owner commits/rolls back the combined operation.
type borrowed struct{ pgx.Tx }
type borrowedTx struct{ pgx.Tx }

func (b borrowed) Begin(context.Context) (pgx.Tx, error) { return borrowedTx{b.Tx}, nil }
func (b borrowedTx) Commit(context.Context) error        { return nil }
func (b borrowedTx) Rollback(context.Context) error      { return nil }

func load(ctx context.Context, tx pgx.Tx, id string) (Job, time.Time, error) {
	j := Job{ID: id}
	var expires time.Time
	e := tx.QueryRow(ctx, `SELECT source_set,source_review,target_set,target_review,target_catalog,state,generation,delegated_until FROM routing.graph_upgrade_jobs WHERE id=$1`, id).Scan(&j.Source.SHA256, &j.Source.Revision, &j.Target.SHA256, &j.Target.Revision, &j.Catalog, &j.State, &j.Generation, &expires)
	if e != nil {
		return j, expires, access.ErrNotFound
	}
	return j, expires, nil
}
func (s Store) Read(ctx context.Context, p access.Identity, id string) (Job, error) {
	if !uuid.MatchString(id) {
		return Job{}, ErrInput
	}
	ctx, cancel := context.WithTimeout(ctx, 6*time.Second)
	defer cancel()
	var out Job
	e := access.NewRouting(s.DB).Apply(ctx, p, "history", id, 0, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
		if r.Kind != "graph_upgrade" {
			return access.ErrNotFound
		}
		j, _, e := load(ctx, tx, id)
		if e != nil {
			return e
		}
		j.Revision = r.Revision
		// History remains inspectable after rejection and without an old engine.
		// Mutations independently hold and verify both current admissions.
		j.Admission = "historical_pins_not_current_admission"
		rows, e := tx.Query(ctx, `SELECT resource_id::text,kind,source_revision,source_sha256,state,coalesce(result_revision,0) FROM routing.graph_upgrade_items WHERE job_id=$1 ORDER BY resource_id LIMIT 129`, id)
		if e != nil {
			return e
		}
		var items []Item
		for rows.Next() {
			var v Item
			if e = rows.Scan(&v.ID, &v.Kind, &v.SourceRevision, &v.SourceSHA256, &v.State, &v.ResultRevision); e != nil {
				rows.Close()
				return e
			}
			items = append(items, v)
		}
		e = rows.Err()
		rows.Close()
		if e != nil {
			return e
		}
		if len(items) > MaxItems {
			return ErrQuota
		}
		for _, v := range items {
			// Reauthorize every referenced subject on each read, even terminal jobs.
			e = access.NewRouting(borrowed{tx}).Apply(ctx, p, "history", v.ID, 0, nil)
			if e != nil {
				return e
			}
			switch v.Kind {
			case "saved_route":
				v.Availability = "stored_history_only"
			case "routing_control":
				v.Availability = "target_reapproval_required"
			default:
				v.Availability = "target_review_required"
				if v.State == "matched" {
					v.Availability = "metadata_correction_and_publication_required"
				}
				if v.State == "quarantined" {
					v.Availability = "target_unavailable"
				}
			}
			var current int64
			if e = tx.QueryRow(ctx, `SELECT revision FROM routing.resource_authorities WHERE id=$1`, v.ID).Scan(&current); e != nil {
				return e
			}
			want := v.SourceRevision
			if v.ResultRevision > 0 {
				want = v.ResultRevision
			}
			if current != want {
				v.Availability = "source_revision_changed"
			}
			j.Items = append(j.Items, v)
		}
		out = j
		return nil
	})
	return out, e
}

// List is owner-scoped seek pagination for recovery/cancellation discovery.
// Read separately rechecks every private referenced subject.
func (s Store) List(ctx context.Context, p access.Identity, after string, limit int) ([]Ref, error) {
	if after != "" && !uuid.MatchString(after) || limit < 1 || limit > 20 {
		return nil, ErrInput
	}
	if p == nil {
		return nil, access.ErrUnauthenticated
	}
	p, e := access.Current(ctx, p)
	if e != nil {
		return nil, e
	}
	i, a, _, _ := p.Authority()
	if i == "" || a == "" {
		return nil, access.ErrUnauthenticated
	}
	ctx, cancel := context.WithTimeout(ctx, 6*time.Second)
	defer cancel()
	tx, e := s.DB.Begin(ctx)
	if e != nil {
		return nil, access.ErrUnavailable
	}
	defer func() {
		c, cancel := context.WithTimeout(context.Background(), time.Second)
		defer cancel()
		_ = tx.Rollback(c)
	}()
	if _, e = tx.Exec(ctx, `SET LOCAL lock_timeout='2s'; SET LOCAL statement_timeout='4s'`); e != nil {
		return nil, access.ErrUnavailable
	}
	rows, e := tx.Query(ctx, `SELECT id::text,revision FROM routing.resource_authorities WHERE kind='graph_upgrade' AND owner_issuer=$1 AND owner_subject=$2 AND ($3='' OR id::text>$3) ORDER BY id LIMIT $4`, i, a, after, limit)
	if e != nil {
		return nil, access.ErrUnavailable
	}
	out := []Ref{}
	for rows.Next() {
		var r Ref
		if e = rows.Scan(&r.ID, &r.Revision); e != nil {
			rows.Close()
			return nil, e
		}
		out = append(out, r)
	}
	e = rows.Err()
	rows.Close()
	if e != nil {
		return nil, e
	}
	for _, r := range out {
		if e = access.NewRouting(borrowed{tx}).Apply(ctx, p, "history", r.ID, 0, nil); e != nil {
			return nil, e
		}
	}
	if _, e = access.Current(ctx, p); e != nil {
		return nil, e
	}
	return out, nil
}

func (s Store) mutate(ctx context.Context, p access.Identity, id, key, op string, expected int64, generation int, body any, fn func(context.Context, pgx.Tx, Job) error) (access.Receipt, error) {
	if !uuid.MatchString(id) || generation < 1 || generation > MaxAttempts {
		return access.Receipt{}, ErrInput
	}
	// Read only under current ACL, then pin both release admissions before the
	// routing write; the callback rechecks the immutable pins and generation.
	view, e := s.Read(ctx, p, id)
	if e != nil {
		return access.Receipt{}, e
	}
	_, k, e := command(p, op, key)
	if e != nil {
		return access.Receipt{}, e
	}
	raw, _ := json.Marshal([]any{generation, body})
	var receipt access.Receipt
	e = s.hold(ctx, Plan{Source: view.Source, Target: view.Target}, func(ctx context.Context, _ []releases.Snapshot) error {
		var err error
		guard := func(ctx context.Context, tx pgx.Tx, _ access.Resource) error {
			for _, item := range view.Items {
				if err := access.NewRouting(borrowed{tx}).Apply(ctx, p, "history", item.ID, 0, nil); err != nil {
					return err
				}
				if err := s.nativeSubject(ctx, tx, p, Ref{item.ID, item.SourceRevision}, item.Kind); err != nil {
					return err
				}
			}
			return nil
		}
		receipt, err = access.NewRouting(s.DB).Mutate(ctx, p, access.Mutation{ID: id, Key: k, Action: "edit", Expected: expected, Body: raw, Guard: guard}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
			j, expires, e := load(ctx, tx, id)
			if e != nil {
				return e
			}
			if j.Generation != generation || j.Catalog != s.Target.Hash() {
				return ErrState
			}
			i, a, _, _ := p.Authority()
			if r.OwnerIssuer != i || r.OwnerSubject != a || !time.Now().Before(expires) {
				return access.ErrDenied
			}
			return fn(ctx, tx, j)
		})
		return err
	})
	return receipt, e
}
func (s Store) Step(ctx context.Context, p access.Identity, id, key string, expected int64, generation int, action string) (access.Receipt, error) {
	if action == "cancel" {
		if !uuid.MatchString(id) || generation < 1 || generation > MaxAttempts {
			return access.Receipt{}, ErrInput
		}
		_, k, e := command(p, "upgrade:cancel:v1", key)
		if e != nil {
			return access.Receipt{}, e
		}
		raw, _ := json.Marshal(generation)
		return access.NewRouting(s.DB).Mutate(ctx, p, access.Mutation{ID: id, Key: k, Action: "edit", Expected: expected, Body: raw}, func(ctx context.Context, tx pgx.Tx, r access.Resource) error {
			j, _, e := load(ctx, tx, id)
			if e != nil {
				return e
			}
			i, a, _, _ := p.Authority()
			if r.OwnerIssuer != i || r.OwnerSubject != a {
				return access.ErrDenied
			}
			if j.Generation != generation || (j.State != "queued" && j.State != "running") {
				return ErrState
			}
			_, e = tx.Exec(ctx, `UPDATE routing.graph_upgrade_jobs SET state='cancelled' WHERE id=$1`, id)
			return e
		})
	}
	return s.mutate(ctx, p, id, key, "upgrade:step:v1", expected, generation, action, func(ctx context.Context, tx pgx.Tx, j Job) error {
		state := j.State
		g := j.Generation
		switch action {
		case "start":
			if state != "queued" {
				return ErrState
			}
			state = "running"
		case "cancel":
			if state != "queued" && state != "running" {
				return ErrState
			}
			state = "cancelled"
		case "restart":
			if state != "cancelled" {
				return ErrState
			}
			if g == MaxAttempts {
				return ErrQuota
			}
			state = "queued"
			g++
		case "complete":
			if state != "running" {
				return ErrState
			}
			var n int
			if tx.QueryRow(ctx, `SELECT count(*) FROM routing.graph_upgrade_items WHERE job_id=$1 AND state='review_required'`, id).Scan(&n) != nil {
				return access.ErrUnavailable
			}
			if n > 0 {
				return ErrState
			}
			state = "complete"
		default:
			return ErrInput
		}
		_, e := tx.Exec(ctx, `UPDATE routing.graph_upgrade_jobs SET state=$2,generation=$3 WHERE id=$1`, id, state, g)
		return e
	})
}
func (s Store) Review(ctx context.Context, p access.Identity, id, key string, expected int64, generation int, ref Ref, d Decision) (access.Receipt, error) {
	if !uuid.MatchString(ref.ID) || ref.Revision < 1 || !utf8.ValidString(d.Reason) || strings.TrimSpace(d.Reason) == "" || len(d.Reason) > 1024 || strings.ContainsRune(d.Reason, 0) {
		return access.Receipt{}, ErrInput
	}
	return s.mutate(ctx, p, id, key, "upgrade:review:v1", expected, generation, []any{ref, d}, func(ctx context.Context, tx pgx.Tx, j Job) error {
		if j.State != "running" {
			return ErrState
		}
		var kind, h, state string
		var rev int64
		if tx.QueryRow(ctx, `SELECT kind,source_revision,source_sha256,state FROM routing.graph_upgrade_items WHERE job_id=$1 AND resource_id=$2`, id, ref.ID).Scan(&kind, &rev, &h, &state) != nil {
			return access.ErrNotFound
		}
		if state != "review_required" || ref.Revision != rev {
			return ErrState
		}
		v, _, _, e := source(ctx, tx, p, ref, "history")
		if e != nil {
			return e
		}
		if v.SourceSHA256 != h {
			return access.ErrStale
		}
		result := rev
		next := "quarantined"
		switch kind {
		case "road_section":
			if d.Action != "accept" && d.Action != "quarantine" {
				return ErrInput
			}
			r, e := roads.NewStore(borrowed{tx}, s.Target).ReviewRebinding(ctx, p, ref.ID, key, ref.Revision, d.Action, d.Reason, d.Candidate)
			if e != nil {
				return e
			}
			result = r.Revision
			if d.Action == "accept" {
				next = "matched"
			}
		case "saved_route":
			if d.Action != "retain" || d.Candidate != nil {
				return ErrInput
			}
			next = "history_retained"
		case "routing_control":
			if d.Action != "quarantine" || d.Candidate != nil {
				return ErrInput
			}
		default:
			return ErrInput
		}
		if _, e = tx.Exec(ctx, `UPDATE routing.graph_upgrade_items SET state=$3,result_revision=$4 WHERE job_id=$1 AND resource_id=$2`, id, ref.ID, next, result); e != nil {
			return e
		}
		_, e = tx.Exec(ctx, `INSERT INTO routing.graph_upgrade_decisions(job_id,resource_id,generation,decision,reason,result_revision) VALUES($1,$2,$3,$4,$5,$6)`, id, ref.ID, generation, d.Action, d.Reason, result)
		return e
	})
}
