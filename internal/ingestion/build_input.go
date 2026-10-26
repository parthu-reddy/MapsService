package ingestion

import (
	"context"
	"os"
)

// RegionalBuildInput is a read-only, reference-complete engineering input. It
// conveys no source admission or engine compatibility. Close File after use and
// reopen this closure before accepting a completed build.
type RegionalBuildInput struct {
	File                            *os.File
	Release, ManifestSHA, SourceSHA string
	Bytes, Elements                 int64
}

func OpenRegionalBuildInput(ctx context.Context, root *os.Root) (*RegionalBuildInput, error) {
	p, _, pin, _, err := verifyProjectionInput(ctx, root)
	if err != nil {
		return nil, err
	}
	f, err := regularStreamFile(root, "source.osm.pbf", os.O_RDONLY)
	if err != nil {
		return nil, err
	}
	info, err := f.Stat()
	if err != nil {
		f.Close()
		return nil, err
	}
	return &RegionalBuildInput{f, p.Release, pin, p.Artifacts["source.osm.pbf"], info.Size(), p.Elements}, nil
}
