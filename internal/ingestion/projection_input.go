package ingestion

import (
	"context"
	"encoding/json"
	"io"
	"mapsservice.local/maps/internal/platform/digest"
	"os"
)

// RegionalProjection is an inactive, integrity-checked projection. Callers own
// File and must recheck the closure before committing completion.
type RegionalProjection struct {
	File            *os.File
	Manifest        []byte
	SHA, FeatureSHA string
	Features, Bytes int64
	Budget          RegionalBudget
}

// OpenRegionalProjection opens all inputs read-only. The exact prepared source,
// config, indices and projection outputs are checked without loading the extract.
func OpenRegionalProjection(ctx context.Context, prepared, projected *os.Root, release string) (*RegionalProjection, error) {
	p, b, pin, disk, err := verifyProjectionInput(ctx, prepared)
	if err != nil {
		return nil, err
	}
	raw, err := projectionRead(projected, "projection.json")
	if err != nil {
		return nil, err
	}
	var m struct {
		Schema         int                   `json:"schema_version"`
		Version        string                `json:"projection_version"`
		Release        string                `json:"release_id"`
		Prepared       string                `json:"prepared_manifest_sha256"`
		SourceManifest string                `json:"source_manifest_sha256"`
		Source         string                `json:"source_sha256"`
		Config         string                `json:"config_sha256"`
		Budget         string                `json:"budget_sha256"`
		Nodes          int64                 `json:"nodes"`
		Features       int64                 `json:"features"`
		Order          string                `json:"feature_order"`
		Admitted       bool                  `json:"production_admitted"`
		Staged         bool                  `json:"database_staged"`
		Policy         string                `json:"geometry_policy"`
		Artifacts      map[string]streamFile `json:"artifacts"`
	}
	if strict(raw) != nil || json.Unmarshal(raw, &m) != nil || !ReleaseID.MatchString(release) || m.Schema != 1 || m.Version != PBFProjectionVersion || m.Release != release || p.Release != release || m.Prepared != pin || m.SourceManifest != p.ManifestSHA || m.Source != p.Artifacts["source.osm.pbf"] || m.Budget != p.BudgetSHA || m.Features < 0 || m.Features > p.Elements || m.Nodes*8 != int64Size(prepared, "node.ids") || m.Order != "entity_type_then_numeric_id" || m.Policy != OSMTransformVersion || m.Admitted || m.Staged || len(m.Artifacts) != 2 {
		return nil, issue(409, "PROJECTION_MISMATCH", "input")
	}
	config, err := projectionRead(projected, "config.json")
	if err != nil {
		return nil, err
	}
	if _, err = loadOSMConfig(config); err != nil {
		return nil, err
	}
	if digest.Hex(config) != m.Config {
		return nil, issue(409, "PROJECTION_MISMATCH", "config")
	}
	for _, name := range projectionNames {
		want, ok := m.Artifacts[name]
		if !ok || want.Bytes < 0 || want.Bytes > b.DiskBytes || !checksum.MatchString(want.SHA) {
			return nil, issue(409, "PROJECTION_MISMATCH", "artifact")
		}
		f, e := regularStreamFile(projected, name, os.O_RDONLY)
		if e != nil {
			return nil, e
		}
		n, h, e := streamCopy(ctx, io.Discard, f, b.DiskBytes)
		f.Close()
		if e != nil {
			return nil, e
		}
		if n != want.Bytes || h != want.SHA {
			return nil, issue(409, "PROJECTION_MISMATCH", "artifact")
		}
		disk += n
	}
	if disk > b.DiskBytes {
		return nil, issue(413, "REGIONAL_BUDGET_EXCEEDED", "disk_bytes")
	}
	if m.Artifacts["node-coordinates.bin"].Bytes != m.Nodes*24 {
		return nil, issue(409, "PROJECTION_MISMATCH", "nodes")
	}
	f, err := regularStreamFile(projected, "features.ndjson", os.O_RDONLY)
	if err != nil {
		return nil, err
	}
	return &RegionalProjection{f, raw, digest.Hex(raw), m.Artifacts["features.ndjson"].SHA, m.Features, m.Artifacts["features.ndjson"].Bytes, b}, nil
}
