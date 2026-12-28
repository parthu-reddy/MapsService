package catalogue

import (
	"context"
	"encoding/json"
	"os"
	"path/filepath"

	"mapsservice.local/maps/internal/enginejobs"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/digest"
)

// EnginePlan is installed by the trusted host for one candidate and exact
// prepared input. Paths never come from a catalogue bundle or public request.
// SourceID/SourceRelease bind the bundle's source to the independently verified
// projection manifest/source hashes. It remains an inactive build operation.
type EnginePlan struct {
	Config                                                              enginejobs.Config
	BundleSHA256, SourceID, SourceRelease, PreparedSHA256, SourceSHA256 string
}

func (p EnginePlan) SHA256() (string, error) {
	if !hashPattern.MatchString(p.BundleSHA256) || !hashPattern.MatchString(p.PreparedSHA256) || !hashPattern.MatchString(p.SourceSHA256) || !token.MatchString(p.SourceID) || !token.MatchString(p.SourceRelease) || p.Config.PauseAfterBuild {
		return "", ErrInput
	}
	if _, e := enginejobs.LoadPolicy(p.Config.Policy); e != nil {
		return "", e
	}
	paths := []string{p.Config.Prepared, p.Config.Output, p.Config.EngineRoot, p.Config.RuntimeRoot}
	for _, path := range paths {
		if path != "" && (!filepath.IsAbs(path) || filepath.Clean(path) != path) {
			return "", ErrInput
		}
	}
	raw, _ := json.Marshal([]any{"catalogue-native-plan-v1", p.BundleSHA256, p.SourceID, p.SourceRelease, p.PreparedSHA256, p.SourceSHA256, p.Config.Release, paths, digest.Hex(p.Config.Policy)})
	return digest.Hex(raw), nil
}

// Executor uses the existing native runner, including its exact binary/recipe,
// source/output seals, bounded recovery and immutable completed retry checks.
func (p EnginePlan) Execute(ctx context.Context, j Job, v Preview) (WorkOutput, error) {
	plan, e := p.SHA256()
	if e != nil {
		return WorkOutput{}, e
	}
	if j.Kind != "build" || v.SHA256 != p.BundleSHA256 {
		return WorkOutput{}, ErrGate
	}
	found := false
	for _, source := range v.Bundle.Sources {
		if source.ID == p.SourceID && source.Release == p.SourceRelease {
			found = true
		}
	}
	if !found {
		return WorkOutput{}, ErrGate
	}
	root, e := os.OpenRoot(p.Config.Prepared)
	if e != nil {
		return WorkOutput{}, e
	}
	defer root.Close()
	input, e := ingestion.OpenRegionalBuildInput(ctx, root)
	if e != nil {
		return WorkOutput{}, e
	}
	input.File.Close()
	if input.Release != p.Config.Release || input.ManifestSHA != p.PreparedSHA256 || input.SourceSHA != p.SourceSHA256 {
		return WorkOutput{}, ErrGate
	}
	c := p.Config
	output, e := os.OpenRoot(c.Output)
	if e != nil {
		return WorkOutput{}, e
	}
	info, statErr := output.Lstat(c.Release)
	output.Close()
	if statErr != nil && !os.IsNotExist(statErr) {
		return WorkOutput{}, statErr
	}
	if statErr == nil && (!info.IsDir() || info.Mode()&os.ModeSymlink != 0) {
		return WorkOutput{}, ErrGate
	}
	c.Resume = statErr == nil
	result, e := enginejobs.Run(ctx, c)
	if e != nil {
		return WorkOutput{}, e
	}
	if result.Status != "built" || result.Release != c.Release || result.ProductionAdmitted || !hashPattern.MatchString(result.ManifestSHA) {
		return WorkOutput{}, ErrGate
	}
	raw, _ := json.Marshal([]any{"catalogue-native-output-v1", plan, j.ID, j.Generation, v.SHA256, result})
	return WorkOutput{PlanSHA256: plan, EvidenceSHA256: digest.Hex(raw)}, nil
}
