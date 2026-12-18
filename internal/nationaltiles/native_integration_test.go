//go:build integration

package nationaltiles

import (
	"context"
	"encoding/binary"
	"encoding/json"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"google.golang.org/protobuf/proto"
	pb "mapsservice.local/maps/internal/nativeosm/pb"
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
			r.Keys, r.Vals = append(r.Keys, keys...), append(r.Vals, values...)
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
	for _, variant := range []string{"success", "cancel", "quota", "reject_geometry", "quarantine_geometry", "reject_relation", "quarantine_relation", "split_success", "split_quarantine_relation", "boundary_only", "reject_boundary_building", "quarantine_boundary_building", "quarantine_boundary_relation", "split_quarantine_boundary_building"} {
		t.Run(variant, func(t *testing.T) {
			source := filepath.Join(base, "owned-"+variant+".osm.pbf")
			invalid := variant == "reject_geometry" || variant == "quarantine_geometry" || strings.Contains(variant, "boundary_building") || variant == "boundary_only"
			var boundary []string
			if strings.Contains(variant, "boundary") {
				boundary = []string{"mixed"}
				if variant == "boundary_only" {
					boundary[0] = "only"
				}
			}
			raw := nativePBF(t, invalid, strings.Contains(variant, "relation"), boundary...)
			if e := os.WriteFile(source, raw, 0600); e != nil {
				t.Fatal(e)
			}
			p := policy()
			p.SourceSHA, p.SourceBytes, p.ProfileSHA = sum(raw), int64(len(raw)), sum(profileRaw)
			p.MemoryBytes, p.HeapMiB, p.CPUs, p.TimeoutSeconds, p.DiskBytes, p.ArchiveBytes = 2<<30, 768, 1, 120, 1<<30, 8<<20
			p.Bounds = []float64{77.59, 12.96, 77.61, 12.98}
			if variant == "quota" {
				p.MaxFiles = 1
			}
			p.SplitEncode = strings.HasPrefix(variant, "split_")
			if strings.Contains(variant, "quarantine") {
				p.GeometryPolicy = "quarantine"
			}
			c := Config{Source: source, Profile: profile, Output: filepath.Join(base, variant), Policy: document(p)}
			c.PolicySHA = sum(c.Policy)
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
				if variant == "quarantine_relation" || variant == "split_quarantine_relation" {
					ledger, _ := os.ReadFile(filepath.Join(c.Output, "geometry-rejections.ndjson"))
					if string(ledger) != "{\"feature_ref\":\"osm:relation:30001\",\"cause\":\"UNSUPPORTED_POLYGON_GEOMETRY\"}\n" {
						t.Fatal("relation exception was not recorded exactly")
					}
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
			if sum(unchanged) != p.SourceSHA {
				t.Fatal("native job modified source")
			}
		})
	}
}
