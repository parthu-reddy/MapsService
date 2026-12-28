package quality

import (
	"bytes"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"io"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/digest"
	"os"
	"strings"
	"time"
)

type Decision struct {
	SchemaVersion      int      `json:"schema_version"`
	ReportSHA          string   `json:"report_sha256"`
	Release            string   `json:"candidate_release_id"`
	Decision           string   `json:"decision"`
	Reviewer           string   `json:"reviewer"`
	Reason             string   `json:"reason"`
	CreatedAt          string   `json:"created_at_utc"`
	Derivatives        []string `json:"reviewed_derivative_ewkb_sha256"`
	ProductionAdmitted bool     `json:"production_admitted"`
}

// DecodeReport reads only bounded tool-generated review artifacts. A checksum is
// an integrity binding, not a signature or evidence of source admission.
func DecodeReport(raw []byte, expected string) (*Report, error) {
	if len(raw) > ReportLimit {
		return nil, problem(413, "PAYLOAD_TOO_LARGE", "report")
	}
	if len(expected) != 64 || digest.Hex(raw) != expected {
		return nil, problem(412, "REPORT_HASH_MISMATCH", "report")
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	var r Report
	if d.Decode(&r) != nil {
		return nil, problem(400, "INVALID_REPORT", "report")
	}
	var extra any
	if d.Decode(&extra) != io.EOF || r.SchemaVersion != 1 || r.Algorithm != Algorithm || r.ProductionAdmitted || !r.ReviewRequired || !ingestion.ReleaseID.MatchString(r.Release) || len(r.Features) == 0 || len(r.Features) > FeatureLimit {
		return nil, problem(400, "INVALID_REPORT", "report")
	}
	seen := map[string]bool{}
	for _, f := range r.Features {
		if !identifier.MatchString(f.ID) || seen[f.ID] {
			return nil, problem(400, "INVALID_REPORT", "feature")
		}
		seen[f.ID] = true
		for _, s := range []*Shape{&f.Canonical, f.Repair} {
			if s == nil {
				continue
			}
			ewkb, e := hex.DecodeString(s.EWKB)
			if e != nil || digest.Hex(ewkb) != s.SHA256 {
				return nil, problem(400, "INVALID_REPORT", "ewkb")
			}
		}
	}
	return &r, nil
}
func Review(raw []byte, expected, decision, reviewer, reason string) (*Decision, error) {
	r, err := DecodeReport(raw, expected)
	if err != nil {
		return nil, err
	}
	if (decision != "approve" && decision != "decline") || !identifier.MatchString(reviewer) || strings.TrimSpace(reason) == "" || len(reason) > 1024 {
		return nil, problem(400, "INVALID_REVIEW", "review")
	}
	d := &Decision{SchemaVersion: 1, ReportSHA: expected, Release: r.Release, Decision: decision, Reviewer: reviewer, Reason: reason, CreatedAt: time.Now().UTC().Format(time.RFC3339Nano), Derivatives: []string{}}
	for _, f := range r.Features {
		if f.Quarantined {
			if decision == "approve" && (!f.RepairReviewable || f.Repair == nil || !f.Repair.Polygon()) {
				return nil, problem(422, "NONPOLYGON_REPAIR_UNSUPPORTED", f.ID)
			}
			if f.Repair != nil {
				d.Derivatives = append(d.Derivatives, f.Repair.SHA256)
			}
		}
	}
	return d, nil
}

// WriteImmutable publishes a complete synced artifact via no-clobber link.
// Paths are confined by os.Root; existing decisions, reports and symlinks reject.
func WriteImmutable(root *os.Root, name string, raw []byte) error {
	if len(raw) > ReportLimit {
		return problem(413, "PAYLOAD_TOO_LARGE", "report")
	}
	var nonce [16]byte
	if _, err := rand.Read(nonce[:]); err != nil {
		return problem(503, "ARTIFACT_UNAVAILABLE", "random")
	}
	temp := ".quality-" + hex.EncodeToString(nonce[:]) + ".tmp"
	f, err := root.OpenFile(temp, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	if err != nil {
		return problem(503, "ARTIFACT_UNAVAILABLE", "output")
	}
	defer root.Remove(temp)
	if _, err = f.Write(raw); err == nil {
		err = f.Sync()
	}
	closeErr := f.Close()
	if err != nil || closeErr != nil {
		return problem(503, "ARTIFACT_UNAVAILABLE", "output")
	}
	if err = root.Link(temp, name); err != nil {
		return problem(409, "ARTIFACT_EXISTS_OR_UNAVAILABLE", "output")
	}
	return nil
}
