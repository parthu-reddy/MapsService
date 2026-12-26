package routinggraph

import (
	"crypto/sha256"
	"encoding/json"
)

// AvoidMemoEntries bounds the remembered source-avoid states of one country
// pool: at most 64 edges each, so under 1 MiB.
const AvoidMemoEntries = 1024

// avoidState is where a request's source-policy retries ended: the edges it
// had to avoid and the retries that cost.
type avoidState struct {
	edges    []uint64
	attempts int
}

// avoidKey names everything that decides a country request's native searches:
// the graph, the exact points, the heading at the first, the profile and its vehicle, ferry exclusion and
// whether the first search asked for alternatives. Requests with accepted
// routing controls are never remembered (sourceAvoidRequest refuses them).
func avoidKey(graph string, points []Point, opt ProfileOptions, alternatives bool) string {
	raw, _ := json.Marshal(struct {
		Graph          string   `json:"graph"`
		Points         []Point  `json:"points"`
		Heading        *int     `json:"heading"`
		Profile        string   `json:"profile"`
		Vehicle        *Vehicle `json:"vehicle"`
		ExcludeFerries bool     `json:"exclude_ferries"`
		Alternatives   bool     `json:"alternatives"`
	}{graph, points, opt.Heading, opt.Profile, opt.Vehicle, opt.ExcludeFerries, alternatives})
	sum := sha256.Sum256(raw)
	return string(sum[:])
}

// knownAvoid returns the state a previous identical request reached. The
// engine is deterministic for a pinned graph, so starting there gives the same
// path the retries would reach, without their searches and traces. The answer
// is still checked edge by edge against the source policy.
func (p *Pool) knownAvoid(key string) (avoidState, bool) {
	p.avoidMu.Lock()
	defer p.avoidMu.Unlock()
	s, ok := p.avoidMemo[key]
	return avoidState{edges: append([]uint64(nil), s.edges...), attempts: s.attempts}, ok
}

func (p *Pool) rememberAvoid(key string, s avoidState) {
	p.avoidMu.Lock()
	defer p.avoidMu.Unlock()
	if p.avoidMemo == nil {
		p.avoidMemo = map[string]avoidState{}
	}
	if _, ok := p.avoidMemo[key]; !ok {
		if len(p.avoidOrder) >= AvoidMemoEntries {
			delete(p.avoidMemo, p.avoidOrder[0])
			p.avoidOrder = p.avoidOrder[1:]
		}
		p.avoidOrder = append(p.avoidOrder, key)
	}
	p.avoidMemo[key] = avoidState{edges: append([]uint64(nil), s.edges...), attempts: s.attempts}
}
