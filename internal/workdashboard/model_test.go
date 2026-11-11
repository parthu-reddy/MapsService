package workdashboard

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"net/http/httptest"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"testing"
	"time"
)

func put(t *testing.T, root, name string, v any) {
	t.Helper()
	p := filepath.Join(root, name)
	if err := os.MkdirAll(filepath.Dir(p), 0700); err != nil {
		t.Fatal(err)
	}
	b, err := json.Marshal(v)
	if err != nil {
		t.Fatal(err)
	}
	if err = os.WriteFile(p, b, 0600); err != nil {
		t.Fatal(err)
	}
}
func fixture(t *testing.T) string {
	t.Helper()
	root := t.TempDir()
	put(t, root, "docs/implementation-plan/PLAN-TRACKER.json", Object{
		"phases": []Object{{"id": "P00", "scope": "core"}, {"id": "P01", "scope": "core"}, {"id": "P04", "scope": "core"}, {"id": "P05", "scope": "core"}, {"id": "P06", "scope": "core"}, {"id": "P13", "scope": "core"}, {"id": "P16", "scope": "future_extension"}},
		"work_packages": []Object{
			{"id": "P00-W01", "phase_id": "P00", "status": "locally_verified", "dependencies": []string{}, "deliverable": "Foundation"},
			{"id": "P01-W02", "phase_id": "P01", "status": "blocked", "dependencies": []string{"P00-W01"}, "external_gates": []string{"G-POSTAL-SOURCE"}},
			{"id": "P04-W06", "phase_id": "P04", "status": "planned", "dependencies": []string{"P01-W02"}},
			{"id": "P05-W05", "phase_id": "P05", "status": "locally_verified", "dependencies": []string{"P00-W01"}},
			{"id": "P06-W04", "phase_id": "P06", "status": "in_progress", "dependencies": []string{"P00-W01"}, "maps_implementation": Object{"status": "verified", "scope": "tiny fixture only"}},
			{"id": "P06-W06", "phase_id": "P06", "status": "in_progress", "dependencies": []string{"P06-W04", "P05-W05"}},
			{"id": "P13-W03", "phase_id": "P13", "status": "in_progress", "dependencies": []string{"P06-W04"}},
			{"id": "P16-W01", "phase_id": "P16", "status": "planned", "dependencies": []string{"P00-W01"}},
		},
		"scenario_catalogues":       []string{"SCENARIOS-FOUNDATION.json", "SCENARIOS-DOMAINS.json", "SCENARIOS-CROSSCUTTING.json"},
		"implementation_units":      []Object{{"id": "OG07", "directory": "phased-plan/fixture", "primary_work_package_ids": []string{"P13-W03", "P06-W04"}}},
		"external_gate_definitions": Object{"G-POSTAL-SOURCE": "Exact source admission"},
		"maps_first_execution":      Object{"active_stage": "maps_core", "maps_core": Object{"work_package_ids": []string{"P06-W04", "P06-W06", "P13-W03"}, "implementation_dependency_overrides": Object{"P06-W06": []string{"P06-W04"}}}, "identity_and_sessions": Object{"work_package_ids": []string{"P05-W05"}}},
	})
	put(t, root, "execution/STATE.json", Object{"work_packages": Object{}, "scenarios": Object{"P00-T001": Object{"status": "passed", "scope": "engineering_contract"}}, "external_gates": Object{"G-POSTAL-SOURCE": Object{"status": "open"}}})
	put(t, root, "execution/CHECKPOINT.json", Object{"next_safe_action": "Continue maps engineering"})
	put(t, root, "docs/implementation-plan/SCENARIO-COVERAGE.json", Object{"work_package_scenarios": Object{"P00-W01": []string{"P00-T001", "P00-T002"}}})
	put(t, root, "docs/implementation-plan/SCENARIOS-FOUNDATION.json", Object{"cases": []Object{{"id": "P00-T001", "status": "planned"}, {"id": "P00-T002", "status": "planned"}}})
	if err := os.MkdirAll(filepath.Join(root, "phased-plan/fixture"), 0700); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(root, "phased-plan/fixture/checklist.md"), []byte("# Owner\n- [x] Bounded public pair\n- [ ] Deploy and verify full migration matrix\n"), 0600); err != nil {
		t.Fatal(err)
	}
	for _, name := range []string{"SCENARIOS-DOMAINS.json", "SCENARIOS-CROSSCUTTING.json"} {
		put(t, root, "docs/implementation-plan/"+name, Object{"cases": []Object{}})
	}
	return root
}

// Keep the real current planning inventory/checklist bytes, but supply its small
// historical receipt dependency in an isolated root. Production Load still
// refuses a missing receipt; CI never writes fixture projections into evidence/.
func repositoryFixture(t *testing.T) string {
	t.Helper()
	repository, err := filepath.Abs("../..")
	if err != nil {
		t.Fatal(err)
	}
	root := t.TempDir()
	copyFile := func(name string) {
		t.Helper()
		if !filepath.IsLocal(name) {
			t.Fatal("nonlocal fixture input")
		}
		data, err := os.ReadFile(filepath.Join(repository, name))
		if err != nil {
			t.Fatal(err)
		}
		destination := filepath.Join(root, name)
		if err = os.MkdirAll(filepath.Dir(destination), 0700); err != nil {
			t.Fatal(err)
		}
		if err = os.WriteFile(destination, data, 0600); err != nil {
			t.Fatal(err)
		}
	}
	for _, name := range []string{"docs/implementation-plan/PLAN-TRACKER.json", "execution/STATE.json", "execution/CHECKPOINT.json", "docs/implementation-plan/SCENARIO-COVERAGE.json", "docs/implementation-plan/SCENARIOS-FOUNDATION.json", "docs/implementation-plan/SCENARIOS-DOMAINS.json", "docs/implementation-plan/SCENARIOS-CROSSCUTTING.json", engineeringReviewFile, sourceDeviceFile} {
		copyFile(name)
	}
	var tracker struct {
		Units []struct {
			Directory string `json:"directory"`
		} `json:"implementation_units"`
	}
	data, err := os.ReadFile(filepath.Join(root, "docs/implementation-plan/PLAN-TRACKER.json"))
	if err != nil || json.Unmarshal(data, &tracker) != nil {
		t.Fatal("current planning inventory")
	}
	for _, unit := range tracker.Units {
		copyFile(unit.Directory + "/checklist.md")
	}
	var checkpoint struct {
		Review struct {
			Proof string `json:"final_evidence"`
		} `json:"ready_35_engineering"`
	}
	data, err = os.ReadFile(filepath.Join(root, "execution/CHECKPOINT.json"))
	if err != nil || json.Unmarshal(data, &checkpoint) != nil || !filepath.IsLocal(checkpoint.Review.Proof) {
		t.Fatal("current review reference")
	}
	var provenance struct {
		Files map[string]string `json:"files"`
	}
	data, err = os.ReadFile("testdata/provenance.json")
	if err != nil || json.Unmarshal(data, &provenance) != nil {
		t.Fatal("historical fixture provenance")
	}
	data, err = os.ReadFile("testdata/ready35-report.json")
	if err != nil {
		t.Fatal(err)
	}
	hash := sha256.Sum256(data)
	if hex.EncodeToString(hash[:]) != provenance.Files["ready35-report.json"] {
		t.Fatal("historical fixture changed")
	}
	destination := filepath.Join(root, checkpoint.Review.Proof)
	if err = os.MkdirAll(filepath.Dir(destination), 0700); err != nil {
		t.Fatal(err)
	}
	if err = os.WriteFile(destination, data, 0600); err != nil {
		t.Fatal(err)
	}
	return root
}

func TestScopedReadinessNeverPromotesOriginalAcceptance(t *testing.T) {
	root := fixture(t)
	before, _ := os.ReadFile(filepath.Join(root, "execution/STATE.json"))
	s, err := Load(root)
	if err != nil {
		t.Fatal(err)
	}
	rows := map[string]Work{}
	for _, w := range s.Work {
		rows[w.ID] = w
	}
	expect := map[string]string{"P00-W01": "verified", "P01-W02": "external_blocked", "P04-W06": "dependency_blocked", "P05-W05": "deferred", "P06-W04": "actionable", "P06-W06": "actionable", "P13-W03": "actionable", "P16-W01": "future"}
	for id, status := range expect {
		if rows[id].Readiness != status {
			t.Errorf("%s readiness=%s want=%s", id, rows[id].Readiness, status)
		}
	}
	if rows["P06-W04"].Status != "in_progress" || !rows["P06-W04"].Verified || rows["P06-W04"].VerifiedScope != "tiny fixture only" {
		t.Fatal("scoped evidence promoted or lost")
	}
	if !reflect.DeepEqual(rows["P06-W06"].Dependencies, []string{"P06-W04", "P05-W05"}) || !reflect.DeepEqual(rows["P06-W06"].EngineeringDependencies, []string{"P06-W04"}) {
		t.Fatal("original graph changed")
	}
	if !reflect.DeepEqual(rows["P04-W06"].BlockingGates, []string{"G-POSTAL-SOURCE"}) {
		t.Fatal("transitive source gate lost")
	}
	if str(s.Scenarios[1]["status"]) != "not_run" || str(s.Scenarios[0]["status"]) != "passed" || s.Production {
		t.Fatal("planned scenario or production state promoted")
	}
	if s.Counts["pending"] != 6 || s.Counts["pending_core"] != 5 || s.Counts["pending_future"] != 1 || !rows["P06-W04"].Pending || rows["P05-W05"].Pending {
		t.Fatal("readiness or verified slice hid unfinished original packages")
	}
	after, _ := os.ReadFile(filepath.Join(root, "execution/STATE.json"))
	if string(before) != string(after) {
		t.Fatal("read model mutated source")
	}
}

func TestEveryOriginalItemAppearsAndSourceBytesAreFingerprinted(t *testing.T) {
	root := repositoryFixture(t)
	s, err := Load(root)
	if err != nil {
		t.Fatal(err)
	}
	var tracker struct {
		Work     []Object `json:"work_packages"`
		Features []Object `json:"requested_feature_items"`
		Units    []Object `json:"implementation_units"`
	}
	b, _ := os.ReadFile(filepath.Join(root, "docs/implementation-plan/PLAN-TRACKER.json"))
	if err = json.Unmarshal(b, &tracker); err != nil {
		t.Fatal(err)
	}
	if len(s.Work) != len(tracker.Work) || len(s.Features) != len(tracker.Features) || len(s.Units) != len(tracker.Units) {
		t.Fatal("main plan inventory omitted")
	}
	seen := map[string]bool{}
	for _, w := range s.Work {
		if seen[w.ID] {
			t.Fatal("duplicate package")
		}
		seen[w.ID] = true
	}
	for _, w := range tracker.Work {
		if !seen[str(w["id"])] {
			t.Fatal("missing package")
		}
	}
	count := 0
	for _, name := range []string{"SCENARIOS-FOUNDATION.json", "SCENARIOS-DOMAINS.json", "SCENARIOS-CROSSCUTTING.json"} {
		var catalogue struct {
			Cases []Object `json:"cases"`
		}
		b, _ := os.ReadFile(filepath.Join(root, "docs/implementation-plan/"+name))
		if err = json.Unmarshal(b, &catalogue); err != nil {
			t.Fatal(err)
		}
		count += len(catalogue.Cases)
	}
	if len(s.Scenarios) != count {
		t.Fatal("scenario omitted")
	}
	if len(s.Inputs) != 10+len(tracker.Units) || len(s.Checklists) != len(tracker.Units) || s.Counts["checklist_open"] == 0 || s.Inputs[engineeringReviewFile] == "" || s.Inputs[sourceDeviceFile] == "" || s.Counts["reviewed_scope"] != 35 || s.Counts["acceptance_gated"] != 35 || s.Counts["actionable"] != 0 || s.Counts["source_review"] != 1 {
		t.Fatal("source closure not fingerprinted")
	}
	for _, owner := range s.Checklists {
		raw, err := os.ReadFile(filepath.Join(root, owner.Path))
		if err != nil {
			t.Fatal(err)
		}
		hash := sha256.Sum256(raw)
		if s.Inputs[owner.Path] != hex.EncodeToString(hash[:]) {
			t.Fatal("checklist bytes missing from snapshot fingerprint")
		}
	}
}

func TestSourceReceiptsDistinguishValidationAndDeferral(t *testing.T) {
	root := fixture(t)
	before, _ := os.ReadFile(filepath.Join(root, "execution/STATE.json"))
	a := SourceReceipt{ID: "P01-W02", Summary: "Publisher info received", Received: []string{"Exact distributor version bytes"}, Remaining: []string{"Quality review"}, Human: "No repeat upload", Agent: "Validate quality"}
	b := a
	b.ID = "P13-W03"
	b.Deferred = true
	doc := Object{"schema_version": 1, "production_admitted": false, "sources": []SourceReceipt{a, b}, "phone_testing": Object{"status": "preparing"}}
	put(t, root, sourceDeviceFile, doc)
	server := &Server{Root: root}
	s, err := server.current()
	if err != nil {
		t.Fatal(err)
	}
	for _, w := range s.Work {
		if w.ID == a.ID && (w.Readiness != "source_review" || w.Status != "blocked" || w.Verified || w.SourceReceipt.Human != "No repeat upload") {
			t.Fatal("source availability promoted acceptance")
		}
		if w.ID == b.ID && w.Readiness != "deferred" {
			t.Fatal("explicit deferral lost")
		}
		if w.ID == "P04-W06" && !reflect.DeepEqual(w.BlockingGates, []string{"G-POSTAL-SOURCE"}) {
			t.Fatal("source gate disappeared")
		}
	}
	a.Agent = "Updated bounded quality checks"
	doc["sources"] = []SourceReceipt{a, b}
	put(t, root, sourceDeviceFile, doc)
	s, err = server.current()
	if err != nil {
		t.Fatal(err)
	}
	for _, w := range s.Work {
		if w.ID == a.ID && w.SourceReceipt.Agent != a.Agent {
			t.Fatal("cached stale source responsibility")
		}
	}
	for _, fault := range []string{"duplicate", "unknown", "missing_agent", "missing_remaining", "production"} {
		t.Run(fault, func(t *testing.T) {
			bad := a
			copyDoc := Object{}
			for k, v := range doc {
				copyDoc[k] = v
			}
			copyDoc["sources"] = []SourceReceipt{bad, b}
			switch fault {
			case "duplicate":
				copyDoc["sources"] = []SourceReceipt{a, a}
			case "unknown":
				bad.ID = "P99-W99"
				copyDoc["sources"] = []SourceReceipt{bad}
			case "missing_agent":
				bad.Agent = ""
				copyDoc["sources"] = []SourceReceipt{bad}
			case "missing_remaining":
				bad.Remaining = nil
				copyDoc["sources"] = []SourceReceipt{bad}
			case "production":
				copyDoc["production_admitted"] = true
			}
			put(t, root, sourceDeviceFile, copyDoc)
			if _, err := server.current(); err == nil {
				t.Fatal("invalid source projection accepted")
			}
			put(t, root, sourceDeviceFile, doc)
		})
	}
	after, _ := os.ReadFile(filepath.Join(root, "execution/STATE.json"))
	if string(before) != string(after) {
		t.Fatal("source projection changed acceptance state")
	}
}

func TestReviewedEngineeringKeepsAcceptanceAndRefreshes(t *testing.T) {
	root := fixture(t)
	before, _ := os.ReadFile(filepath.Join(root, "execution/STATE.json"))
	proof := "evidence/review/report.json"
	put(t, root, "execution/CHECKPOINT.json", Object{"ready_35_engineering": Object{"status": "verified_in_scope", "assessment": engineeringReviewFile, "final_evidence": proof}})
	row := Object{"id": "P13-W03", "recorded_status": "in_progress", "engineering_status": "complete_in_reviewed_scope", "engineering": "Durable reconstruction verified", "remaining": "Operator storage matrix missing", "acceptance_complete": false}
	review := Object{"schema_version": 1, "package_count": 1, "full_packages_completed": 0, "original_statuses_preserved": true, "work_packages": []Object{row}}
	put(t, root, engineeringReviewFile, review)
	put(t, root, proof, Object{"status": "passed", "packages_reviewed": 1, "errors": []string{}})
	server := &Server{Root: root}
	first, err := server.current()
	if err != nil || first.Counts["acceptance_gated"] != 1 || first.Counts["actionable"] != 2 || first.Counts["verified_scope"] != 3 {
		t.Fatal("review projection", err, first)
	}
	var reviewed Work
	for _, w := range first.Work {
		if w.ID == "P13-W03" {
			reviewed = w
		}
	}
	if reviewed.Status != "in_progress" || reviewed.Verified || reviewed.EngineeringReview == nil || reviewed.EngineeringReview.Remaining != "Operator storage matrix missing" || first.Production {
		t.Fatal("review promoted original acceptance or lost remaining work")
	}
	if first.Counts["pending"] != 6 || first.Counts["checklist_open"] != 1 || first.Checklists[0].Open != 1 || len(first.Checklists[0].Work) != 2 {
		t.Fatal("review hid open work or counted the shared owner twice")
	}
	// A review-only edit must refresh a cached snapshot even when the seven
	// original planning files are unchanged.
	row["remaining"] = "Independent version and storage matrix missing"
	put(t, root, engineeringReviewFile, review)
	second, err := server.current()
	if err != nil {
		t.Fatal(err)
	}
	for _, w := range second.Work {
		if w.ID == "P13-W03" && w.EngineeringReview.Remaining != row["remaining"] {
			t.Fatal("cached stale review")
		}
	}
	// A source-only unchecked entry must refresh immediately without changing
	// review receipts, tracker statuses or the source checkbox itself.
	checklist := filepath.Join(root, "phased-plan/fixture/checklist.md")
	changedChecklist := "# Owner\n- [x] Bounded public pair\n- [ ] Deploy and verify full migration matrix\n- [ ] Implement physical artifact collection\n"
	if err := os.WriteFile(checklist, []byte(changedChecklist), 0600); err != nil {
		t.Fatal(err)
	}
	third, err := server.current()
	if err != nil || third.Counts["checklist_open"] != 2 || third.Counts["reviewed_scope"] != 1 || third.Counts["pending"] != 6 {
		t.Fatal("checklist-only edit was hidden by review/cache", err)
	}
	retained, _ := os.ReadFile(checklist)
	if string(retained) != changedChecklist {
		t.Fatal("dashboard changed a checklist")
	}
	for _, fault := range []string{"pending_proof", "duplicate_id", "unknown_id", "changed_status", "accepted", "missing_gate", "missing_completion"} {
		t.Run(fault, func(t *testing.T) {
			changed := Object{}
			for k, v := range row {
				changed[k] = v
			}
			copyReview := Object{}
			for k, v := range review {
				copyReview[k] = v
			}
			copyReview["work_packages"] = []Object{changed}
			switch fault {
			case "pending_proof":
				put(t, root, proof, Object{"status": "running", "packages_reviewed": 1})
			case "duplicate_id":
				copyReview["package_count"] = 2
				copyReview["work_packages"] = []Object{changed, changed}
				put(t, root, proof, Object{"status": "passed", "packages_reviewed": 2})
			case "unknown_id":
				changed["id"] = "P99-W99"
			case "changed_status":
				changed["recorded_status"] = "planned"
			case "accepted":
				changed["acceptance_complete"] = true
			case "missing_gate":
				delete(changed, "remaining")
			case "missing_completion":
				delete(changed, "engineering_status")
			}
			put(t, root, engineeringReviewFile, copyReview)
			if _, err := server.current(); err == nil {
				t.Fatal("invalid review became completion")
			}
			put(t, root, proof, Object{"status": "passed", "packages_reviewed": 1})
			put(t, root, engineeringReviewFile, review)
		})
	}
	after, _ := os.ReadFile(filepath.Join(root, "execution/STATE.json"))
	if string(before) != string(after) {
		t.Fatal("dashboard mutated execution")
	}
}

func TestReadOnlyHTTPRestrictsHostPathsAndFreshness(t *testing.T) {
	root := fixture(t)
	web := t.TempDir()
	os.WriteFile(filepath.Join(web, "index.html"), []byte("dashboard"), 0600)
	s := &Server{Root: root, Web: web}
	for _, c := range []struct {
		method, path, host string
		code               int
	}{{"GET", "/api/snapshot", "127.0.0.1:8820", 200}, {"GET", "/source?path=phased-plan/fixture/checklist.md", "127.0.0.1:8820", 200}, {"POST", "/api/snapshot", "127.0.0.1:8820", 405}, {"GET", "/api/snapshot", "foreign.example", 403}, {"GET", "/source?path=execution/STATE.json", "127.0.0.1:8820", 404}, {"GET", "/source?path=../../etc/passwd", "127.0.0.1:8820", 404}, {"GET", "/.git/config", "127.0.0.1:8820", 404}, {"GET", "/", "127.0.0.1:8820", 200}} {
		r := httptest.NewRequest(c.method, c.path, nil)
		r.Host = c.host
		w := httptest.NewRecorder()
		s.ServeHTTP(w, r)
		if w.Code != c.code {
			t.Errorf("%s %s got=%d want=%d", c.method, c.path, w.Code, c.code)
		}
		if w.Header().Get("X-Request-ID") == "" || w.Header().Get("Cache-Control") != "no-store" {
			t.Fatal("correlation/cache boundary absent")
		}
	}
	put(t, root, "execution/CHECKPOINT.json", Object{"next_safe_action": "New source generation with longer text"})
	next, err := s.current()
	if err != nil || next.Next != "New source generation with longer text" {
		t.Fatal("refresh retained stale source")
	}
	outside := t.TempDir()
	os.WriteFile(filepath.Join(outside, "private.json"), []byte("private-canary"), 0600)
	os.Symlink(filepath.Join(outside, "private.json"), filepath.Join(root, "escape.json"))
	if _, err := SafePath(root, "escape.json"); err == nil {
		t.Fatal("symlink escaped root")
	}
}

func TestProcessProjectionHasIdentityAndNoArguments(t *testing.T) {
	rows := parseProcesses("123 42 1.2 8192 00:17 Mon Oct 26 10:15:25 2026 /tools/maps-work-dashboard\ninvalid\n")
	if len(rows) != 1 || rows[123].Started != "Mon Oct 26 10:15:25 2026" || rows[123].Name != "maps-work-dashboard" {
		t.Fatal("process identity lost")
	}
	encoded, _ := json.Marshal(rows)
	if strings.Contains(string(encoded), "/tools/") || strings.Contains(string(encoded), "arguments") {
		t.Fatal("raw command leaked")
	}
}

func TestFreshRegisteredJobsSurviveUnavailableProcessInventory(t *testing.T) {
	root := t.TempDir()
	t.Setenv("PATH", t.TempDir()) // Explicitly unavailable ps/lsof, not an empty host.
	put(t, root, ".tools/work-dashboard/jobs/fresh.json", Object{"session_id": "known-chat", "pid": 123, "state": "running", "instance": "fresh-process-instance", "heartbeat_at": time.Now().UTC().Format(time.RFC3339Nano)})
	put(t, root, ".tools/work-dashboard/jobs/stale.json", Object{"session_id": "other-chat", "pid": 123, "state": "running", "instance": "old-process-instance", "heartbeat_at": time.Now().Add(-time.Minute).UTC().Format(time.RFC3339Nano)})
	activity := (&Server{Root: root}).Activity(context.Background())
	if str(activity["process_status"]) != "unavailable" {
		t.Fatal("missing inventory silently became observed")
	}
	jobs := activity["jobs"].([]Object)
	if len(jobs) != 2 || str(jobs[0]["observed_state"]) != "running_reported_by_supervisor" || str(jobs[1]["observed_state"]) != "stale_heartbeat" {
		t.Fatal("fresh registration lost or reused PID revived stale job")
	}
}
