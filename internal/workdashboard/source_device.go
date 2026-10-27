package workdashboard

import (
	"errors"
	"os"
	"path/filepath"
	"strings"
)

const sourceDeviceFile = "docs/implementation-plan/source-device-status.v1.json"

type SourceReceipt struct {
	ID        string   `json:"id"`
	Summary   string   `json:"summary"`
	Received  []string `json:"received"`
	Remaining []string `json:"remaining"`
	Human     string   `json:"human_action"`
	Agent     string   `json:"agent_action"`
	Deferred  bool     `json:"deferred"`
	Evidence  []string `json:"evidence"`
}

func (s *Snapshot) loadSourceDevice(root string, work map[string]*Work) error {
	s.SourceDevice = Object{}
	if _, err := os.Stat(filepath.Join(root, sourceDeviceFile)); os.IsNotExist(err) {
		return nil
	}
	var doc struct {
		Version          int             `json:"schema_version"`
		Production       bool            `json:"production_admitted"`
		Sources          []SourceReceipt `json:"sources"`
		Phone            Object          `json:"phone_testing"`
		Responsibilities []Object        `json:"gate_responsibilities"`
	}
	if err := read(root, sourceDeviceFile, &doc, s.Inputs); err != nil {
		return err
	}
	if doc.Version != 1 || doc.Production {
		return errors.New("source_receipt_scope_invalid")
	}
	seen := map[string]bool{}
	for _, receipt := range doc.Sources {
		w := work[receipt.ID]
		if w == nil || seen[receipt.ID] || strings.TrimSpace(receipt.Summary) == "" || len(receipt.Received) == 0 || len(receipt.Remaining) == 0 || receipt.Agent == "" || receipt.Human == "" {
			return errors.New("source_receipt_invalid")
		}
		seen[receipt.ID] = true
		copy := receipt
		w.SourceReceipt = &copy
		w.EvidencePaths = append(w.EvidencePaths, receipt.Evidence...)
	}
	s.SourceDevice = Object{"phone_testing": doc.Phone, "gate_responsibilities": doc.Responsibilities, "record_path": sourceDeviceFile}
	return nil
}
