//go:build integration

package routing

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"encoding/xml"
	"image/color"
	"image/png"
	"io"
	"log/slog"
	"math"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"testing"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/routinganalysis"
	"mapsservice.local/maps/internal/routinggraph"
	"mapsservice.local/maps/internal/terrain"
)

type bridgeGround struct {
	metadata terrain.Metadata
	kind     string
	calls    int
}

func bridgeHash(raw []byte) string                 { v := sha256.Sum256(raw); return hex.EncodeToString(v[:]) }
func (s *bridgeGround) Metadata() terrain.Metadata { return s.metadata }
func (s *bridgeGround) Sample(ctx context.Context, lon, lat float64) (float64, bool, error) {
	s.calls++
	if ctx.Err() != nil {
		return 0, false, ctx.Err()
	}
	column := int(math.Round((lon - 77.81) / .001))
	if s.kind == "void" && column == 4 {
		return 0, false, nil
	}
	if s.kind == "flat" {
		return 0, true, nil
	}
	return float64(column) * 10, true, nil
}

// This assertion family shares the native graph/corpus, HTTPS request recorder
// and database of TestNativeBoundedAnalyses. No second engine/DEM is admitted.
func bridgeElevation(t *testing.T, ctx context.Context, root *os.Root, admin *pgx.Conn, observed []routinggraph.ProfileObservation, profile func(*routinganalysis.Grid, any) json.RawMessage) {
	t.Helper()
	var bridge routinggraph.ProfileObservation
	for _, o := range observed {
		if o.Case == "flyover-through-car" {
			bridge = o
		}
	}
	if !bridge.Passed || bridge.Route == nil || len(bridge.Route.Legs) != 1 || len(bridge.Edges) != 1 {
		t.Fatal("actual native flyover prerequisite")
	}
	shape := bridge.Route.Legs[0].Geometry
	if len(shape) < 2 || math.Abs(shape[0][0]-77.81) > 1e-6 || math.Abs(shape[0][1]-12.953) > 1e-6 || math.Abs(shape[len(shape)-1][0]-77.818) > 1e-6 {
		t.Fatal("source flyover path geometry")
	}
	source, e := root.ReadFile("source.osm")
	if e != nil {
		t.Fatal("retained native source")
	}
	var osm struct {
		Ways []struct {
			ID   string `xml:"id,attr"`
			Tags []struct {
				K string `xml:"k,attr"`
				V string `xml:"v,attr"`
			} `xml:"tag"`
		} `xml:"way"`
	}
	if xml.Unmarshal(source, &osm) != nil {
		t.Fatal("source tag oracle")
	}
	bridgeSource := false
	groundSource := false
	for _, way := range osm.Ways {
		tags := map[string]string{}
		for _, tag := range way.Tags {
			tags[tag.K] = tag.V
		}
		if way.ID == bridge.Edges[0].Way {
			bridgeSource = tags["bridge"] == "yes" && tags["layer"] == "1"
		}
		if tags["layer"] == "0" {
			groundSource = true
		}
	}
	if !bridgeSource || !groundSource {
		t.Fatal("source-separated bridge and ground level")
	}
	// Read-only profile/display work must leave every fixture table byte-identical.
	state := func() map[string]string {
		rows, e := admin.Query(ctx, `SELECT schemaname,tablename FROM pg_tables WHERE schemaname IN('spatial','routing') ORDER BY 1,2`)
		if e != nil {
			t.Fatal("table inventory")
		}
		var names [][2]string
		for rows.Next() {
			var n [2]string
			if rows.Scan(&n[0], &n[1]) != nil {
				t.Fatal("table name")
			}
			names = append(names, n)
		}
		rows.Close()
		if rows.Err() != nil {
			t.Fatal("table inventory read")
		}
		out := map[string]string{}
		for _, n := range names {
			var content string
			if admin.QueryRow(ctx, `SELECT COALESCE(jsonb_agg(to_jsonb(t) ORDER BY to_jsonb(t)::text),'[]'::jsonb)::text FROM `+pgx.Identifier{n[0], n[1]}.Sanitize()+` t`).Scan(&content) != nil {
				t.Fatal("table state")
			}
			out[n[0]+"."+n[1]] = bridgeHash([]byte(content))
		}
		return out
	}
	before := state()
	if len(before) < 50 {
		t.Fatal("incomplete persisted fixture state")
	}
	output := "/results/bridge-elevation"
	if os.MkdirAll(output, 0700) != nil {
		t.Fatal("owned bridge evidence")
	}
	packets := []map[string]any{}
	for _, kind := range []string{"flat", "ramp", "void"} {
		values := make([]*float64, 27)
		for i := range values {
			column := i % 9
			if kind == "void" && column == 4 {
				continue
			}
			v := float64(column) * 10
			if kind == "flat" {
				v = 0
			}
			values[i] = &v
		}
		grid, e := routinganalysis.NewSyntheticGrid(routinganalysis.DEMMetadata{Source: "owned bridge-ground " + kind, Date: "2026-11-01", Resolution: 120, Datum: "owned synthetic zero reference; not surveyed deck", Synthetic: true}, 77.81, 12.952, .001, 3, 9, values)
		if e != nil {
			t.Fatal("declared semantic DEM fixture")
		}
		body := map[string]any{"geometry": shape, "spacing_m": 150, "elevation_unit": "m", "interpolation": "none", "graph_release": bridge.Route.GraphRelease, "dem_release": grid.Metadata().Release}
		metresRaw := profile(grid, body)
		body["elevation_unit"] = "ft"
		feetRaw := profile(grid, body)
		var metres, feet struct {
			Data routinganalysis.ElevationProfile `json:"data"`
		}
		if json.Unmarshal(metresRaw, &metres) != nil || json.Unmarshal(feetRaw, &feet) != nil {
			t.Fatal("actual profile response")
		}
		m, f := metres.Data, feet.Data
		if m.DEM != grid.Metadata() || f.DEM != m.DEM || m.Unit != "m" || f.Unit != "ft" || m.Interpolation != "none" || m.Sampling != "great_circle_chainage_endpoints_nearest_grid_cell" || m.Graph != bridge.Route.GraphRelease || m.Length != f.Length || len(m.Samples) != len(f.Samples) || len(m.Samples) < 5 || !strings.Contains(m.Accuracy, "no survey accuracy or bridge/tunnel road grade") {
			t.Fatal("source/unit/order/accuracy contract")
		}
		known, missing, zero := 0, 0, 0
		for i, sample := range m.Samples {
			if sample.Position != f.Samples[i].Position || sample.Chainage != f.Samples[i].Chainage || i > 0 && sample.Chainage <= m.Samples[i-1].Chainage {
				t.Fatal("sample ordering")
			}
			column := int(math.Round((sample.Position[0] - 77.81) / .001))
			want := float64(column) * 10
			if kind == "flat" {
				want = 0
			}
			if kind == "void" && column == 4 {
				if sample.Elevation != nil || f.Samples[i].Elevation != nil || sample.Status != "no_data" {
					t.Fatal("void invented a height")
				}
				missing++
				continue
			}
			if sample.Elevation == nil || f.Samples[i].Elevation == nil || *sample.Elevation != want || math.Abs(*f.Samples[i].Elevation-want/.3048) > 1e-9 || sample.Status != "sampled_nearest" {
				t.Fatal("independent flat/ramp metre/feet oracle")
			}
			if *sample.Elevation == 0 {
				zero++
			}
			if *sample.Elevation == 150 {
				t.Fatal("invented bridge-deck fixture height")
			}
			known++
		}
		if known == 0 || zero == 0 || kind == "void" && (missing == 0 || m.Ascent != nil || m.Descent != nil) {
			t.Fatal("mixed known/zero/void coverage")
		}
		if m.Samples[0].Position != routinganalysis.Position(shape[0]) || m.Samples[len(m.Samples)-1].Position != routinganalysis.Position(shape[len(shape)-1]) {
			t.Fatal("path endpoint alignment")
		}
		meta := grid.Metadata()
		src := &bridgeGround{metadata: terrain.Metadata{Release: meta.Release, Source: meta.Source, Date: meta.Date, VerticalDatum: meta.Datum, Attribution: "Owned analytic grid; not an actual DEM or surveyed road height", Model: "synthetic", ResolutionMetres: meta.Resolution, MaxZoom: 14, Synthetic: true}, kind: kind}
		logs := new(bytes.Buffer)
		h, e := terrain.NewHTTP(src, terrain.HTTPConfig{PublicURL: "https://terrain.fixture.invalid/api/v1/terrain/", Bounds: [4]float64{77.7, 12.8, 77.95, 13.2}, MinZoom: 12, Check: func(context.Context) error { return nil }, Logger: slog.New(slog.NewJSONHandler(logs, nil))})
		if e != nil {
			t.Fatal("owned terrain composition")
		}
		server := httptest.NewTLSServer(h)
		get := func(path string) (int, []byte) {
			t.Helper()
			r, e := server.Client().Get(server.URL + path)
			if e != nil {
				t.Fatal("terrain HTTP")
			}
			defer r.Body.Close()
			data, e := io.ReadAll(io.LimitReader(r.Body, 2<<20))
			if e != nil || r.Header.Get("Cache-Control") != "no-store" || r.Header.Get("X-Request-ID") == "" {
				t.Fatal("terrain response/telemetry")
			}
			return r.StatusCode, data
		}
		status, capsRaw := get("/api/v1/terrain/capabilities.json")
		var caps terrain.Capabilities
		if status != 200 || json.Unmarshal(capsRaw, &caps) != nil || caps.Metadata != src.metadata || caps.SourceAccuracy != "unverified" {
			t.Fatal("terrain provenance differs from profile")
		}
		x := int(math.Floor((77.814 + 180) / 360 * 16384))
		lat := 12.953 * math.Pi / 180
		y := int(math.Floor((1 - math.Asinh(math.Tan(lat))/math.Pi) / 2 * 16384))
		path := "/api/v1/terrain/" + strings.TrimPrefix(meta.Release, "sha256:") + "/dem/14/" + strconv.Itoa(x) + "/" + strconv.Itoa(y) + ".png"
		status, tile := get(path)
		if kind == "void" {
			if status != 503 || bytes.Contains(tile, []byte("PNG")) || !bytes.Contains(tile, []byte("TERRAIN_UNAVAILABLE")) {
				t.Fatal("partial terrain void became zero/PNG")
			}
		} else {
			image, e := png.Decode(bytes.NewReader(tile))
			if e != nil || status != 200 {
				t.Fatal("real terrain display PNG")
			}
			for _, pixel := range [][2]int{{32, 32}, {127, 127}, {223, 223}} {
				lon := (float64(x*256+pixel[0])+.5)/(256*16384)*360 - 180
				want := 0.0
				if kind == "ramp" {
					want = math.Round((lon-77.81)/.001) * 10
				}
				c := color.NRGBAModel.Convert(image.At(pixel[0], pixel[1])).(color.NRGBA)
				actual := -10000 + float64(int(c.R)*65536+int(c.G)*256+int(c.B))/10
				if c.A != 255 || math.Abs(actual-want) > .050001 {
					t.Fatal("independent terrain encoded-pixel oracle")
				}
			}
			if os.WriteFile(filepath.Join(output, kind+".png"), tile, 0600) != nil {
				t.Fatal("retained terrain PNG")
			}
		}
		server.Close()
		if strings.Contains(logs.String(), "77.81") || strings.Contains(logs.String(), "terrain.fixture.invalid") {
			t.Fatal("sensitive location entered terrain telemetry")
		}
		packets = append(packets, map[string]any{"kind": kind, "metres": json.RawMessage(metresRaw), "feet": json.RawMessage(feetRaw), "terrain_capabilities": json.RawMessage(capsRaw), "terrain_status": status, "terrain_response_sha256": bridgeHash(tile), "source_calls": src.calls, "known_samples": known, "valid_zero_samples": zero, "missing_samples": missing, "terrain_logs": logs.String()})
	}
	after := state()
	b, _ := json.Marshal(before)
	a, _ := json.Marshal(after)
	if !bytes.Equal(a, b) {
		t.Fatal("read-only terrain/profile work changed persisted state")
	}
	proof, _ := json.MarshalIndent(map[string]any{"native_bridge": bridge, "source_bridge_yes_layer_1": bridgeSource, "source_separate_ground_layer_0": groundSource, "declared_bridge_deck_positive_control_m": 150, "deck_height_sent_to_api": false, "variants": packets, "before_tables_sha256": before, "after_tables_sha256": after, "scope": "Native engine-computed bridge route over independently authored ground; flat/ramp/void synthetic source with exact source/datum/version, actual HTTPS profiles and Go terrain PNG/refusal. Valid zero is distinct from no-data. No surveyed deck elevation, slope/safety, actual DEM/source admission, Java or production claim."}, "", "  ")
	if os.WriteFile(filepath.Join(output, "report.json"), proof, 0600) != nil {
		t.Fatal("bridge/profile/display proof")
	}
}
