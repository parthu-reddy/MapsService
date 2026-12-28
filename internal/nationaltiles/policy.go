// Package nationaltiles owns a separately gated local development basemap job.
// It never weakens regional ingestion limits or publishes/activates a release.
package nationaltiles

import (
	"bytes"
	"encoding/json"
	"errors"
	"io"
	"math"
	"regexp"
	"time"
	"unicode/utf8"
)

const Version = "local-country-basemap-v1"
const Limit = 65536

// maxRejections bounds the ledger of shapes a build left out; a policy names its own, reviewed number.
const maxRejections = 100000

var digestPattern = regexp.MustCompile(`^[a-f0-9]{64}$`)
var geometryReference = regexp.MustCompile(`^osm:(node|way|relation):[1-9][0-9]{0,18}$`)
var ErrPolicy = errors.New("invalid_national_policy")
var ErrApproval = errors.New("national_review_required")

type Policy struct {
	Version        string    `json:"version"`
	SourceSHA      string    `json:"source_sha256"`
	SourceBytes    int64     `json:"source_bytes"`
	WaterSHA       string    `json:"water_sha256"`
	WaterBytes     int64     `json:"water_bytes"`
	ProfileSHA     string    `json:"profile_sha256"`
	Image          string    `json:"engine_image"`
	Bounds         []float64 `json:"bounds"`
	MemoryBytes    int64     `json:"memory_bytes"`
	HeapMiB        int       `json:"heap_mib"`
	CPUs           int       `json:"cpus"`
	DiskBytes      int64     `json:"disk_bytes"`
	MaxFiles       int       `json:"max_files"`
	ArchiveBytes   int64     `json:"archive_bytes"`
	ReserveBytes   int64     `json:"minimum_host_free_bytes"`
	TimeoutSeconds int       `json:"timeout_seconds"`
	MaxZoom        int       `json:"maxzoom"`
	Development    bool      `json:"local_development_only"`
	GeometryPolicy string    `json:"geometry_policy,omitempty"`
	SplitEncode    bool      `json:"split_encode,omitempty"`
	MaxRejected    int       `json:"max_rejected_geometries"`
}

type Approval struct {
	Version       int    `json:"schema_version"`
	PolicySHA     string `json:"policy_sha256"`
	SourceSHA     string `json:"source_sha256"`
	SourceUse     string `json:"source_use"`
	SourceReview  bool   `json:"source_use_reviewed"`
	ResourceGrant bool   `json:"resource_limits_authorized"`
	Reviewer      string `json:"reviewer"`
	ReviewedAt    string `json:"reviewed_at_utc"`
	Production    bool   `json:"production_authorized"`
}

func decode(raw []byte, target any) error {
	if len(raw) == 0 || len(raw) > Limit || !utf8.Valid(raw) {
		return ErrPolicy
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	d.UseNumber()
	var walk func(int) error
	walk = func(depth int) error {
		if depth > 8 {
			return ErrPolicy
		}
		t, e := d.Token()
		if e != nil {
			return ErrPolicy
		}
		if t == nil {
			return ErrPolicy
		}
		if delim, ok := t.(json.Delim); ok {
			if delim != '{' && delim != '[' {
				return ErrPolicy
			}
			seen := map[string]bool{}
			for d.More() {
				if delim == '{' {
					key, e := d.Token()
					s, ok := key.(string)
					if e != nil || !ok || seen[s] {
						return ErrPolicy
					}
					seen[s] = true
				}
				if e := walk(depth + 1); e != nil {
					return e
				}
			}
			_, e = d.Token()
			return e
		}
		return nil
	}
	if walk(0) != nil {
		return ErrPolicy
	}
	if _, e := d.Token(); e != io.EOF {
		return ErrPolicy
	}
	d = json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(target) != nil {
		return ErrPolicy
	}
	return nil
}

func DecodePolicy(raw []byte) (Policy, error) {
	var p Policy
	if decode(raw, &p) != nil || p.Version != Version || !digestPattern.MatchString(p.SourceSHA) || !digestPattern.MatchString(p.ProfileSHA) || p.Image != PlanetilerImage || p.SourceBytes < 1 || p.SourceBytes > 2<<30 || !digestPattern.MatchString(p.WaterSHA) || p.WaterBytes < 1 || p.WaterBytes > 2<<30 || p.MaxRejected < 0 || p.MaxRejected > maxRejections || !p.Development || p.MemoryBytes < 512<<20 || p.MemoryBytes > 4<<30 || p.HeapMiB < 128 || int64(p.HeapMiB)<<20 > p.MemoryBytes-(256<<20) || p.CPUs < 1 || p.CPUs > 2 || p.DiskBytes < 1<<20 || p.DiskBytes > 40<<30 || p.ArchiveBytes < 16 || p.ArchiveBytes > 12<<30 || p.ArchiveBytes > p.DiskBytes || p.MaxFiles < 1 || p.MaxFiles > 100000 || p.ReserveBytes < 8<<30 || p.ReserveBytes > 32<<30 || p.TimeoutSeconds < 1 || p.TimeoutSeconds > 5400 || p.MaxZoom != 14 || len(p.Bounds) != 4 {
		return Policy{}, ErrPolicy
	}
	for _, n := range p.Bounds {
		if math.IsNaN(n) || math.IsInf(n, 0) {
			return Policy{}, ErrPolicy
		}
	}
	if p.GeometryPolicy != "" && p.GeometryPolicy != "reject" && p.GeometryPolicy != "quarantine" {
		return Policy{}, ErrPolicy
	}
	b := p.Bounds
	if b[0] < -180 || b[2] > 180 || b[1] < -85 || b[3] > 85 || b[0] >= b[2] || b[1] >= b[3] || b[2]-b[0] > 40 || b[3]-b[1] > 40 {
		return Policy{}, ErrPolicy
	}
	return p, nil
}

// Approval must be supplied by a reviewed source/operator decision, never
// inferred from free space, a passed fixture, or this package's policy file.
func DecodeApproval(raw []byte, policySHA string, p Policy, now time.Time) (Approval, error) {
	return decodeReview(raw, policySHA, p, now, "inactive_local_basemap_development")
}

func decodeReview(raw []byte, policySHA string, p Policy, now time.Time, use string) (Approval, error) {
	var a Approval
	if decode(raw, &a) != nil || a.Version != 1 || a.PolicySHA != policySHA || !digestPattern.MatchString(policySHA) || a.SourceSHA != p.SourceSHA || a.SourceUse != use || !a.SourceReview || !a.ResourceGrant || a.Production || len(a.Reviewer) < 1 || len(a.Reviewer) > 128 {
		return Approval{}, ErrApproval
	}
	for _, r := range a.Reviewer {
		if r < 32 || r == 127 {
			return Approval{}, ErrApproval
		}
	}
	at, e := time.Parse(time.RFC3339Nano, a.ReviewedAt)
	_, offset := at.Zone()
	if e != nil || offset != 0 || at.After(now.Add(time.Minute)) || now.Sub(at) > 24*time.Hour {
		return Approval{}, ErrApproval
	}
	return a, nil
}
