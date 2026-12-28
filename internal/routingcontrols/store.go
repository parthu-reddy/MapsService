package routingcontrols

import (
	"context"
	"encoding/json"
	"fmt"
	"regexp"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/roads"
)

type Store struct {
	db        access.Beginner
	authority access.Store
	compiler  *Compiler
}

func NewStore(db access.Beginner, c *Compiler) Store { return Store{db, access.NewRouting(db), c} }

var commandKeyPattern = regexp.MustCompile(`^[A-Za-z0-9_-]{16,128}$`)

func command(p access.Identity, op, key string) (string, string, error) {
	if !commandKeyPattern.MatchString(key) {
		return "", "", ErrInput
	}
	if p == nil {
		return "", "", access.ErrUnauthenticated
	}
	i, a, _, _ := p.Authority()
	b, _ := json.Marshal([]string{i, a, op, key})
	h := digest.Hex(b)
	return fmt.Sprintf("%s-%s-8%s-a%s-%s", h[:8], h[8:12], h[13:16], h[17:20], h[20:32]), digest.Hex([]byte(op + "\x00" + key)), nil
}
func epoch(ctx context.Context, tx pgx.Tx, write bool) (int64, error) {
	lock := " FOR SHARE"
	if write {
		lock = " FOR UPDATE"
	}
	var n int64
	if tx.QueryRow(ctx, `SELECT epoch FROM routing.control_epoch WHERE singleton`+lock).Scan(&n) != nil {
		return 0, access.ErrUnavailable
	}
	return n, nil
}
func advance(ctx context.Context, tx pgx.Tx) error {
	_, e := tx.Exec(ctx, `UPDATE routing.control_epoch SET epoch=epoch+1 WHERE singleton`)
	return e
}
func (s Store) catalog(ctx context.Context, tx pgx.Tx) error {
	if s.compiler == nil {
		return ErrGraph
	}
	var h string
	if tx.QueryRow(ctx, `SELECT catalog_sha256 FROM routing.road_graph_catalogs WHERE graph_release=$1 AND profile_release=$2`, s.compiler.doc.Graph, s.compiler.doc.Profile).Scan(&h) != nil || h != s.compiler.catalog.Hash() {
		return ErrGraph
	}
	return nil
}
func (s Store) selection(ctx context.Context, tx pgx.Tx, r Rule, p access.Identity, permission string) ([]roads.Span, error) {
	if r.Kind != "road_preference" {
		return nil, nil
	}
	var raw []byte
	var h, g, pr, ch, ownerI, ownerA string
	var current int64
	e := tx.QueryRow(ctx, `SELECT v.canonical_document,v.document_sha256,v.graph_release,v.profile_release,v.catalog_sha256,o.current_revision,a.owner_issuer,a.owner_subject FROM routing.road_sections o JOIN routing.road_section_revisions v ON v.section_id=o.id AND v.revision=$2 JOIN routing.resource_authorities a ON a.id=o.id WHERE o.id=$1`, r.Section, r.SectionRevision).Scan(&raw, &h, &g, &pr, &ch, &current, &ownerI, &ownerA)
	if e != nil {
		return nil, access.ErrNotFound
	}
	if current != r.SectionRevision || g != r.Graph || pr != r.ProfileRelease || ch != s.compiler.catalog.Hash() || digest.Hex(raw) != h {
		return nil, ErrGraph
	}
	if p != nil {
		i, a, _, _ := p.Authority()
		if i != ownerI || a != ownerA {
			var ok bool
			e = tx.QueryRow(ctx, `SELECT EXISTS(SELECT FROM routing.resource_grants WHERE resource_id=$1 AND issuer=$2 AND subject=$3 AND $4=ANY(permissions) AND 'read'=ANY(permissions))`, r.Section, i, a, permission).Scan(&ok)
			if e != nil || !ok {
				return nil, access.ErrNotFound
			}
		}
	}
	var d struct {
		State    string        `json:"state"`
		Request  roads.Request `json:"selection"`
		Bindings []struct {
			roads.Span
			Edge roads.Edge `json:"edge"`
		} `json:"bindings"`
	}
	if json.Unmarshal(raw, &d) != nil || d.State != "matched" {
		return nil, ErrGraph
	}
	// Re-resolve against the configured immutable catalog, never trust stored
	// or client-supplied native IDs independently of their exact selection.
	sel, e := s.compiler.catalog.Resolve(d.Request)
	if e != nil || string(sel.JSON()) != string(raw) {
		return nil, ErrGraph
	}
	spans := []roads.Span{}
	for _, b := range d.Bindings {
		spans = append(spans, b.Span)
	}
	if d.Request.Direction == "both" {
		for _, b := range d.Bindings {
			found := false
			for _, edge := range s.compiler.doc.Edges {
				if edge.Segment == b.Edge.Segment && edge.Forward != b.Edge.Forward {
					spans = append(spans, roads.Span{EdgeID: edge.ID, From: b.To, To: b.From})
					found = true
					break
				}
			}
			if !found {
				return nil, ErrUnsupported
			}
		}
	}
	return spans, nil
}
func (s Store) insert(ctx context.Context, tx pgx.Tx, id string, revision int64, state string, r Rule, raw []byte, authorI, authorA, approverI, approverA, payloadHash string) error {
	var ai, aa, ph any
	if approverI != "" {
		ai, aa, ph = approverI, approverA, payloadHash
	}
	_, e := tx.Exec(ctx, `INSERT INTO routing.control_revisions(control_id,revision,state,canonical_document,document_sha256,graph_release,profile_release,profile,valid_from,valid_until,author_issuer,author_subject,approver_issuer,approver_subject,catalog_sha256,compiled_sha256) VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9::timestamptz,$10::timestamptz,$11,$12,$13,$14,$15,$16)`, id, revision, state, raw, digest.Hex(raw), r.Graph, r.ProfileRelease, r.Profile, r.From, r.Until, authorI, authorA, ai, aa, s.compiler.catalog.Hash(), ph)
	return e
}
func (s Store) Propose(ctx context.Context, p access.Identity, key string, input Rule) (access.Receipt, error) {
	r, raw, e := input.canonical()
	if e != nil {
		return access.Receipt{}, e
	}
	id, k, e := command(p, "controls:propose:v1", key)
	if e != nil {
		return access.Receipt{}, e
	}
	return s.authority.Mutate(ctx, p, access.Mutation{ID: id, Key: k, Action: "create", Kind: "routing_control", Body: raw}, func(ctx context.Context, tx pgx.Tx, res access.Resource) error {
		if e := s.catalog(ctx, tx); e != nil {
			return e
		}
		spans, e := s.selection(ctx, tx, r, p, "edit")
		if e != nil {
			return e
		}
		if _, e = s.compiler.one(ctx, r, spans); e != nil {
			return e
		}
		if _, e = epoch(ctx, tx, true); e != nil {
			return e
		}
		if _, e = tx.Exec(ctx, `INSERT INTO routing.controls(id) VALUES($1)`, id); e != nil {
			return e
		}
		i, a, _, _ := p.Authority()
		return s.insert(ctx, tx, id, res.Revision, "draft", r, raw, i, a, "", "", "")
	})
}
func load(ctx context.Context, tx pgx.Tx, id string, revision int64) (Rule, []byte, string, string, error) {
	var raw []byte
	var h, i, a string
	if tx.QueryRow(ctx, `SELECT canonical_document,document_sha256,author_issuer,author_subject FROM routing.control_revisions WHERE control_id=$1 AND revision=$2`, id, revision).Scan(&raw, &h, &i, &a) != nil {
		return Rule{}, nil, "", "", access.ErrNotFound
	}
	var r Rule
	if digest.Hex(raw) != h || json.Unmarshal(raw, &r) != nil {
		return r, nil, "", "", access.ErrUnavailable
	}
	return r, raw, i, a, nil
}
func (s Store) Revise(ctx context.Context, p access.Identity, id, key string, expected int64, input Rule) (access.Receipt, error) {
	r, raw, e := input.canonical()
	if e != nil {
		return access.Receipt{}, e
	}
	if !uuid.MatchString(id) {
		return access.Receipt{}, ErrInput
	}
	_, k, e := command(p, "controls:revise:v1", key)
	if e != nil {
		return access.Receipt{}, e
	}
	return s.authority.Mutate(ctx, p, access.Mutation{ID: id, Key: k, Action: "edit", Expected: expected, Body: raw}, func(ctx context.Context, tx pgx.Tx, res access.Resource) error {
		if res.Kind != "routing_control" {
			return ErrInput
		}
		if e := s.catalog(ctx, tx); e != nil {
			return e
		}
		spans, e := s.selection(ctx, tx, r, p, "edit")
		if e != nil {
			return e
		}
		if _, e = s.compiler.one(ctx, r, spans); e != nil {
			return e
		}
		if _, e = epoch(ctx, tx, true); e != nil {
			return e
		}
		i, a, _, _ := p.Authority()
		if e = s.insert(ctx, tx, id, res.Revision, "draft", r, raw, i, a, "", "", ""); e != nil {
			return e
		}
		if _, e = tx.Exec(ctx, `UPDATE routing.controls SET current_revision=$2,approved_revision=NULL WHERE id=$1`, id, res.Revision); e != nil {
			return e
		}
		if _, e = tx.Exec(ctx, `UPDATE routing.resource_authorities SET visibility='private',publication='draft' WHERE id=$1`, id); e != nil {
			return e
		}
		return advance(ctx, tx)
	})
}
func (s Store) Approve(ctx context.Context, p access.Identity, id, key string, expected int64) (access.Receipt, error) {
	return s.decision(ctx, p, id, key, expected, true)
}
func (s Store) Withdraw(ctx context.Context, p access.Identity, id, key string, expected int64) (access.Receipt, error) {
	return s.decision(ctx, p, id, key, expected, false)
}
func (s Store) decision(ctx context.Context, p access.Identity, id, key string, expected int64, approve bool) (access.Receipt, error) {
	if !uuid.MatchString(id) {
		return access.Receipt{}, ErrInput
	}
	action := "withdraw"
	if approve {
		action = "publish"
	}
	_, k, e := command(p, "controls:"+action+":v1", key)
	if e != nil {
		return access.Receipt{}, e
	}
	return s.keyedDecision(ctx, p, id, k, expected, approve)
}

// ReplayWithdraw re-applies a journaled control withdrawal after a database
// restore with its original internal key: an applied one replays its stored
// receipt, a lost one is applied again through the same decision effect.
func (s Store) ReplayWithdraw(ctx context.Context, p access.Identity, c access.Mutation) (access.Receipt, error) {
	if c.Action != "withdraw" || !uuid.MatchString(c.ID) || len(c.Body) != 0 {
		return access.Receipt{}, access.ErrDenied
	}
	return s.keyedDecision(ctx, p, c.ID, c.Key, c.Expected, false)
}

func (s Store) keyedDecision(ctx context.Context, p access.Identity, id, k string, expected int64, approve bool) (access.Receipt, error) {
	var e error
	action := "withdraw"
	if approve {
		action = "publish"
	}
	return s.authority.Mutate(ctx, p, access.Mutation{ID: id, Key: k, Action: action, Expected: expected}, func(ctx context.Context, tx pgx.Tx, res access.Resource) error {
		if res.Kind != "routing_control" {
			return ErrInput
		}
		if _, e = epoch(ctx, tx, true); e != nil {
			return e
		}
		if e = s.catalog(ctx, tx); e != nil {
			return e
		}
		r, raw, ai, aa, e := load(ctx, tx, id, expected)
		if e != nil {
			return e
		}
		i, a, _, _ := p.Authority()
		state := "withdrawn"
		ph := ""
		var approved any
		if approve {
			if ai == i && aa == a {
				return ErrSelfApproval
			}
			spans, e := s.selection(ctx, tx, r, nil, "")
			if e != nil {
				return e
			}
			rows, e := s.active(ctx, tx, r.Profile, r.From, r.Until, id)
			if e != nil {
				return e
			}
			// Reject overlapping incompatible rules at approval, including future ones.
			candidate := selected{r, Revision{id, res.Revision}, spans}
			if _, e = s.compiler.combine(ctx, []selected{candidate}, r.Profile); e != nil {
				return e
			}
			for _, old := range rows {
				if _, e = s.compiler.combine(ctx, []selected{old, candidate}, r.Profile); e != nil {
					return e
				}
			}
			if len(rows) >= MaxRules {
				return ErrLimit
			}
			one, e := s.compiler.one(ctx, r, spans)
			if e != nil {
				return e
			}
			b, _ := json.Marshal(one)
			ph = digest.Hex(b)
			state = "approved"
			approved = res.Revision
		}
		if e = s.insert(ctx, tx, id, res.Revision, state, r, raw, ai, aa, func() string {
			if approve {
				return i
			}
			return ""
		}(), func() string {
			if approve {
				return a
			}
			return ""
		}(), ph); e != nil {
			return e
		}
		if _, e = tx.Exec(ctx, `UPDATE routing.controls SET current_revision=$2,approved_revision=$3 WHERE id=$1`, id, res.Revision, approved); e != nil {
			return e
		}
		return advance(ctx, tx)
	})
}

// active selects all approved required policy, never a caller-chosen subset.
// A live rule bound to a different graph fails the whole acceptance.
func (s Store) active(ctx context.Context, tx pgx.Tx, p, from, until, except string) ([]selected, error) {
	rows, e := tx.Query(ctx, `SELECT c.id::text,v.revision,v.canonical_document,v.document_sha256,r.publication='published' AND a.active AND a.approved AND a.role='publisher' AND (r.owner_issuer=a.issuer AND r.owner_subject=a.subject OR EXISTS(SELECT FROM routing.resource_grants g WHERE g.resource_id=c.id AND g.issuer=a.issuer AND g.subject=a.subject AND 'read'=ANY(g.permissions) AND 'publish'=ANY(g.permissions))) FROM routing.controls c JOIN routing.control_revisions v ON (v.control_id,v.revision)=(c.id,c.approved_revision) JOIN routing.actor_authorities a ON (a.issuer,a.subject)=(v.approver_issuer,v.approver_subject) JOIN routing.resource_authorities r ON r.id=c.id WHERE v.profile=$1 AND v.valid_from<$3::timestamptz AND v.valid_until>$2::timestamptz AND c.id::text<>$4 ORDER BY c.id LIMIT 17`, p, from, until, except)
	if e != nil {
		return nil, access.ErrUnavailable
	}
	type record struct {
		id       string
		revision int64
		raw      []byte
		h        string
		ok       bool
	}
	records := []record{}
	for rows.Next() {
		var r record
		if e = rows.Scan(&r.id, &r.revision, &r.raw, &r.h, &r.ok); e != nil {
			rows.Close()
			return nil, access.ErrUnavailable
		}
		records = append(records, r)
	}
	rows.Close()
	if rows.Err() != nil {
		return nil, access.ErrUnavailable
	}
	if len(records) > MaxRules {
		return nil, ErrLimit
	}
	out := []selected{}
	for _, r := range records {
		if !r.ok {
			return nil, ErrAuthority
		}
		var rule Rule
		if digest.Hex(r.raw) != r.h || json.Unmarshal(r.raw, &rule) != nil {
			return nil, access.ErrUnavailable
		}
		spans, e := s.selection(ctx, tx, rule, nil, "")
		if e != nil {
			return nil, e
		}
		if _, e = s.compiler.one(ctx, rule, spans); e != nil {
			return nil, e
		}
		out = append(out, selected{rule, Revision{r.id, r.revision}, spans})
	}
	return out, nil
}

// Compile's acceptance point is the current-policy query under the epoch lock.
// No compiled decision cache survives it; new requests observe DB withdrawal
// across Store instances. The returned immutable bytes can finish in flight.
func (s Store) Compile(ctx context.Context, p, depart string) (Accepted, error) {
	if !profile(p) {
		return Accepted{}, ErrInput
	}
	departure, e := instant(depart)
	if e != nil {
		return Accepted{}, e
	}
	ctx, cancel := context.WithTimeout(ctx, 2*time.Second)
	defer cancel()
	tx, e := s.db.Begin(ctx)
	if e != nil {
		return Accepted{}, access.ErrUnavailable
	}
	defer func() {
		cleanup, cancel := context.WithTimeout(context.Background(), time.Second)
		defer cancel()
		_ = tx.Rollback(cleanup)
	}()
	if _, e = tx.Exec(ctx, `SET LOCAL statement_timeout='1500ms'; SET LOCAL lock_timeout='1000ms'`); e != nil {
		return Accepted{}, access.ErrUnavailable
	}
	if e = s.catalog(ctx, tx); e != nil {
		return Accepted{}, e
	}
	n, e := epoch(ctx, tx, false)
	if e != nil {
		return Accepted{}, e
	}
	// Half-open validity at a single exact departure instant; using +1ns would
	// change inclusive/exclusive semantics at PostgreSQL microsecond precision.
	rows, e := s.active(ctx, tx, p, departure.Format(time.RFC3339Nano), departure.Add(time.Microsecond).Format(time.RFC3339Nano), "")
	if e != nil {
		return Accepted{}, e
	}
	// PostgreSQL timestamps are microsecond precision. Filter with exact RFC3339
	// values as well so submicrosecond boundaries cannot silently round into scope.
	filtered := rows[:0]
	for _, row := range rows {
		from, _ := instant(row.rule.From)
		until, _ := instant(row.rule.Until)
		if !departure.Before(from) && departure.Before(until) {
			filtered = append(filtered, row)
		}
	}
	payload, e := s.compiler.combine(ctx, filtered, p)
	if e != nil {
		return Accepted{}, e
	}
	out := pin(s.compiler, filtered, p, n, departure, payload)
	if len(out.raw) > MaxBytes {
		return Accepted{}, ErrLimit
	}
	if tx.Commit(ctx) != nil {
		return Accepted{}, access.ErrUnavailable
	}
	return out, nil
}
