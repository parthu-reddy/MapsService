// Package workdashboard projects recorded planning state without changing it.
package workdashboard

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"time"
)

type Object = map[string]any

type Work struct {
	ID                      string             `json:"id"`
	Phase                   string             `json:"phase_id"`
	Title                   string             `json:"deliverable"`
	Acceptance              string             `json:"acceptance"`
	Status                  string             `json:"status"`
	Pending                 bool               `json:"pending"`
	Dependencies            []string           `json:"dependencies"`
	Gates                   []string           `json:"external_gates"`
	Unit                    string             `json:"implementation_unit_id"`
	Plan                    string             `json:"phase_plan_path"`
	Note                    string             `json:"execution_note"`
	Evidence                string             `json:"evidence_target"`
	Maps                    Object             `json:"maps_implementation"`
	Requirements            []string           `json:"requirement_ids"`
	Scope                   string             `json:"scope"`
	Stage                   string             `json:"stage"`
	Readiness               string             `json:"readiness"`
	Reasons                 []string           `json:"reasons"`
	EngineeringDependencies []string           `json:"engineering_dependencies"`
	MissingDependencies     []string           `json:"missing_dependencies"`
	BlockingGates           []string           `json:"blocking_gates"`
	Downstream              []string           `json:"downstream"`
	Verified                bool               `json:"verified"`
	VerifiedScope           string             `json:"verified_scope"`
	EvidencePaths           []string           `json:"evidence_paths"`
	Scenarios               []string           `json:"scenarios"`
	ScenarioCounts          map[string]int     `json:"scenario_counts"`
	EngineeringReview       *EngineeringReview `json:"engineering_review,omitempty"`
	SourceReceipt           *SourceReceipt     `json:"source_receipt,omitempty"`
}

type Snapshot struct {
	Generated    string            `json:"generated_at"`
	Inputs       map[string]string `json:"inputs_sha256"`
	Work         []Work            `json:"work"`
	Phases       []Object          `json:"phases"`
	Units        []Object          `json:"units"`
	Scenarios    []Object          `json:"scenarios"`
	Features     []Object          `json:"features"`
	Requirements []Object          `json:"requirements"`
	Gates        []Object          `json:"gates"`
	Human        []Object          `json:"human_responsibilities"`
	Latest       []Object          `json:"latest"`
	Next         string            `json:"next_safe_action"`
	Stage        string            `json:"active_stage"`
	Review       Object            `json:"completion_review"`
	Counts       map[string]int    `json:"counts"`
	Production   bool              `json:"production_ready"`
	SourceDevice Object            `json:"source_device"`
	Checklists   []OwnerChecklist  `json:"checklists"`
}

func str(v any) string { s, _ := v.(string); return s }
func obj(v any) Object {
	if o, ok := v.(map[string]any); ok && o != nil {
		return o
	}
	return Object{}
}
func list(v any) []string {
	out := []string{}
	switch a := v.(type) {
	case []any:
		for _, v := range a {
			if s, ok := v.(string); ok {
				out = append(out, s)
			}
		}
	case []string:
		out = append(out, a...)
	}
	return out
}
func contains(a []string, v string) bool {
	for _, x := range a {
		if x == v {
			return true
		}
	}
	return false
}
func verifiedStatus(s string) bool {
	return s == "locally_verified" || s == "verified" || s == "completed" || s == "complete"
}
func gateClosed(s string) bool {
	return s == "closed" || s == "passed" || s == "admitted" || s == "satisfied"
}

// read bounds the source file and fingerprints exactly the bytes projected.
func readBytes(root, name string, inputs map[string]string) ([]byte, error) {
	p, err := SafePath(root, name)
	if err != nil {
		return nil, err
	}
	f, err := os.Open(p)
	if err != nil {
		return nil, err
	}
	defer f.Close()
	info, err := f.Stat()
	if err != nil || !info.Mode().IsRegular() || info.Size() > 16<<20 {
		return nil, errors.New("source_unavailable")
	}
	b, err := os.ReadFile(p)
	if err != nil {
		return nil, err
	}
	if len(b) > 16<<20 {
		return nil, errors.New("source_limit")
	}
	h := sha256.Sum256(b)
	inputs[name] = hex.EncodeToString(h[:])
	return b, nil
}

func read(root, name string, into any, inputs map[string]string) error {
	b, err := readBytes(root, name, inputs)
	if err != nil {
		return err
	}
	return json.Unmarshal(b, into)
}

// SafePath refuses traversal, symlinks escaping the checkout and absolute input.
func SafePath(root, name string) (string, error) {
	if name == "" || filepath.IsAbs(name) || strings.Contains(name, "\\") {
		return "", errors.New("invalid_path")
	}
	base, err := filepath.EvalSymlinks(root)
	if err != nil {
		return "", err
	}
	p, err := filepath.EvalSymlinks(filepath.Join(base, filepath.FromSlash(name)))
	if err != nil {
		return "", err
	}
	rel, err := filepath.Rel(base, p)
	if err != nil || rel == ".." || strings.HasPrefix(rel, ".."+string(filepath.Separator)) {
		return "", errors.New("invalid_path")
	}
	return p, nil
}

func evidencePaths(v any) []string {
	set := map[string]bool{}
	var walk func(any)
	walk = func(v any) {
		switch x := v.(type) {
		case string:
			if strings.HasPrefix(x, "evidence/") && (strings.HasSuffix(x, ".json") || strings.HasSuffix(x, ".md")) {
				set[x] = true
			}
		case map[string]any:
			for k, v := range x {
				if !strings.Contains(k, "sha256") {
					walk(v)
				}
			}
		case []any:
			for _, v := range x {
				walk(v)
			}
		}
	}
	walk(v)
	out := []string{}
	for p := range set {
		out = append(out, p)
	}
	sort.Strings(out)
	return out
}

// Load reads every package, original scenario, feature and owner. It never runs
// acceptance, verifies historical artifact closures, or updates execution state.
func Load(root string) (*Snapshot, error) {
	s := &Snapshot{Generated: time.Now().UTC().Format(time.RFC3339), Inputs: map[string]string{}, Counts: map[string]int{}, Work: []Work{}, Latest: []Object{}}
	var tracker struct {
		Work         []Work            `json:"work_packages"`
		Phases       []Object          `json:"phases"`
		Units        []Object          `json:"implementation_units"`
		Features     []Object          `json:"requested_feature_items"`
		Requirements []Object          `json:"requirements"`
		Gates        map[string]string `json:"external_gate_definitions"`
		Catalogues   []string          `json:"scenario_catalogues"`
		Maps         Object            `json:"maps_first_execution"`
	}
	if err := read(root, "docs/implementation-plan/PLAN-TRACKER.json", &tracker, s.Inputs); err != nil {
		return nil, err
	}
	var state struct {
		Work      map[string]Object `json:"work_packages"`
		Scenarios map[string]Object `json:"scenarios"`
		Gates     map[string]Object `json:"external_gates"`
		Human     []Object          `json:"human_responsibilities"`
	}
	if err := read(root, "execution/STATE.json", &state, s.Inputs); err != nil {
		return nil, err
	}
	var checkpoint Object
	if err := read(root, "execution/CHECKPOINT.json", &checkpoint, s.Inputs); err != nil {
		return nil, err
	}
	var coverage struct {
		Work     map[string][]string `json:"work_package_scenarios"`
		Features map[string][]string `json:"requested_feature_scenarios"`
	}
	if err := read(root, "docs/implementation-plan/SCENARIO-COVERAGE.json", &coverage, s.Inputs); err != nil {
		return nil, err
	}
	s.Phases, s.Units, s.Features, s.Requirements = tracker.Phases, tracker.Units, tracker.Features, tracker.Requirements
	s.Human = state.Human
	s.Stage = str(tracker.Maps["active_stage"])
	s.Review = obj(obj(tracker.Maps["maps_core"])["completion_review"])
	s.Next = str(checkpoint["next_safe_action"])
	phaseScope := map[string]string{}
	for _, p := range s.Phases {
		phaseScope[str(p["id"])] = str(p["scope"])
	}
	maps := obj(tracker.Maps["maps_core"])
	mapIDs := list(maps["work_package_ids"])
	identity := list(obj(tracker.Maps["identity_and_sessions"])["work_package_ids"])
	final := list(obj(tracker.Maps["final_acceptance"])["work_package_ids"])
	overrides := obj(maps["implementation_dependency_overrides"])
	byID := map[string]*Work{}
	for i := range tracker.Work {
		w := &tracker.Work[i]
		if _, ok := byID[w.ID]; ok {
			return nil, errors.New("duplicate_work")
		}
		byID[w.ID] = w
		w.Pending = !verifiedStatus(w.Status)
		w.Scope = phaseScope[w.Phase]
		w.Stage = "foundation"
		if contains(mapIDs, w.ID) {
			w.Stage = "maps_core"
		}
		if contains(identity, w.ID) {
			w.Stage = "identity_and_sessions"
		}
		if contains(final, w.ID) {
			w.Stage = "final_acceptance"
		}
		if w.Scope == "future_extension" {
			w.Stage = "future_extension"
		}
		w.EngineeringDependencies = append([]string{}, w.Dependencies...)
		if v, ok := overrides[w.ID]; ok && w.Stage == "maps_core" {
			w.EngineeringDependencies = list(v)
		}
		recorded := state.Work[w.ID]
		if m := obj(recorded["maps_implementation"]); str(m["status"]) == "verified" {
			w.Maps = m
		}
		w.Verified = verifiedStatus(w.Status) || str(w.Maps["status"]) == "verified"
		if str(w.Maps["status"]) == "verified" {
			w.VerifiedScope = str(w.Maps["scope"])
		} else if w.Verified {
			w.VerifiedScope = "Locally verified within the recorded engineering evidence; remaining original acceptance is shown separately."
		}
		w.Scenarios = coverage.Work[w.ID]
		if w.Scenarios == nil {
			w.Scenarios = []string{}
		}
		w.ScenarioCounts = map[string]int{}
		for _, id := range w.Scenarios {
			status := str(state.Scenarios[id]["status"])
			if status == "" {
				status = "not_run"
			}
			w.ScenarioCounts[status]++
		}
		w.EvidencePaths = evidencePaths(recorded)
		if w.Verified && w.Evidence != "" && !contains(w.EvidencePaths, w.Evidence) {
			w.EvidencePaths = append(w.EvidencePaths, w.Evidence)
		}
		w.MissingDependencies = []string{}
		w.BlockingGates = []string{}
		w.Downstream = []string{}
		w.Reasons = []string{}
	}
	for _, w := range tracker.Work {
		for _, d := range w.Dependencies {
			p, ok := byID[d]
			if !ok {
				return nil, errors.New("unknown_dependency")
			}
			p.Downstream = append(p.Downstream, w.ID)
		}
	}
	// Validate the exact original graph before deriving a display status.
	visiting, done := map[string]bool{}, map[string]bool{}
	var visit func(string) error
	visit = func(id string) error {
		if visiting[id] {
			return errors.New("dependency_cycle")
		}
		if done[id] {
			return nil
		}
		visiting[id] = true
		for _, d := range byID[id].Dependencies {
			if err := visit(d); err != nil {
				return err
			}
		}
		visiting[id] = false
		done[id] = true
		return nil
	}
	for id := range byID {
		if err := visit(id); err != nil {
			return nil, err
		}
	}
	if err := s.loadEngineeringReview(root, checkpoint, byID); err != nil {
		return nil, err
	}
	if err := s.loadSourceDevice(root, byID); err != nil {
		return nil, err
	}
	if err := s.loadChecklists(root); err != nil {
		return nil, err
	}
	for i := range tracker.Work {
		w := &tracker.Work[i]
		for _, d := range w.EngineeringDependencies {
			p, ok := byID[d]
			if !ok {
				return nil, errors.New("unknown_override")
			}
			if !p.Verified {
				w.MissingDependencies = append(w.MissingDependencies, d)
			}
		}
		seen := map[string]bool{}
		var gates func(string)
		gates = func(id string) {
			if seen[id] {
				return
			}
			seen[id] = true
			for _, g := range byID[id].Gates {
				if !gateClosed(str(state.Gates[g]["status"])) && !contains(w.BlockingGates, g) {
					w.BlockingGates = append(w.BlockingGates, g)
				}
			}
			for _, d := range byID[id].Dependencies {
				gates(d)
			}
		}
		gates(w.ID)
		sort.Strings(w.BlockingGates)
		switch {
		case w.Scope == "future_extension":
			w.Readiness = "future"
			w.Reasons = append(w.Reasons, "Future extension; outside active core scope.")
		case w.Stage == "identity_and_sessions" && s.Stage == "maps_core":
			w.Readiness = "deferred"
			w.Reasons = append(w.Reasons, "Deferred by maps-first policy until the maps completion review unlocks identity.")
		case w.Stage == "final_acceptance" && s.Stage != "final_acceptance":
			w.Readiness = "deferred"
			w.Reasons = append(w.Reasons, "Formal acceptance follows maps completion and identity integration.")
		case verifiedStatus(w.Status):
			w.Readiness = "verified"
			w.Reasons = append(w.Reasons, "Recorded local engineering scope verified. This is not a full production acceptance verdict.")
		case len(w.MissingDependencies) > 0:
			w.Readiness = "dependency_blocked"
			w.Reasons = append(w.Reasons, "Engineering prerequisites lack a verified slice: "+strings.Join(w.MissingDependencies, ", "))
		case w.SourceReceipt != nil:
			w.Readiness = "source_review"
			if w.SourceReceipt.Deferred {
				w.Readiness = "deferred"
			}
			w.Reasons = append(w.Reasons, w.SourceReceipt.Summary)
		case w.EngineeringReview != nil:
			w.Readiness = "acceptance_gated"
			w.Reasons = append(w.Reasons, "The recorded review slice is verified. The original package remains open; implementation, integration and acceptance requirements are listed below and in its owner checklist.")
		case !w.Verified && (len(w.BlockingGates) > 0 || w.Status == "blocked"):
			w.Readiness = "external_blocked"
			w.Reasons = append(w.Reasons, "Original source/admission or external prerequisites remain open; isolated engineering requires its owning plan.")
		default:
			w.Readiness = "actionable"
			w.Reasons = append(w.Reasons, "Recorded engineering prerequisites are met. Review the owner record to select the remaining slice; full acceptance can still be gated.")
		}
		if len(w.BlockingGates) > 0 {
			w.Reasons = append(w.Reasons, "Full acceptance has unresolved upstream gates: "+strings.Join(w.BlockingGates, ", "))
		}
		s.Counts[w.Readiness]++
		if w.Pending {
			s.Counts["pending"]++
			if w.Scope == "future_extension" {
				s.Counts["pending_future"]++
			} else {
				s.Counts["pending_core"]++
			}
		}
		if w.Readiness == "acceptance_gated" {
			s.Counts["reviewed_scope"]++
		}
		if w.Verified {
			s.Counts["verified_scope"]++
		}
		s.Work = append(s.Work, *w)
	}
	for _, name := range tracker.Catalogues {
		var catalogue struct {
			Cases []Object `json:"cases"`
		}
		if err := read(root, "docs/implementation-plan/"+name, &catalogue, s.Inputs); err != nil {
			return nil, err
		}
		for _, scenario := range catalogue.Cases {
			r := state.Scenarios[str(scenario["id"])]
			scenario["definition_status"] = scenario["status"]
			scenario["status"] = "not_run"
			if str(r["status"]) != "" {
				scenario["status"] = r["status"]
			}
			scenario["execution_scope"] = r["scope"]
			scenario["recorded_evidence"] = r["evidence_path"]
			scenario["source_catalogue"] = name
			s.Scenarios = append(s.Scenarios, scenario)
		}
	}
	for _, f := range s.Features {
		f["scenarios"] = coverage.Features[str(f["id"])]
		f["status_note"] = "Feature definition status; execution is tracked by linked scenarios and work packages."
	}
	for id, definition := range tracker.Gates {
		g := state.Gates[id]
		status := str(g["status"])
		if status == "" {
			status = "unknown"
		}
		note := str(g["current_research_note"])
		if note == "" {
			note = str(g["note"])
		}
		s.Gates = append(s.Gates, Object{"id": id, "definition": definition, "status": status, "note": note, "evidence": g["evidence"]})
	}
	sort.Slice(s.Gates, func(i, j int) bool { return str(s.Gates[i]["id"]) < str(s.Gates[j]["id"]) })
	for _, key := range []string{"ready_35_engineering", "regional_functional_batch", "combined_worker_control_analysis", "postal_source_catalogue_review", "host_performance_cleanup", "native_search_scale_batch", "public_postal_composition"} {
		if v, ok := checkpoint[key]; ok {
			s.Latest = append(s.Latest, Object{"key": key, "record": v})
		}
	}
	s.Counts["work"] = len(s.Work)
	s.Counts["scenarios"] = len(s.Scenarios)
	s.Counts["features"] = len(s.Features)
	s.Counts["units"] = len(s.Units)
	s.Counts["requirements"] = len(s.Requirements)
	return s, nil
}
