package releases

import (
	"context"
	"encoding/json"
	"errors"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/pgtx"
)

var ErrNativeRetired = errors.New("NATIVE_RELEASE_RETIRED")
var ErrNativeDecisionTime = errors.New("NATIVE_COLLECTION_DECISION_TIME_INVALID")

type NativeBinding struct {
	SetSHA256      string `json:"set_sha256"`
	GraphRelease   string `json:"graph_release"`
	ProfileRelease string `json:"profile_release"`
}
type NativeRetirement struct {
	NativeBinding
	OwnershipSHA256 string `json:"ownership_sha256"`
	PolicySHA256    string `json:"policy_sha256"`
}
type NativeCollectionView struct {
	Retention RetentionInventory
	Bindings  map[string]NativeBinding
	Retired   map[string]NativeRetirement
}

func (v NativeCollectionView) outsideRollback() map[string]bool {
	outside := map[string]bool{}
	for _, id := range v.Retention.OutsideRollbackPolicy {
		outside[id] = true
	}
	return outside
}

// protectedGraphs are the graphs that a protected set or a saved record still needs.
func (v NativeCollectionView) protectedGraphs() map[string]bool {
	graphs := map[string]bool{}
	for _, p := range v.Retention.Protected {
		graphs[v.Bindings[p.SHA256].GraphRelease] = true
	}
	for _, ref := range v.Retention.SavedNativeReferences.Graphs {
		graphs[ref.GraphRelease] = true
	}
	return graphs
}

// retirement is the operator's transaction that fences publication while sets are retired.
type retirement struct {
	tx                pgx.Tx
	ownership, policy string                   // hashes that every retirement row carries
	selected          map[string]NativeBinding // the sets that the operator named
	ids               []string                 // selected, then protected
	view              NativeCollectionView
	committed         bool
}

// withNativeCollection holds one operator connection and all publication/saved
// reference fences. The callback may permanently reserve only expired,
// unreferenced sets with matching native bindings. Reservation commits BEFORE
// any file effects. Its immutable rows prohibit future publication/reference
// resurrection, including after lock loss or a collector process crash.
func (s Store) withNativeCollection(parent context.Context, rules RetentionRules, wanted []NativeBinding, ownership, policy string, asOf time.Time, fn func(context.Context, NativeCollectionView, func([]string) error) error) error {
	if !s.Engineering || s.DB == nil || !rules.valid() || len(wanted) < 1 || len(wanted) > 4 || !hashPattern.MatchString(ownership) || !hashPattern.MatchString(policy) || fn == nil {
		return ErrInput
	}
	ctx, cancel := context.WithTimeout(parent, 6*time.Second)
	defer cancel()
	tx, err := s.DB.Begin(ctx)
	if err != nil {
		return access.ErrUnavailable
	}
	defer pgtx.Rollback(tx)
	r := &retirement{tx: tx, ownership: ownership, policy: policy, selected: map[string]NativeBinding{}}
	if err = r.fence(ctx); err != nil {
		return err
	}
	stage := "references"
	inventory, err := retentionInventoryTx(ctx, tx, rules, true, &stage, asOf)
	if err != nil {
		return err
	}
	r.view = NativeCollectionView{Retention: inventory, Bindings: map[string]NativeBinding{}, Retired: map[string]NativeRetirement{}}
	if err = r.selectSets(wanted); err != nil {
		return err
	}
	if err = r.readBindings(ctx); err != nil {
		return err
	}
	if err = r.readRetired(ctx); err != nil {
		return err
	}
	if inventory.SavedNativeReferences == nil {
		return ErrCompatibility
	}
	return fn(ctx, r.view, func(targets []string) error { return r.commit(ctx, targets) })
}

// fence proves the operator's right and stops every change of the active release.
func (r *retirement) fence(ctx context.Context) error {
	if _, err := r.tx.Exec(ctx, `SET LOCAL lock_timeout='2s';SET LOCAL statement_timeout='4s';SET LOCAL idle_in_transaction_session_timeout='8s'`); err != nil {
		return access.ErrUnavailable
	}
	var permitted bool
	if err := r.tx.QueryRow(ctx, `SELECT has_table_privilege(current_user,'platform.release_native_retirements','INSERT')`).Scan(&permitted); err != nil {
		return access.ErrUnavailable
	}
	if !permitted {
		return ErrGate
	}
	var revision int64
	if err := r.tx.QueryRow(ctx, `SELECT revision FROM platform.release_active WHERE singleton FOR UPDATE`).Scan(&revision); err != nil {
		return access.ErrUnavailable
	}
	return nil
}

func (r *retirement) selectSets(wanted []NativeBinding) error {
	for _, binding := range wanted {
		if !hashPattern.MatchString(binding.SetSHA256) || r.selected[binding.SetSHA256].SetSHA256 != "" || !nativeIdentity(binding.GraphRelease) || !nativeIdentity(binding.ProfileRelease) {
			return ErrInput
		}
		r.selected[binding.SetSHA256] = binding
		r.ids = append(r.ids, binding.SetSHA256)
	}
	for _, p := range r.view.Retention.Protected {
		if r.selected[p.SHA256].SetSHA256 == "" {
			r.ids = append(r.ids, p.SHA256)
		}
	}
	return nil
}

// readBindings reads which graph and profile each set really names, and refuses an operator who says otherwise.
func (r *retirement) readBindings(ctx context.Context) error {
	rows, err := r.tx.Query(ctx, `SELECT r.sha256,g.payload,p.payload FROM platform.release_sets r
 JOIN platform.release_artifacts g ON g.sha256=convert_from(r.document,'UTF8')::jsonb->'components'->'graph'->>'sha256'
 JOIN platform.release_artifacts p ON p.sha256=convert_from(r.document,'UTF8')::jsonb->'components'->'profiles'->>'sha256'
 WHERE r.sha256=ANY($1::text[]) ORDER BY r.sha256`, r.ids)
	if err != nil {
		return access.ErrUnavailable
	}
	defer rows.Close()
	var total int
	for rows.Next() {
		var id string
		var graphRaw, profileRaw []byte
		if rows.Scan(&id, &graphRaw, &profileRaw) != nil {
			return access.ErrUnavailable
		}
		total += len(graphRaw) + len(profileRaw)
		if len(graphRaw) > 64<<10 || len(profileRaw) > 64<<10 || total > 8<<20 {
			return ErrQuota
		}
		binding, err := decodeBinding(id, graphRaw, profileRaw)
		if err != nil {
			return err
		}
		if expected, ok := r.selected[id]; ok && binding != expected {
			return ErrCompatibility
		}
		r.view.Bindings[id] = binding
	}
	if rows.Err() != nil {
		return access.ErrUnavailable
	}
	for _, id := range r.ids {
		if _, ok := r.view.Bindings[id]; !ok {
			return ErrCompatibility
		}
	}
	return nil
}

func decodeBinding(id string, graphRaw, profileRaw []byte) (NativeBinding, error) {
	var graph, profile struct {
		Graph   string `json:"graph_release"`
		Profile string `json:"profile_release"`
	}
	if nativePayload(graphRaw, &graph) != nil || nativePayload(profileRaw, &profile) != nil || graph.Graph != profile.Graph || !nativeIdentity(graph.Graph) || !nativeIdentity(graph.Profile) {
		return NativeBinding{}, ErrCompatibility
	}
	return NativeBinding{id, graph.Graph, graph.Profile}, nil
}

func (r *retirement) readRetired(ctx context.Context) error {
	rows, err := r.tx.Query(ctx, `SELECT release_sha256,graph_release,profile_release,ownership_sha256,policy_sha256 FROM platform.release_native_retirements WHERE release_sha256=ANY($1::text[])`, r.ids)
	if err != nil {
		return access.ErrUnavailable
	}
	defer rows.Close()
	for rows.Next() {
		var v NativeRetirement
		if rows.Scan(&v.SetSHA256, &v.GraphRelease, &v.ProfileRelease, &v.OwnershipSHA256, &v.PolicySHA256) != nil {
			return access.ErrUnavailable
		}
		r.view.Retired[v.SetSHA256] = v
	}
	if rows.Err() != nil {
		return access.ErrUnavailable
	}
	return nil
}

// commit reserves the targets for good. It works once: the file effects follow it, outside this transaction.
func (r *retirement) commit(ctx context.Context, targets []string) error {
	if r.committed || ctx.Err() != nil || len(targets) < 1 || len(targets) > len(r.selected) {
		return ErrInput
	}
	outside, protected := r.view.outsideRollback(), r.view.protectedGraphs()
	seen := map[string]bool{}
	for _, id := range targets {
		binding, ok := r.selected[id]
		if !ok || seen[id] || protected[binding.GraphRelease] {
			return ErrGate
		}
		seen[id] = true
		if previous, ok := r.view.Retired[id]; ok {
			if previous.NativeBinding != binding || previous.OwnershipSHA256 != r.ownership || previous.PolicySHA256 != r.policy {
				return ErrCompatibility
			}
			continue
		}
		if !outside[id] || !r.view.Retention.MinimumPreviousSatisfied {
			return ErrGate
		}
		if _, err := r.tx.Exec(ctx, `INSERT INTO platform.release_native_retirements(release_sha256,graph_release,profile_release,ownership_sha256,policy_sha256) VALUES($1,$2,$3,$4,$5)`, id, binding.GraphRelease, binding.ProfileRelease, r.ownership, r.policy); err != nil {
			return access.ErrUnavailable
		}
	}
	if err := r.tx.Commit(ctx); err != nil {
		return access.ErrUnavailable
	}
	r.committed = true
	return nil
}

func nativeIdentity(id string) bool {
	return len(id) == 71 && id[:7] == "sha256:" && hashPattern.MatchString(id[7:])
}

// Keep the operator's time source explicit; no local time or file mtime decides
// release retirement. Actual decisions above use the frozen database inventory.

func nativePayload(raw []byte, target any) error {
	var object map[string]json.RawMessage
	if strict(raw, &object) != nil || object == nil || json.Unmarshal(raw, target) != nil {
		return ErrCompatibility
	}
	return nil
}
