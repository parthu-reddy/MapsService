//go:build integration

package nationaltiles

import (
	"archive/zip"
	"bytes"
	"context"
	"encoding/binary"
	"encoding/json"
	"math"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"google.golang.org/protobuf/proto"
	pb "mapsservice.local/maps/internal/nativeosm/pb"
	"mapsservice.local/maps/internal/platform/digest"
)

func nativePBF(t *testing.T, invalid, relation bool, boundary ...string) []byte {
	t.Helper()
	frame := func(kind string, message proto.Message) []byte {
		raw, e := proto.Marshal(message)
		if e != nil {
			t.Fatal(e)
		}
		blob, _ := proto.Marshal(&pb.Blob{Data: &pb.Blob_Raw{Raw: raw}})
		header, _ := proto.Marshal(&pb.BlobHeader{Type: proto.String(kind), Datasize: proto.Int32(int32(len(blob)))})
		prefix := make([]byte, 4)
		binary.BigEndian.PutUint32(prefix, uint32(len(header)))
		return append(append(prefix, header...), blob...)
	}
	header := frame("OSMHeader", &pb.HeaderBlock{RequiredFeatures: []string{"OsmSchema-V0.6"}})
	block := &pb.PrimitiveBlock{Stringtable: &pb.StringTable{S: []string{"", "highway", "primary", "name", "Independent owned road", "amenity", "cafe", "Owned cafe"}}, Primitivegroup: []*pb.PrimitiveGroup{{Nodes: []*pb.Node{
		{Id: proto.Int64(1), Lat: proto.Int64(129700000), Lon: proto.Int64(776000000), Keys: []uint32{5, 3}, Vals: []uint32{6, 7}},
		{Id: proto.Int64(2), Lat: proto.Int64(129710000), Lon: proto.Int64(776020000)},
	}, Ways: []*pb.Way{{Id: proto.Int64(9001), Keys: []uint32{1, 3}, Vals: []uint32{2, 4}, Refs: []int64{1, 1}}}}}}
	if invalid {
		block.Stringtable.S = append(block.Stringtable.S, "building", "yes")
		block.Primitivegroup[0].Nodes = append(block.Primitivegroup[0].Nodes,
			&pb.Node{Id: proto.Int64(3), Lat: proto.Int64(129700000), Lon: proto.Int64(776010000)},
			&pb.Node{Id: proto.Int64(4), Lat: proto.Int64(129710000), Lon: proto.Int64(776020000)},
			&pb.Node{Id: proto.Int64(5), Lat: proto.Int64(129710000), Lon: proto.Int64(776010000)},
			&pb.Node{Id: proto.Int64(6), Lat: proto.Int64(129700000), Lon: proto.Int64(776020000)})
		block.Primitivegroup[0].Ways = append(block.Primitivegroup[0].Ways, &pb.Way{Id: proto.Int64(9002), Keys: []uint32{8}, Vals: []uint32{9}, Refs: []int64{3, 1, 1, 1, -3}})
	}
	if relation {
		block.Stringtable.S = append(block.Stringtable.S, "type", "multipolygon", "building", "yes", "outer")
		block.Primitivegroup[0].Ways = append(block.Primitivegroup[0].Ways, &pb.Way{Id: proto.Int64(9002), Refs: []int64{1, 1}})
		block.Primitivegroup[0].Relations = []*pb.Relation{{Id: proto.Int64(30001), Keys: []uint32{8, 10}, Vals: []uint32{9, 11}, RolesSid: []int32{12}, Memids: []int64{9002}, Types: []pb.Relation_MemberType{pb.Relation_WAY}}}
	}
	if len(boundary) > 0 {
		add := func(value string) uint32 {
			index := uint32(len(block.Stringtable.S))
			block.Stringtable.S = append(block.Stringtable.S, value)
			return index
		}
		keys := []uint32{add("boundary"), add("admin_level"), add("name")}
		values := []uint32{add("administrative"), add("8"), add("Synthetic boundary regression")}
		if relation {
			r := block.Primitivegroup[0].Relations[0]
			switch boundary[0] {
			case "disputed":
				values[1] = add("2")
				w := block.Primitivegroup[0].Ways[1]
				w.Keys, w.Vals = append(w.Keys, add("disputed")), append(w.Vals, 11) // "yes"
			case "tagged":
				values[1] = add("2")
				w := block.Primitivegroup[0].Ways[1]
				w.Keys, w.Vals = append(w.Keys, keys[0]), append(w.Vals, add("disputed"))
			case "foreign":
				values[1] = add("4")
				keys, values = append(keys, add("ISO3166-2")), append(values, add("PK-JK"))
			}
			r.Keys, r.Vals = append(r.Keys, keys...), append(r.Vals, values...)
			// As in a real extract: one line of the outline (way 9999) is not in the file.
			r.RolesSid, r.Memids, r.Types = append(r.RolesSid, 12), append(r.Memids, 997), append(r.Types, pb.Relation_WAY)
		} else {
			w := block.Primitivegroup[0].Ways[1]
			if boundary[0] == "only" {
				w.Keys, w.Vals = nil, nil
			}
			w.Keys, w.Vals = append(w.Keys, keys...), append(w.Vals, values...)
		}
	}
	return append(header, frame("OSMData", block)...)
}

// waterZip is a shapefile of two sea pieces that overlap, as the real file's pieces do.
func waterZip(t *testing.T) []byte {
	t.Helper()
	mercator := func(lon, lat float64) (float64, float64) {
		return lon * 20037508.342789244 / 180, math.Log(math.Tan((90+lat)*math.Pi/360)) * 6378137
	}
	header := func(words int32, box [4]float64) *bytes.Buffer {
		b := &bytes.Buffer{}
		binary.Write(b, binary.BigEndian, []int32{9994, 0, 0, 0, 0, 0, words})
		binary.Write(b, binary.LittleEndian, []int32{1000, 5})
		binary.Write(b, binary.LittleEndian, box)
		binary.Write(b, binary.LittleEndian, [4]float64{})
		return b
	}
	var records, index bytes.Buffer
	west, south := mercator(77.605, 12.965)
	east, north := mercator(77.609, 12.975)
	for i, lon := range [][2]float64{{77.605, 77.6072}, {77.607, 77.609}} {
		x0, y0 := mercator(lon[0], 12.965)
		x1, y1 := mercator(lon[1], 12.975)
		shape := &bytes.Buffer{}
		binary.Write(shape, binary.LittleEndian, int32(5))
		binary.Write(shape, binary.LittleEndian, []float64{x0, y0, x1, y1})
		binary.Write(shape, binary.LittleEndian, []int32{1, 5, 0})
		binary.Write(shape, binary.LittleEndian, []float64{x0, y0, x0, y1, x1, y1, x1, y0, x0, y0})
		at := []int32{int32(50 + records.Len()/2), int32(shape.Len() / 2)}
		binary.Write(&index, binary.BigEndian, at)
		binary.Write(&records, binary.BigEndian, []int32{int32(i + 1), at[1]})
		records.Write(shape.Bytes())
	}
	box := [4]float64{west, south, east, north}
	var out bytes.Buffer
	z := zip.NewWriter(&out)
	for name, body := range map[string]*bytes.Buffer{"water/water_polygons.shp": &records, "water/water_polygons.shx": &index} {
		w, e := z.Create(name)
		if e != nil {
			t.Fatal(e)
		}
		w.Write(header(int32(50+body.Len()/2), box).Bytes())
		w.Write(body.Bytes())
	}
	if e := z.Close(); e != nil {
		t.Fatal(e)
	}
	return out.Bytes()
}

func TestNativeLocalCountryRecipeAndOwnedCleanup(t *testing.T) {
	base := os.Getenv("MAPS_NATIONAL_NATIVE_OUTPUT")
	if base == "" {
		t.Skip("explicit isolated native output required")
	}
	base, e := filepath.EvalSymlinks(base)
	if e != nil {
		t.Fatal(e)
	}
	profile, e := filepath.Abs("../../pipelines/national-basemap/NationalMapsProfile.java")
	if e != nil {
		t.Fatal(e)
	}
	profileRaw, e := os.ReadFile(profile)
	if e != nil {
		t.Fatal(e)
	}
	for _, variant := range []string{"success", "cancel", "quota", "reject_geometry", "quarantine_geometry", "reject_relation", "quarantine_relation", "split_success", "split_quarantine_relation", "boundary_only", "reject_boundary_building", "quarantine_boundary_building", "quarantine_boundary_relation", "quarantine_disputed_boundary_relation", "quarantine_disputed_tagged_boundary_relation", "quarantine_foreign_boundary_relation", "split_quarantine_boundary_building"} {
		t.Run(variant, func(t *testing.T) {
			source := filepath.Join(base, "owned-"+variant+".osm.pbf")
			invalid := variant == "reject_geometry" || variant == "quarantine_geometry" || strings.Contains(variant, "boundary_building") || variant == "boundary_only"
			var boundary []string
			if strings.Contains(variant, "boundary") {
				boundary = []string{"mixed"}
				if variant == "boundary_only" {
					boundary[0] = "only"
				}
				for _, kind := range []string{"disputed", "tagged", "foreign"} {
					if strings.Contains(variant, kind) {
						boundary[0] = kind
					}
				}
			}
			raw := nativePBF(t, invalid, strings.Contains(variant, "relation"), boundary...)
			if e := os.WriteFile(source, raw, 0600); e != nil {
				t.Fatal(e)
			}
			water, sea := filepath.Join(base, "water-"+variant+".zip"), waterZip(t)
			if e := os.WriteFile(water, sea, 0600); e != nil {
				t.Fatal(e)
			}
			p := policy()
			p.WaterSHA, p.WaterBytes = digest.Hex(sea), int64(len(sea))
			p.SourceSHA, p.SourceBytes, p.ProfileSHA = digest.Hex(raw), int64(len(raw)), digest.Hex(profileRaw)
			p.MemoryBytes, p.HeapMiB, p.CPUs, p.TimeoutSeconds, p.DiskBytes, p.ArchiveBytes = 2<<30, 768, 1, 120, 1<<30, 8<<20
			p.Bounds = []float64{77.59, 12.96, 77.61, 12.98}
			if variant == "quota" {
				p.MaxFiles = 1
			}
			p.SplitEncode = strings.HasPrefix(variant, "split_")
			if strings.Contains(variant, "quarantine") {
				p.GeometryPolicy = "quarantine"
			}
			c := Config{Source: source, Water: water, Profile: profile, Output: filepath.Join(base, variant), Policy: document(p)}
			c.PolicySHA = digest.Hex(c.Policy)
			c.Approval = document(approval(p, c.PolicySHA, time.Now().UTC()))
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			nativeStarted := make(chan bool, 1)
			if variant == "cancel" {
				go func() {
					for deadline := time.Now().Add(60 * time.Second); time.Now().Before(deadline); {
						b, _ := os.ReadFile(filepath.Join(c.Output, "native.log"))
						if strings.Contains(string(b), "Planetiler") || strings.Contains(string(b), "osm_pass") {
							nativeStarted <- true
							cancel()
							return
						}
						time.Sleep(100 * time.Millisecond)
					}
					nativeStarted <- false
					cancel()
				}()
			}
			result, e := Run(ctx, c)
			if variant == "success" || variant == "boundary_only" || strings.Contains(variant, "quarantine") || p.SplitEncode {
				if e != nil || result == nil || result.ArchiveBytes < 16 || result.MemoryPeakBytes <= 0 || result.MemoryPeakBytes > p.MemoryBytes+memoryOvershoot || result.Activated || result.ProductionAdmitted {
					t.Fatal("native recipe", result, e)
				}
				if strings.Contains(variant, "quarantine") && (result.RejectedGeometries != 1 || result.RejectionSHA == "") {
					t.Fatal("explicit exact geometry rejection missing", result)
				}
				if variant == "quarantine_relation" || variant == "split_quarantine_relation" || strings.Contains(variant, "disputed") || strings.Contains(variant, "foreign") {
					ledger, _ := os.ReadFile(filepath.Join(c.Output, "geometry-rejections.ndjson"))
					if string(ledger) != "{\"schema_version\":2,\"feature_ref\":\"osm:relation:30001\",\"cause\":\"UNSUPPORTED_DISPLAY_GEOMETRY\",\"rejected_layers\":[\"buildings\"],\"preserved_layers\":[]}\n" {
						t.Fatal("relation exception was not recorded exactly", string(ledger))
					}
					// Neither a disputed line of a country nor a neighbour's province becomes a boundary of its area.
					drawn, e := exec.Command("python3", "-c", `import sys; sys.path.insert(0, "../../scripts/national"); import basemap_audit as a
a.connect(sys.argv[1])
print(sum(1 for z, x, y in a.archive.execute("select zoom_level, tile_column, tile_row from tiles") for _ in a.features(a.tile(z, x, (1 << z) - 1 - y), ("boundaries",))))`, filepath.Join(c.Output, "basemap.mbtiles")).CombinedOutput()
					if e != nil || strings.TrimSpace(string(drawn)) != "0" {
						t.Fatal("a boundary was drawn", string(drawn), e)
					}
				}
				if variant == "quarantine_boundary_relation" {
					// The area cannot be filled, but its boundary is drawn from the line that exists, and the gap is on record.
					outlines, _ := os.ReadFile(filepath.Join(c.Output, "open-outlines.ndjson"))
					if string(outlines) != "{\"feature_ref\":\"osm:relation:30001\",\"layers\":[\"boundaries\",\"buildings\"],\"admin_level\":\"8\",\"members\":2,\"missing\":1,\"open_ends\":2}\n" {
						t.Fatal("open outline not recorded", string(outlines))
					}
					ledger, _ := os.ReadFile(filepath.Join(c.Output, "geometry-rejections.ndjson"))
					if string(ledger) != "{\"schema_version\":2,\"feature_ref\":\"osm:relation:30001\",\"cause\":\"UNSUPPORTED_DISPLAY_GEOMETRY\",\"rejected_layers\":[\"buildings\"],\"preserved_layers\":[\"boundaries\"]}\n" {
						t.Fatal("the drawn boundary is not on record as kept", string(ledger))
					}
					drawn, e := exec.Command("python3", "-c", `import sys; sys.path.insert(0, "../../scripts/national"); import basemap_audit as a
a.connect(sys.argv[1])
print({(z, t["feature_ref"], t["admin_level"], t["name"]) for z, x, y in a.archive.execute("select zoom_level, tile_column, tile_row from tiles") for _, _, t, _ in a.features(a.tile(z, x, (1 << z) - 1 - y), ("boundaries",)) if z == 11})`, filepath.Join(c.Output, "basemap.mbtiles")).CombinedOutput()
					if e != nil || strings.TrimSpace(string(drawn)) != "{(11, 'osm:relation:30001', '8', 'Synthetic boundary regression')}" {
						t.Fatal("the part of the boundary that exists is not drawn", string(drawn), e)
					}
				}
				// What the engine dropped or repaired is kept from every process, not only the last one.
				processes := "single"
				if p.SplitEncode {
					processes = "prepare encode"
				}
				var reported []string
				counts, _ := os.ReadFile(filepath.Join(c.Output, "data-errors.ndjson"))
				for _, line := range strings.Split(strings.TrimSpace(string(counts)), "\n") {
					var row struct {
						Process string           `json:"process"`
						Counts  map[string]int64 `json:"counts"`
					}
					if e := json.Unmarshal([]byte(line), &row); e != nil || row.Counts == nil {
						t.Fatal("engine error counts unreadable", line, e)
					}
					reported = append(reported, row.Process)
				}
				if strings.Join(reported, " ") != processes {
					t.Fatal("engine error counts missing", reported)
				}
				if p.SplitEncode {
					if result.CacheSHA == "" {
						t.Fatal("split native stage was not hash sealed")
					}
					log, _ := os.ReadFile(filepath.Join(c.Output, "native.log"))
					if !strings.Contains(string(log), "NATIONAL_PREPARATION_SEALED") || !strings.Contains(string(log), "Reusing existing feature DB state") {
						t.Fatal("native stage separation not observed")
					}
				}
			} else {
				if e == nil || result != nil {
					t.Fatal("native fault became success", result)
				}
				if variant == "quota" && SafeCode(e) != "JOB_DISK_QUOTA" {
					t.Fatal("real quota classification", e)
				}
				if variant == "cancel" && !<-nativeStarted {
					t.Fatal("actual native start barrier not reached")
				}
				if _, err := os.Stat(filepath.Join(c.Output, "failure.json")); err != nil {
					t.Fatal("missing retained failure receipt")
				}
				if _, err := os.Stat(filepath.Join(c.Output, "build.json")); !os.IsNotExist(err) {
					t.Fatal("failed job acquired completion")
				}
			}
			pins, err := os.ReadFile(filepath.Join(c.Output, "pins.json"))
			if err != nil {
				t.Fatal(err)
			}
			if exit, err := os.ReadFile(filepath.Join(c.Output, "native-exit.json")); err != nil || !strings.Contains(string(exit), `"oom_killed": false`) {
				t.Fatal("native exit diagnostics not preserved before owned cleanup", err)
			}
			var recorded struct {
				RunID string `json:"run_id"`
			}
			if json.Unmarshal(pins, &recorded) != nil {
				t.Fatal("pins")
			}
			left, err := exec.Command("docker", "ps", "-aq", "--filter", "label=mapsservice.national.job=maps-national-"+recorded.RunID).Output()
			if err != nil || strings.TrimSpace(string(left)) != "" {
				t.Fatal("owned container remains", err)
			}
			unchanged, _ := os.ReadFile(source)
			if digest.Hex(unchanged) != p.SourceSHA {
				t.Fatal("native job modified source")
			}
		})
	}
}
