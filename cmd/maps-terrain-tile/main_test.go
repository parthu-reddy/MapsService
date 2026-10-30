package main

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"image/png"
	"math"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/terrain"
)

func TestVerifiedRasterCLISealedPNGAndOutputRefusal(t *testing.T) {
	dir, e := filepath.EvalSymlinks(t.TempDir())
	if e != nil {
		t.Fatal(e)
	}
	rasterDir := filepath.Join(dir, "source")
	os.Mkdir(rasterDir, 0700)
	data := make([]byte, 16)
	for i := 0; i < 4; i++ {
		binary.LittleEndian.PutUint32(data[i*4:], math.Float32bits(100))
	}
	h := sha256.Sum256(data)
	m := terrain.RasterManifest{Version: "wgs84-north-first-f32le-v1", SourceSHA: strings.Repeat("a", 64), DataSHA: hex.EncodeToString(h[:]), Rows: 2, Columns: 2, West: 77, North: 13, Step: 1, Metadata: terrain.Metadata{Source: "owned", Date: "2026-10-28", VerticalDatum: "owned", Attribution: "Owned fixture", Model: "synthetic", ResolutionMetres: 30, MaxZoom: 14, Synthetic: true}}
	raw, _ := json.Marshal(m)
	h = sha256.Sum256(raw)
	os.WriteFile(filepath.Join(rasterDir, "raster.f32"), data, 0600)
	os.WriteFile(filepath.Join(rasterDir, "manifest.json"), raw, 0600)
	output := filepath.Join(dir, "tile")
	args := []string{"--raster", rasterDir, "--manifest-sha256", hex.EncodeToString(h[:]), "--output", output, "--kind", "dem", "--z", "12", "--x", "2931", "--y", "1900"}
	var out, logs bytes.Buffer
	if code := run(context.Background(), args, &out, &logs); code != 0 {
		t.Fatal(out.String(), logs.String())
	}
	file, _ := os.Open(filepath.Join(output, "tile.png"))
	defer file.Close()
	img, e := png.Decode(file)
	if e != nil || img.Bounds().Dx() != 256 {
		t.Fatal("PNG", e)
	}
	r, g, b, _ := img.At(128, 128).RGBA()
	if -10000+float64(int(r>>8)*65536+int(g>>8)*256+int(b>>8))/10 != 100 {
		t.Fatal("independent decoded height")
	}
	if !strings.Contains(out.String(), `"activated":false`) || !strings.Contains(logs.String(), `"stage":"complete"`) {
		t.Fatal("missing inactive receipt/correlation")
	}
	out.Reset()
	logs.Reset()
	if run(context.Background(), args, &out, &logs) == 0 || !strings.Contains(logs.String(), "OUTPUT_MUST_BE_NEW") {
		t.Fatal("overwrote existing output")
	}
	if run(context.Background(), []string{"--private-secret"}, &out, &logs) == 0 || strings.Contains(logs.String(), "private-secret") {
		t.Fatal("raw input leaked or invalid accepted")
	}
}
