package releases

import (
	"bytes"
	"encoding/json"
	"time"
)

// RetentionPolicy is the operator's explicit preserved-resource policy. It does
// not admit native files or authorize production collection.
type RetentionPolicy struct {
	Version            int    `json:"schema_version"`
	ID                 string `json:"policy_id"`
	Authority          string `json:"authority"`
	SelectedAt         string `json:"selected_at_utc"`
	Seconds            int64  `json:"rollback_retention_seconds"`
	Previous           int    `json:"minimum_previous_release_sets"`
	ProtectInUse       bool   `json:"active_and_in_use_always_protected"`
	PreserveSources    bool   `json:"source_uploads_evidence_and_user_records_preserved"`
	ProductionDeletion bool   `json:"production_deletion_authorized"`
	Scope              string `json:"scope"`
}

// DecodeRetentionPolicy reuses the manifest grammar: duplicates, unknown fields,
// trailing JSON, nulls, oversized input and invalid UTF-8 are refused.
func DecodeRetentionPolicy(raw []byte) (RetentionPolicy, RetentionRules, error) {
	var p RetentionPolicy
	if strict(raw, &p) != nil {
		return RetentionPolicy{}, RetentionRules{}, ErrInput
	}
	var fields map[string]json.RawMessage
	if json.Unmarshal(raw, &fields) != nil || len(fields) != 10 {
		return RetentionPolicy{}, RetentionRules{}, ErrInput
	}
	for _, value := range fields {
		if bytes.Equal(bytes.TrimSpace(value), []byte("null")) {
			return RetentionPolicy{}, RetentionRules{}, ErrInput
		}
	}
	t, e := time.Parse(time.RFC3339Nano, p.SelectedAt)
	_, offset := t.Zone()
	if p.Version != 1 || !token.MatchString(p.ID) || len(p.Authority) < 1 || len(p.Authority) > 512 || len(p.Scope) < 1 || len(p.Scope) > 2048 || e != nil || offset != 0 || t.Year() < 2026 || t.Year() > 2200 || !p.ProtectInUse || !p.PreserveSources || p.ProductionDeletion || p.Seconds < 1 || p.Seconds > 86400 {
		return RetentionPolicy{}, RetentionRules{}, ErrInput
	}
	rules := RetentionRules{time.Duration(p.Seconds) * time.Second, p.Previous}
	if !rules.valid() {
		return RetentionPolicy{}, RetentionRules{}, ErrInput
	}
	return p, rules, nil
}
