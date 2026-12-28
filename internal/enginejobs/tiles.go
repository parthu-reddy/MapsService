package enginejobs

import (
	"context"
	"encoding/json"
	"io"
	"os"
	"path/filepath"
	"strconv"
	"strings"

	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/digest"
)

func tileResources(ctx context.Context, path string, p Policy) error {
	r, e := os.OpenRoot(path)
	if e != nil {
		return fault("ENGINE_IDENTITY_MISMATCH")
	}
	defer r.Close()
	for _, n := range []string{"MapsProfile.java", "schema.v1.json", "jib-classpath-file"} {
		if ctx.Err() != nil {
			return ctx.Err()
		}
		raw, e := readRegular(r, n, ingestion.ManifestLimit)
		if e != nil || digest.Hex(raw) != p.Tile.Resources[n] {
			return fault("ENGINE_IDENTITY_MISMATCH")
		}
	}
	return nil
}

func syntheticTileSource(r *os.Root) error {
	raw, e := readRegular(r, "source-manifest.json", ingestion.ManifestLimit)
	var m ingestion.Manifest
	if e != nil || json.Unmarshal(raw, &m) != nil || !m.Synthetic {
		return fault("SOURCE_NOT_ADMITTED")
	}
	return nil
}

func tileArgs(p Policy, dir, input, resources string) []string {
	b := make([]string, 4)
	for i, n := range p.Tile.Bounds {
		b[i] = strconv.FormatFloat(n, 'g', -1, 64)
	}
	return []string{"-Xmx768m", "-Duser.timezone=UTC", "-cp", "@" + filepath.Join(resources, "jib-classpath-file"), filepath.Join(resources, "MapsProfile.java"),
		"--osm-path=" + filepath.Join(input, "source.osm.pbf"), "--output=" + filepath.Join(dir, "basemap.mbtiles"),
		"--tmpdir=" + filepath.Join(dir, "scratch"), "--bounds=" + strings.Join(b, ","),
		"--minzoom=0", "--maxzoom=14", "--threads=1", "--mmap-temp=false", "--download=false", "--fetch-wikidata=false"}
}

func buildTiles(ctx context.Context, root *os.Root, p Policy, dir, input, resources, java string, guard *os.File, started func()) error {
	if e := native(ctx, root, p, dir, java, tileArgs(p, dir, input, resources), io.Discard, guard, started); e != nil {
		return e
	}
	// A successful process and SQLite header establish a sealed native output,
	// not cartographic QA or publication admission. The native inventory decodes
	// every tile independently through the existing basemap verifier.
	f, e := root.Open(filepath.Join(filepath.Base(dir), "basemap.mbtiles"))
	if e != nil {
		return fault("ENGINE_OUTPUT_EMPTY")
	}
	defer f.Close()
	var header [16]byte
	if _, e = io.ReadFull(f, header[:]); e != nil || string(header[:]) != "SQLite format 3\x00" {
		return fault("ENGINE_OUTPUT_CORRUPT")
	}
	return nil
}

func verifyOutput(p Policy, files map[string]File) error {
	if p.Version == SearchVersion {
		if files["index.dump"].Bytes < 5 || files["native-proof.json"].Bytes == 0 {
			return fault("ENGINE_OUTPUT_EMPTY")
		}
		if files["index.dump"].Bytes > 256<<20 {
			return fault("JOB_DISK_QUOTA")
		}
		return nil
	}
	if p.Version == TileVersion {
		f := files["basemap.mbtiles"]
		if f.Bytes < 16 {
			return fault("ENGINE_OUTPUT_EMPTY")
		}
		if f.Bytes > 8<<20 {
			return fault("JOB_DISK_QUOTA")
		}
		return nil
	}
	for n, f := range files {
		if strings.HasPrefix(n, "tiles/") && strings.HasSuffix(n, ".gph") && f.Bytes > 0 {
			return nil
		}
	}
	return fault("ENGINE_OUTPUT_EMPTY")
}
