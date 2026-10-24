package quality

import (
	"encoding/json"
	"mapsservice.local/maps/internal/ingestion"
	"os"
	"path/filepath"
	"testing"
)

func minimalReport() Report {
	return Report{SchemaVersion: 1, Algorithm: Algorithm, Release: "00000000-0000-4000-8000-000000000001", ReviewRequired: true, Features: []Feature{{ID: "one", Quarantined: true, RepairReviewable: true, Canonical: Shape{EWKB: "00", SHA256: ingestion.Digest([]byte{0})}, Repair: &Shape{EWKB: "01", SHA256: ingestion.Digest([]byte{1}), Valid: true, Type: "MULTIPOLYGON"}}}}
}
func TestReviewHashBindingAndCollapse(t *testing.T) {
	r := minimalReport()
	raw, _ := json.Marshal(r)
	sha := ingestion.Digest(raw)
	if _, e := Review(raw, sha, "decline", "operator", "split differs from source"); e != nil {
		t.Fatal(e)
	}
	d, e := Review(raw, sha, "approve", "operator", "inspected two parts")
	if e != nil || d.ProductionAdmitted || len(d.Derivatives) != 1 {
		t.Fatal("review silently admitted or missed derivative", e)
	}
	for _, c := range []struct{ hash, decision, actor, reason string }{{"stale", "approve", "operator", "why"}, {sha, "accept", "operator", "why"}, {sha, "approve", "", "why"}, {sha, "approve", "operator", " "}} {
		if _, e := Review(raw, c.hash, c.decision, c.actor, c.reason); e == nil {
			t.Fatal("invalid review accepted")
		}
	}
	r.Features[0].Repair.Type = "MULTILINESTRING"
	r.Features[0].RepairReviewable = false
	raw, _ = json.Marshal(r)
	if _, e := Review(raw, ingestion.Digest(raw), "approve", "operator", "looked"); e == nil {
		t.Fatal("collapsed repair approved")
	}
	if _, e := Review(raw, ingestion.Digest(raw), "decline", "operator", "collapsed"); e != nil {
		t.Fatal(e)
	}
}
func TestImmutableArtifactsAndConfinement(t *testing.T) {
	dir := t.TempDir()
	root, e := os.OpenRoot(dir)
	if e != nil {
		t.Fatal(e)
	}
	defer root.Close()
	if e = WriteImmutable(root, "report.json", []byte("first")); e != nil {
		t.Fatal(e)
	}
	if e = WriteImmutable(root, "report.json", []byte("second")); e == nil {
		t.Fatal("clobbered artifact")
	}
	if e = WriteImmutable(root, "../escape", []byte("bad")); e == nil {
		t.Fatal("escaped root")
	}
	outside := filepath.Join(t.TempDir(), "sentinel")
	_ = os.WriteFile(outside, []byte("preserve"), 0600)
	if e = os.Symlink(outside, filepath.Join(dir, "linked.json")); e != nil {
		t.Fatal(e)
	}
	if e = WriteImmutable(root, "linked.json", []byte("bad")); e == nil {
		t.Fatal("followed symlink")
	}
	raw, _ := os.ReadFile(outside)
	if string(raw) != "preserve" {
		t.Fatal("sentinel changed")
	}
	files, _ := os.ReadDir(dir)
	if len(files) != 2 {
		t.Fatal("temporary files leaked")
	}
}
func TestDriftBoundaryAndIdentity(t *testing.T) {
	before := &Report{Release: "prior", Strata: map[string]int{"island": 1}}
	after := &Report{Strata: map[string]int{}}
	for i, id := range []string{"a", "b", "c", "d", "e", "f", "g", "h", "i", "j"} {
		f := Feature{ID: id, PIN: "12345" + string(rune('0'+i)), State: "old", Stratum: "rural"}
		before.Features = append(before.Features, f)
		if i < 9 {
			after.Features = append(after.Features, f)
		}
	}
	after.Features[0].State = "new"
	d := Compare(before, after, "literal-hash")
	codes := map[string]bool{}
	for _, f := range d.Findings {
		codes[f.Code] = true
	}
	if d.CodeDeltaFraction != 0.1 || codes["CODE_COUNT_DRIFT"] || !codes["STATE_CHANGED"] || !codes["STRATUM_LOST"] || !codes["FEATURE_REMOVED"] {
		t.Fatal("wrong threshold/identity findings", d)
	}
	after.Features = after.Features[:8]
	d = Compare(before, after, "literal-hash")
	found := false
	for _, f := range d.Findings {
		found = found || f.Code == "CODE_COUNT_DRIFT"
	}
	if !found {
		t.Fatal("over threshold missed")
	}
}
