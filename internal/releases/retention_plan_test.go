package releases

import (
	"reflect"
	"testing"
	"time"
)

func TestRollbackRetentionDistinctPriorAndExactCutoff(t *testing.T) {
	now := time.Date(2026, 10, 28, 0, 0, 0, 0, time.UTC)
	rules := RetentionRules{24 * time.Hour, 1}
	sets := map[string]candidate{"A": {Revision: 2, State: "admitted"}, "B": {Revision: 2, State: "admitted"}, "C": {Revision: 2, State: "admitted"}, "D": {Revision: 1, State: "candidate"}}
	active := "C"
	journal := []publication{{Receipt{SHA256: "A", CandidateRevision: 2}, now.Add(-48 * time.Hour)}, {Receipt{SHA256: "B", CandidateRevision: 2}, now.Add(-24 * time.Hour)}, {Receipt{SHA256: "C", CandidateRevision: 2}, now.Add(-time.Hour)}}
	atBoundary, e := planRetention(sets, journal, &active, 4, now, rules)
	if e != nil || len(atBoundary.OutsideRollbackPolicy) != 0 {
		t.Fatal("cutoff equality deleted", e, atBoundary)
	}
	after, e := planRetention(sets, journal, &active, 4, now.Add(time.Nanosecond), rules)
	if e != nil || !reflect.DeepEqual(after.OutsideRollbackPolicy, []string{"A"}) {
		t.Fatal("strict cutoff", e, after)
	}
	protected := map[string][]string{}
	for _, p := range after.Protected {
		protected[p.SHA256] = p.Reasons
	}
	if !reflect.DeepEqual(protected["D"], []string{"unpublished_candidate"}) || len(protected["B"]) == 0 || len(protected["C"]) == 0 {
		t.Fatal("minimum/active/candidate protection", protected)
	}
	later, e := planRetention(sets, journal, &active, 4, now.Add(72*time.Hour), rules)
	if e != nil || !reflect.DeepEqual(later.OutsideRollbackPolicy, []string{"A"}) {
		t.Fatal("minimum prior must survive age", e, later)
	}
	// Repeated publications count distinct prior sets, not journal occurrences.
	journal = append(journal, publication{Receipt{SHA256: "B", CandidateRevision: 2}, now}, publication{Receipt{SHA256: "C", CandidateRevision: 2}, now.Add(time.Second)})
	rules.MinimumPrevious = 2
	two, e := planRetention(sets, journal, &active, 6, now.Add(72*time.Hour), rules)
	if e != nil || len(two.OutsideRollbackPolicy) != 0 {
		t.Fatal("distinct previous sets", e, two)
	}
	sets["A"] = candidate{Revision: 3, State: "admitted"}
	rules.MinimumPrevious = 1
	changed, e := planRetention(sets, journal, &active, 6, now.Add(72*time.Hour), rules)
	if e != nil || len(changed.OutsideRollbackPolicy) != 0 {
		t.Fatal("unpublished current review generation", e, changed)
	}
	sets["A"] = candidate{Revision: 2, State: "admitted"}
	sets["B"] = candidate{Revision: 3, State: "rejected"}
	reviewed, e := planRetention(sets, journal, &active, 6, now.Add(72*time.Hour), rules)
	if e != nil || !reviewed.MinimumPreviousSatisfied || len(reviewed.OutsideRollbackPolicy) != 0 {
		t.Fatal("rejected previous must not displace last-good rollback", e, reviewed)
	}
	sets["A"] = candidate{Revision: 3, State: "rejected"}
	missing, e := planRetention(sets, journal, &active, 6, now.Add(72*time.Hour), rules)
	if e != nil || missing.MinimumPreviousSatisfied || missing.MinimumPreviousAvailable != 0 {
		t.Fatal("missing rollback capacity hidden", e, missing)
	}
	for _, bad := range []RetentionRules{{0, 1}, {25 * time.Hour, 1}, {time.Hour, 0}, {time.Hour, 1025}} {
		if _, e = planRetention(sets, journal, &active, 6, now, bad); e == nil {
			t.Fatal("unbounded policy")
		}
	}
	if _, e = planRetention(sets, journal, &active, 6, now.Add(-72*time.Hour), RetentionRules{time.Hour, 1}); e == nil {
		t.Fatal("future journal accepted")
	}
}
