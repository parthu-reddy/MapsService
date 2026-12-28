package releases

import (
	"context"
	"encoding/json"
	"errors"
	"time"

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

// withNativeCollection holds one operator connection and all publication/saved
// reference fences. The callback may permanently reserve only expired,
// unreferenced sets with matching native bindings. Reservation commits BEFORE
// any file effects. Its immutable rows prohibit future publication/reference
// resurrection, including after lock loss or a collector process crash.
func (s Store) withNativeCollection(parent context.Context, rules RetentionRules, wanted []NativeBinding, ownership, policy string, asOf time.Time, fn func(context.Context, NativeCollectionView, func([]string) error) error) (err error) {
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
	if _, err = tx.Exec(ctx, `SET LOCAL lock_timeout='2s';SET LOCAL statement_timeout='4s';SET LOCAL idle_in_transaction_session_timeout='8s'`); err != nil {
		return access.ErrUnavailable
	}
	var permitted bool
	if err = tx.QueryRow(ctx, `SELECT has_table_privilege(current_user,'platform.release_native_retirements','INSERT')`).Scan(&permitted); err != nil {
		return access.ErrUnavailable
	}
	if !permitted {
		return ErrGate
	}
	var revision int64
	if err = tx.QueryRow(ctx, `SELECT revision FROM platform.release_active WHERE singleton FOR UPDATE`).Scan(&revision); err != nil {
		return access.ErrUnavailable
	}
	stage := "references"
	inventory, err := retentionInventoryTx(ctx, tx, rules, true, &stage, asOf)
	if err != nil {
		return err
	}
	view := NativeCollectionView{Retention: inventory, Bindings: map[string]NativeBinding{}, Retired: map[string]NativeRetirement{}}
	ids := []string{}
	selected := map[string]NativeBinding{}
	for _, binding := range wanted {
		if !hashPattern.MatchString(binding.SetSHA256) || selected[binding.SetSHA256].SetSHA256 != "" || !nativeIdentity(binding.GraphRelease) || !nativeIdentity(binding.ProfileRelease) {
			return ErrInput
		}
		selected[binding.SetSHA256] = binding
		ids = append(ids, binding.SetSHA256)
	}
	for _, p := range inventory.Protected {
		if selected[p.SHA256].SetSHA256 == "" {
			ids = append(ids, p.SHA256)
		}
	}
	rows, err := tx.Query(ctx, `SELECT r.sha256,g.payload,p.payload FROM platform.release_sets r
 JOIN platform.release_artifacts g ON g.sha256=convert_from(r.document,'UTF8')::jsonb->'components'->'graph'->>'sha256'
 JOIN platform.release_artifacts p ON p.sha256=convert_from(r.document,'UTF8')::jsonb->'components'->'profiles'->>'sha256'
 WHERE r.sha256=ANY($1::text[]) ORDER BY r.sha256`, ids)
	if err != nil {
		return access.ErrUnavailable
	}
	var total int
	for rows.Next() {
		var id string
		var graphRaw, profileRaw []byte
		if rows.Scan(&id, &graphRaw, &profileRaw) != nil {
			rows.Close()
			return access.ErrUnavailable
		}
		total += len(graphRaw) + len(profileRaw)
		if len(graphRaw) > 64<<10 || len(profileRaw) > 64<<10 || total > 8<<20 {
			rows.Close()
			return ErrQuota
		}
		var g struct {
			Graph   string `json:"graph_release"`
			Profile string `json:"profile_release"`
		}
		var p struct {
			Graph   string `json:"graph_release"`
			Profile string `json:"profile_release"`
		}
		if nativePayload(graphRaw, &g) != nil || nativePayload(profileRaw, &p) != nil || g.Graph != p.Graph || !nativeIdentity(g.Graph) || !nativeIdentity(g.Profile) {
			rows.Close()
			return ErrCompatibility
		}
		binding := NativeBinding{id, g.Graph, g.Profile}
		view.Bindings[id] = binding
		if expected, ok := selected[id]; ok && binding != expected {
			rows.Close()
			return ErrCompatibility
		}
	}
	err = rows.Err()
	rows.Close()
	if err != nil {
		return access.ErrUnavailable
	}
	for _, id := range ids {
		if _, ok := view.Bindings[id]; !ok {
			return ErrCompatibility
		}
	}
	retired, err := tx.Query(ctx, `SELECT release_sha256,graph_release,profile_release,ownership_sha256,policy_sha256 FROM platform.release_native_retirements WHERE release_sha256=ANY($1::text[])`, ids)
	if err != nil {
		return access.ErrUnavailable
	}
	for retired.Next() {
		var r NativeRetirement
		if retired.Scan(&r.SetSHA256, &r.GraphRelease, &r.ProfileRelease, &r.OwnershipSHA256, &r.PolicySHA256) != nil {
			retired.Close()
			return access.ErrUnavailable
		}
		view.Retired[r.SetSHA256] = r
	}
	err = retired.Err()
	retired.Close()
	if err != nil {
		return access.ErrUnavailable
	}
	outside := map[string]bool{}
	for _, id := range inventory.OutsideRollbackPolicy {
		outside[id] = true
	}
	protectedGraphs := map[string]bool{}
	for _, p := range inventory.Protected {
		protectedGraphs[view.Bindings[p.SHA256].GraphRelease] = true
	}
	if inventory.SavedNativeReferences == nil {
		return ErrCompatibility
	}
	for _, ref := range inventory.SavedNativeReferences.Graphs {
		protectedGraphs[ref.GraphRelease] = true
	}
	committed := false
	commit := func(targets []string) error {
		if committed || ctx.Err() != nil || len(targets) < 1 || len(targets) > len(wanted) {
			return ErrInput
		}
		seen := map[string]bool{}
		for _, id := range targets {
			binding, ok := selected[id]
			if !ok || seen[id] || protectedGraphs[binding.GraphRelease] {
				return ErrGate
			}
			seen[id] = true
			if previous, ok := view.Retired[id]; ok {
				if previous.NativeBinding != binding || previous.OwnershipSHA256 != ownership || previous.PolicySHA256 != policy {
					return ErrCompatibility
				}
				continue
			}
			if !outside[id] || !inventory.MinimumPreviousSatisfied {
				return ErrGate
			}
			if _, err := tx.Exec(ctx, `INSERT INTO platform.release_native_retirements(release_sha256,graph_release,profile_release,ownership_sha256,policy_sha256) VALUES($1,$2,$3,$4,$5)`, id, binding.GraphRelease, binding.ProfileRelease, ownership, policy); err != nil {
				return access.ErrUnavailable
			}
		}
		if err := tx.Commit(ctx); err != nil {
			return access.ErrUnavailable
		}
		committed = true
		return nil
	}
	return fn(ctx, view, commit)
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
