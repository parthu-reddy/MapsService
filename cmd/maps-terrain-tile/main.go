// maps-terrain-tile creates an inactive terrain engineering tile. It grants no
// source admission and does not mount a public or authenticated HTTP service.
package main

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"flag"
	"io"
	"os"
	"os/signal"
	"path/filepath"
	"syscall"
	"time"

	"mapsservice.local/maps/internal/terrain"
)

func run(ctx context.Context, args []string, out, logs io.Writer) int {
	started := time.Now()
	var id [16]byte
	rand.Read(id[:])
	runID := hex.EncodeToString(id[:])
	stage := "arguments"
	log := func(cause string) {
		_ = json.NewEncoder(logs).Encode(map[string]any{"operation": "terrain_engineering_tile", "stage": stage, "run_id": runID, "elapsed_seconds": time.Since(started).Seconds(), "error_kind": cause})
	}
	fail := func(code string) int {
		log(code)
		_ = json.NewEncoder(out).Encode(map[string]any{"status": "rejected", "run_id": runID, "code": code, "activated": false})
		return 1
	}
	f := flag.NewFlagSet("maps-terrain-tile", flag.ContinueOnError)
	f.SetOutput(io.Discard)
	var directory, expected, output, kind string
	var z, x, y int
	f.StringVar(&directory, "raster", "", "immutable converted point grid directory")
	f.StringVar(&expected, "manifest-sha256", "", "exact manifest SHA256")
	f.StringVar(&output, "output", "", "new inactive output directory")
	f.StringVar(&kind, "kind", "", "dem or hillshade")
	f.IntVar(&z, "z", -1, "XYZ zoom")
	f.IntVar(&x, "x", -1, "XYZ column")
	f.IntVar(&y, "y", -1, "XYZ row")
	if f.Parse(args) != nil || f.NArg() != 0 || directory == "" || output == "" {
		return fail("INVALID_ARGUMENTS")
	}
	stage = "verified_raster"
	directory, e := filepath.Abs(directory)
	if e != nil {
		return fail("INVALID_RASTER")
	}
	canonical, e := filepath.EvalSymlinks(directory)
	if e != nil || canonical != directory {
		return fail("INVALID_RASTER")
	}
	root, e := os.OpenRoot(directory)
	if e != nil {
		return fail("INVALID_RASTER")
	}
	defer root.Close()
	info, e := root.Lstat("manifest.json")
	if e != nil || !info.Mode().IsRegular() || info.Size() < 1 || info.Size() > 65536 {
		return fail("INVALID_MANIFEST")
	}
	file, e := root.Open("manifest.json")
	if e != nil {
		return fail("INVALID_MANIFEST")
	}
	raw, e := io.ReadAll(io.LimitReader(file, 65537))
	file.Close()
	if e != nil || len(raw) > 65536 {
		return fail("INVALID_MANIFEST")
	}
	raster, e := terrain.OpenRaster(ctx, root, raw, expected)
	if e != nil {
		return fail("RASTER_VERIFICATION_FAILED")
	}
	defer raster.Close()
	stage = "render"
	tile, e := terrain.Render(ctx, raster, raster.Metadata().Release, kind, z, x, y)
	if e != nil {
		code := "TERRAIN_UNAVAILABLE"
		if e == terrain.ErrInput {
			code = "INVALID_TERRAIN_REQUEST"
		} else if e == terrain.ErrCancelled {
			code = "TERRAIN_CANCELLED"
		}
		return fail(code)
	}
	stage = "retain_inactive_output"
	output, e = filepath.Abs(output)
	if e != nil {
		return fail("INVALID_OUTPUT")
	}
	parent, e := filepath.EvalSymlinks(filepath.Dir(output))
	if e != nil || parent != filepath.Dir(output) || os.Mkdir(output, 0700) != nil {
		return fail("OUTPUT_MUST_BE_NEW")
	}
	write := func(name string, b []byte) error {
		file, e := os.OpenFile(filepath.Join(output, name), os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
		if e != nil {
			return e
		}
		defer file.Close()
		if _, e = file.Write(b); e != nil {
			return e
		}
		return file.Sync()
	}
	h := sha256.Sum256(tile.PNG)
	receipt := map[string]any{"status": "inactive_engineering_tile", "run_id": runID, "xyz": []int{z, x, y}, "kind": kind, "encoding": tile.Encoding, "encoding_step_m": tile.EncodingStepM, "source_accuracy": tile.SourceAccuracy, "samples": tile.SourceSampleSize, "metadata": tile.Metadata, "png_sha256": hex.EncodeToString(h[:]), "bytes": len(tile.PNG), "source_admitted": false, "activated": false, "production_ready": false}
	b, _ := json.MarshalIndent(receipt, "", "  ")
	if write("tile.png", tile.PNG) != nil || write("receipt.json", append(b, '\n')) != nil {
		return fail("OUTPUT_WRITE_FAILED_RETAINED")
	}
	stage = "complete"
	log("none")
	if json.NewEncoder(out).Encode(receipt) != nil {
		return 1
	}
	return 0
}

func main() {
	ctx, cancel := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer cancel()
	os.Exit(run(ctx, os.Args[1:], os.Stdout, os.Stderr))
}
