package buildplan

import (
	"encoding/json"
	"errors"
	"math"
	"reflect"
	"strings"
	"testing"
)

func number(n int64) *int64 { return &n }

func fixture() Plan {
	return Plan{Version: 1, Scope: "full_stack", SourceSHA256: strings.Repeat("a", 64), SourceBytes: 11, ReserveBytes: 10, PreparationTarget: 150, SourceCopyBytes: number(11), PreviousBytes: number(13), Stages: []*Stage{
		{"input_preparation", number(3), number(17)},
		{"basemap", number(5), number(19)},
		{"routing", number(7), number(23)},
		{"search", number(9), number(29)},
		{"canonical", number(11), number(31)},
		{"terrain", number(13), number(2)},
	}}
}

func TestSerialDiskEnvelopeExactBoundaryAndNoLaunch(t *testing.T) {
	// Independently frozen envelope: reserve10 + copy11 + previous13 +
	// retained outputs48 + maximum serial scratch31 =113, not203 with every
	// scratch allocation summed. Existing source11 is not counted again.
	for _, available := range []int64{112, 113, 114, 150} {
		p := fixture()
		got, err := Assess(p, available)
		if err != nil || got.RequiredFreeBytes == nil || *got.RequiredFreeBytes != 113 || got.KnownOutputBytes != 48 || got.KnownPeakScratchBytes != 31 || len(got.Missing) != 0 {
			t.Fatalf("independent envelope: %+v %v", got, err)
		}
		if got.SpaceSufficient == nil || *got.SpaceSufficient != (available >= 113) || got.StorageGap == nil || *got.StorageGap != map[int64]int64{112: 1, 113: 0, 114: 0, 150: 0}[available] || got.PreparationTargetMet != (available >= 150) || got.PreparationTargetGap != 150-available || got.LaunchAuthorized || got.FilesystemSpaceReserved {
			t.Fatal("boundary/target distinction or false launch admission", got)
		}
		p.Stages[0], p.Stages[5] = p.Stages[5], p.Stages[0]
		permuted, err := Assess(p, available)
		if err != nil || !reflect.DeepEqual(got, permuted) {
			t.Fatal("stage order changed serial envelope", err)
		}
	}
}

func TestUnknownComponentsRemainUnknownAndZeroIsExplicit(t *testing.T) {
	p := fixture()
	p.PreviousBytes = nil
	for _, s := range p.Stages {
		s.OutputBytes, s.ScratchBytes = nil, nil
	}
	got, err := Assess(p, math.MaxInt64)
	if err != nil || got.KnownRequirementBytes != 21 || len(got.Missing) != 13 || got.RequiredFreeBytes != nil || got.SpaceSufficient != nil || got.StorageGap != nil || got.LaunchAuthorized {
		t.Fatal("missing measurements became a capacity claim", got, err)
	}
	p.PreviousBytes, p.SourceCopyBytes = number(0), number(0)
	for _, s := range p.Stages {
		s.OutputBytes, s.ScratchBytes = number(0), number(0)
	}
	got, err = Assess(p, 10)
	if err != nil || len(got.Missing) != 0 || got.RequiredFreeBytes == nil || *got.RequiredFreeBytes != 10 || !*got.SpaceSufficient || got.LaunchAuthorized {
		t.Fatal("explicit zero or reserve lost", got, err)
	}
	p.Scope, p.Stages = "basemap", p.Stages[:2]
	if _, err := Assess(p, 10); err != nil {
		t.Fatal("independent basemap scope", err)
	}
}

func TestStrictPlansAndOverflowRefuseWithoutAssessment(t *testing.T) {
	raw, err := json.Marshal(fixture())
	if err != nil {
		t.Fatal(err)
	}
	if _, err := Decode(raw); err != nil {
		t.Fatal(err)
	}
	for name, value := range map[string]string{
		"duplicate":        strings.Replace(string(raw), `"schema_version":1`, `"schema_version":2,"schema_version":1`, 1),
		"nested duplicate": strings.Replace(string(raw), `"name":"basemap"`, `"name":"routing","name":"basemap"`, 1),
		"unknown":          strings.Replace(string(raw), `"schema_version":1`, `"launch_authorized":true,"schema_version":1`, 1),
		"fraction":         strings.Replace(string(raw), `"source_bytes":11`, `"source_bytes":11.5`, 1),
		"negative":         strings.Replace(string(raw), `"output_bytes":3`, `"output_bytes":-1`, 1),
		"null stage":       strings.Replace(string(raw), `{"name":"input_preparation","output_bytes":3,"peak_scratch_bytes":17}`, `null`, 1),
		"duplicate stage":  strings.Replace(string(raw), `"name":"terrain"`, `"name":"basemap"`, 1),
		"uppercase hash":   strings.Replace(string(raw), strings.Repeat("a", 64), strings.Repeat("A", 64), 1),
		"trailing":         string(raw) + " {}",
		"null":             "null",
		"oversized":        string(raw) + strings.Repeat(" ", MaxPlanBytes),
		"utf8":             string(raw[:12]) + string([]byte{0xff}) + string(raw[12:]),
	} {
		t.Run(name, func(t *testing.T) {
			if _, err := Decode([]byte(value)); !errors.Is(err, ErrPlan) {
				t.Fatal("unsafe plan accepted", err)
			}
		})
	}
	for _, mutate := range []func(*Plan){
		func(p *Plan) { p.SourceCopyBytes = number(math.MaxInt64) },
		func(p *Plan) {
			p.Stages[0].OutputBytes = number(math.MaxInt64 - 100)
			p.Stages[4].ScratchBytes = number(100)
		},
	} {
		p := fixture()
		mutate(&p)
		if _, err := Assess(p, math.MaxInt64); !errors.Is(err, ErrOverflow) {
			t.Fatal("overflow became sufficient capacity", err)
		}
	}
	if _, err := Assess(fixture(), -1); !errors.Is(err, ErrPlan) {
		t.Fatal("negative disk observation", err)
	}
}
