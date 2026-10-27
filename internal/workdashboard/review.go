package workdashboard

import (
	"errors"
	"strings"
)

const engineeringReviewFile = "docs/implementation-plan/ready-35-review.v1.json"

// EngineeringReview is an explicit scoped result, never original acceptance.
type EngineeringReview struct {
	Status     string `json:"status"`
	Result     string `json:"result"`
	Remaining  string `json:"remaining"`
	Assessment string `json:"assessment"`
	Evidence   string `json:"evidence"`
}

func (s *Snapshot) loadEngineeringReview(root string, checkpoint Object, work map[string]*Work) error {
	record := obj(checkpoint["ready_35_engineering"])
	if len(record) == 0 {
		return nil
	}
	if str(record["status"]) != "verified_in_scope" || str(record["assessment"]) != engineeringReviewFile {
		return errors.New("engineering_review_not_verified")
	}
	var assessment struct {
		Version      int  `json:"schema_version"`
		Count        int  `json:"package_count"`
		Completed    int  `json:"full_packages_completed"`
		Preserved    bool `json:"original_statuses_preserved"`
		MapsComplete bool `json:"maps_stage_complete"`
		Identity     bool `json:"unlock_identity"`
		Production   bool `json:"production_ready"`
		Work         []struct {
			ID        string `json:"id"`
			Recorded  string `json:"recorded_status"`
			Status    string `json:"engineering_status"`
			Result    string `json:"engineering"`
			Remaining string `json:"remaining"`
			Accepted  bool   `json:"acceptance_complete"`
		} `json:"work_packages"`
	}
	if err := read(root, engineeringReviewFile, &assessment, s.Inputs); err != nil {
		return err
	}
	if assessment.Version != 1 || assessment.Count < 1 || assessment.Count != len(assessment.Work) || assessment.Completed != 0 || !assessment.Preserved || assessment.MapsComplete || assessment.Identity || assessment.Production {
		return errors.New("engineering_review_scope_invalid")
	}
	proof := str(record["final_evidence"])
	if !strings.HasPrefix(proof, "evidence/") || !strings.HasSuffix(proof, "/report.json") {
		return errors.New("engineering_review_proof_invalid")
	}
	var receipt struct {
		Status     string   `json:"status"`
		Errors     []string `json:"errors"`
		Count      int      `json:"packages_reviewed"`
		Production bool     `json:"production_ready"`
	}
	if err := read(root, proof, &receipt, s.Inputs); err != nil {
		return err
	}
	if receipt.Status != "passed" || len(receipt.Errors) != 0 || receipt.Count != assessment.Count || receipt.Production {
		return errors.New("engineering_review_proof_unpassed")
	}
	seen := map[string]bool{}
	for _, row := range assessment.Work {
		w := work[row.ID]
		if w == nil || seen[row.ID] || row.Recorded != w.Status || row.Status != "complete_in_reviewed_scope" || strings.TrimSpace(row.Result) == "" || strings.TrimSpace(row.Remaining) == "" || row.Accepted {
			return errors.New("engineering_review_row_invalid")
		}
		seen[row.ID] = true
		w.EngineeringReview = &EngineeringReview{Status: row.Status, Result: row.Result, Remaining: row.Remaining, Assessment: engineeringReviewFile, Evidence: proof}
		if !contains(w.EvidencePaths, proof) {
			w.EvidencePaths = append(w.EvidencePaths, proof)
		}
	}
	return nil
}
