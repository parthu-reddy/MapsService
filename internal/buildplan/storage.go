// Package buildplan evaluates explicit storage estimates without importing data,
// allocating storage, admitting sources, or authorizing a build.
package buildplan

import (
	"bytes"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"math"
	"unicode/utf8"
)

const MaxPlanBytes = 65536

var ErrPlan = errors.New("invalid_storage_plan")
var ErrOverflow = errors.New("storage_arithmetic_overflow")

type Stage struct {
	Name         string `json:"name"`
	OutputBytes  *int64 `json:"output_bytes"`
	ScratchBytes *int64 `json:"peak_scratch_bytes"`
}

type Plan struct {
	Version           int      `json:"schema_version"`
	Scope             string   `json:"scope"`
	SourceSHA256      string   `json:"source_sha256"`
	SourceBytes       int64    `json:"source_bytes"`
	ReserveBytes      int64    `json:"system_reserve_bytes"`
	PreparationTarget int64    `json:"proposed_preparation_target_bytes"`
	SourceCopyBytes   *int64   `json:"additional_source_copy_bytes"`
	PreviousBytes     *int64   `json:"retained_previous_bytes"`
	Stages            []*Stage `json:"stages"`
}

// Null means unmeasured, including when the observed disk would fit the known
// components. A planning success can never authorize launching a worker.
type Assessment struct {
	Scope                   string   `json:"scope"`
	AvailableBytes          int64    `json:"observed_available_bytes"`
	PreparationTarget       int64    `json:"proposed_preparation_target_bytes"`
	PreparationTargetMet    bool     `json:"preparation_target_met"`
	PreparationTargetGap    int64    `json:"additional_bytes_to_preparation_target"`
	Missing                 []string `json:"unmeasured_components"`
	KnownOutputBytes        int64    `json:"known_retained_output_bytes"`
	KnownPeakScratchBytes   int64    `json:"known_peak_scratch_bytes"`
	KnownRequirementBytes   int64    `json:"known_requirement_lower_bound_bytes"`
	RequiredFreeBytes       *int64   `json:"estimated_required_free_bytes"`
	SpaceSufficient         *bool    `json:"estimated_space_sufficient"`
	StorageGap              *int64   `json:"additional_bytes_to_estimated_requirement"`
	LaunchAuthorized        bool     `json:"launch_authorized"`
	FilesystemSpaceReserved bool     `json:"filesystem_space_reserved"`
	ResourceScope           string   `json:"resource_scope"`
}

func Decode(raw []byte) (Plan, error) {
	var p Plan
	if len(raw) == 0 || len(raw) > MaxPlanBytes || !utf8.Valid(raw) || uniqueJSON(raw) != nil {
		return p, ErrPlan
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(&p) != nil || p.validate() != nil {
		return Plan{}, ErrPlan
	}
	return p, nil
}

func (p Plan) validate() error {
	digest, err := hex.DecodeString(p.SourceSHA256)
	if err != nil || len(digest) != 32 || hex.EncodeToString(digest) != p.SourceSHA256 || p.Version != 1 || p.SourceBytes <= 0 || p.ReserveBytes <= 0 || p.PreparationTarget < p.ReserveBytes {
		return ErrPlan
	}
	required := []string{"input_preparation", "basemap"}
	if p.Scope == "full_stack" {
		required = append(required, "routing", "search", "canonical", "terrain")
	} else if p.Scope != "basemap" {
		return ErrPlan
	}
	if len(p.Stages) != len(required) {
		return ErrPlan
	}
	seen := map[string]bool{}
	for _, stage := range p.Stages {
		if stage == nil || seen[stage.Name] {
			return ErrPlan
		}
		seen[stage.Name] = true
		for _, n := range []*int64{stage.OutputBytes, stage.ScratchBytes} {
			if n != nil && *n < 0 {
				return ErrPlan
			}
		}
	}
	for _, name := range required {
		if !seen[name] {
			return ErrPlan
		}
	}
	for _, n := range []*int64{p.SourceCopyBytes, p.PreviousBytes} {
		if n != nil && *n < 0 {
			return ErrPlan
		}
	}
	return nil
}

// Assess uses a conservative serial-build envelope: all retained stage outputs,
// one maximum scratch allocation, additional source copies, previous releases and
// system reserve. Existing uploaded bytes are already reflected in available.
// Estimates do not establish actual workload capacity, quotas or admission.
func Assess(p Plan, available int64) (Assessment, error) {
	if p.validate() != nil || available < 0 {
		return Assessment{}, ErrPlan
	}
	a := Assessment{Scope: p.Scope, AvailableBytes: available, PreparationTarget: p.PreparationTarget, PreparationTargetMet: available >= p.PreparationTarget, Missing: []string{}, ResourceScope: "observed_filesystem_bytes_only_not_host_docker_quota_memory_or_build_admission"}
	if !a.PreparationTargetMet {
		a.PreparationTargetGap = p.PreparationTarget - available
	}
	total := p.ReserveBytes
	add := func(n int64) error {
		if n > math.MaxInt64-total {
			return ErrOverflow
		}
		total += n
		return nil
	}
	for _, value := range []struct {
		name string
		n    *int64
	}{{"additional_source_copy_bytes", p.SourceCopyBytes}, {"retained_previous_bytes", p.PreviousBytes}} {
		if value.n == nil {
			a.Missing = append(a.Missing, value.name)
		} else if err := add(*value.n); err != nil {
			return Assessment{}, err
		}
	}
	for _, stage := range p.Stages {
		if stage.OutputBytes == nil {
			a.Missing = append(a.Missing, stage.Name+".output_bytes")
		} else {
			if err := add(*stage.OutputBytes); err != nil {
				return Assessment{}, err
			}
			a.KnownOutputBytes += *stage.OutputBytes // Checked by the larger total.
		}
		if stage.ScratchBytes == nil {
			a.Missing = append(a.Missing, stage.Name+".peak_scratch_bytes")
		} else if *stage.ScratchBytes > a.KnownPeakScratchBytes {
			a.KnownPeakScratchBytes = *stage.ScratchBytes
		}
	}
	if err := add(a.KnownPeakScratchBytes); err != nil {
		return Assessment{}, err
	}
	a.KnownRequirementBytes = total
	if len(a.Missing) == 0 {
		a.RequiredFreeBytes = &total
		sufficient := available >= total
		a.SpaceSufficient = &sufficient
		gap := int64(0)
		if !sufficient {
			gap = total - available
		}
		a.StorageGap = &gap
	}
	return a, nil
}

// Refuse duplicate keys before typed decoding, including nested stage objects.
func uniqueJSON(raw []byte) error {
	d := json.NewDecoder(bytes.NewReader(raw))
	d.UseNumber()
	var value func(int) error
	value = func(depth int) error {
		if depth > 8 {
			return ErrPlan
		}
		t, err := d.Token()
		if err != nil {
			return ErrPlan
		}
		delim, ok := t.(json.Delim)
		if !ok {
			return nil
		}
		seen := map[string]bool{}
		if delim != '{' && delim != '[' {
			return ErrPlan
		}
		for d.More() {
			if delim == '{' {
				t, e := d.Token()
				key, ok := t.(string)
				if e != nil || !ok || seen[key] {
					return ErrPlan
				}
				seen[key] = true
			}
			if err := value(depth + 1); err != nil {
				return err
			}
		}
		_, err = d.Token()
		return err
	}
	if err := value(0); err != nil {
		return err
	}
	if _, err := d.Token(); err != io.EOF {
		return ErrPlan
	}
	return nil
}
