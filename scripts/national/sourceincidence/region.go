package main

import (
	"context"
	"encoding/json"
	"errors"
	"os"
	"os/signal"
	"runtime"
	"sort"
	"strconv"
	"syscall"
	"time"

	"google.golang.org/protobuf/encoding/protowire"
	"google.golang.org/protobuf/proto"
	pb "mapsservice.local/maps/internal/nativeosm/pb"
)

type roadSeed struct {
	ID          string            `json:"way_id"`
	Refs        []int64           `json:"source_node_ids"`
	Coordinates [][2]float64      `json:"coordinates"`
	Tags        map[string]string `json:"routing_tags"`
}

type regionGraph struct {
	index       map[int64]int
	ids         []int64
	points      [][2]float64
	parent      []int
	size        []int
	escapes     []bool
	roads       []roadSeed
	nodesSeen   int64
	waysStarted bool
}

func newRegion() *regionGraph { return &regionGraph{index: map[int64]int{}} }

func checkedAdd(a, b int64) (int64, error) {
	if (b > 0 && a > (1<<63-1)-b) || (b < 0 && a < (-1<<63)-b) {
		return 0, malformed
	}
	return a + b, nil
}

func (r *regionGraph) node(id, lat, lon int64, gran, latOffset, lonOffset int64) error {
	if r.waysStarted {
		return errors.New("SOURCE_ENTITY_ORDER")
	}
	r.nodesSeen++
	// PBF coordinates are signed integers in nanodegrees. Bound multiplication
	// before applying it; malformed source must not wrap into this window.
	if id <= 0 || gran < 1 || gran > 1000000 || latOffset < -180000000000 || latOffset > 180000000000 || lonOffset < -180000000000 || lonOffset > 180000000000 || lat < -1000000000000 || lat > 1000000000000 || lon < -1000000000000 || lon > 1000000000000 {
		return malformed
	}
	y, x := latOffset+gran*lat, lonOffset+gran*lon
	if y < -90000000000 || y > 90000000000 || x < -180000000000 || x > 180000000000 {
		return malformed
	}
	if x < 92000000000 || x > 94000000000 || y < 6000000000 || y > 14000000000 {
		return nil
	}
	if _, ok := r.index[id]; ok {
		return malformed
	}
	i := len(r.ids)
	if i >= 1000000 {
		return errors.New("REGION_NODE_BUDGET")
	}
	r.index[id] = i
	r.ids = append(r.ids, id)
	r.points = append(r.points, [2]float64{float64(x) / 1e9, float64(y) / 1e9})
	r.parent = append(r.parent, i)
	r.size = append(r.size, 1)
	r.escapes = append(r.escapes, false)
	return nil
}

func (r *regionGraph) root(i int) int {
	for r.parent[i] != i {
		r.parent[i] = r.parent[r.parent[i]]
		i = r.parent[i]
	}
	return i
}

func (r *regionGraph) join(a, b int) int {
	a, b = r.root(a), r.root(b)
	if a == b {
		return a
	}
	if r.size[a] < r.size[b] {
		a, b = b, a
	}
	r.parent[b] = a
	r.size[a] += r.size[b]
	r.escapes[a] = r.escapes[a] || r.escapes[b]
	return a
}

func (r *regionGraph) block(ctx context.Context, raw []byte, out *result) error {
	gran, latOffset, lonOffset := int64(100), int64(0), int64(0)
	var groups [][]byte
	var table []byte
	if err := fields(raw, func(n protowire.Number, k protowire.Type, b []byte, v uint64) error {
		switch n {
		case 1:
			table = b
		case 2:
			groups = append(groups, b)
		case 17:
			gran = int64(v)
		case 19:
			latOffset = int64(v)
		case 20:
			lonOffset = int64(v)
		}
		return nil
	}); err != nil {
		return err
	}
	var strings []string
	loadStrings := func() error {
		if strings != nil {
			return nil
		}
		var s pb.StringTable
		if proto.Unmarshal(table, &s) != nil {
			return malformed
		}
		strings = s.GetS()
		return nil
	}
	for _, group := range groups {
		err := fields(group, func(n protowire.Number, k protowire.Type, b []byte, _ uint64) error {
			if ctx.Err() != nil {
				return errors.New("CANCELLED_OR_TIME_BUDGET")
			}
			if k != protowire.BytesType {
				return malformed
			}
			switch n {
			case 1:
				var node pb.Node
				if proto.Unmarshal(b, &node) != nil {
					return malformed
				}
				return r.node(node.GetId(), node.GetLat(), node.GetLon(), gran, latOffset, lonOffset)
			case 2:
				var dense pb.DenseNodes
				if proto.Unmarshal(b, &dense) != nil {
					return malformed
				}
				if len(dense.GetId()) != len(dense.GetLat()) || len(dense.GetId()) != len(dense.GetLon()) {
					return malformed
				}
				var id, lat, lon int64
				for i, delta := range dense.GetId() {
					var err error
					id, err = checkedAdd(id, delta)
					if err != nil {
						return err
					}
					lat, err = checkedAdd(lat, dense.GetLat()[i])
					if err != nil {
						return err
					}
					lon, err = checkedAdd(lon, dense.GetLon()[i])
					if err != nil {
						return err
					}
					if err := r.node(id, lat, lon, gran, latOffset, lonOffset); err != nil {
						return err
					}
				}
			case 3:
				r.waysStarted = true
				out.Ways++
				if out.Ways > 40000000 {
					return errors.New("WAY_BUDGET")
				}
				var identity int64
				var ref int64
				first := -1
				outside := false
				consume := func(delta uint64) error {
					var err error
					ref, err = checkedAdd(ref, protowire.DecodeZigZag(delta))
					if err != nil || ref <= 0 {
						return malformed
					}
					i, ok := r.index[ref]
					if !ok {
						outside = true
						return nil
					}
					if first < 0 {
						first = i
					} else {
						first = r.join(first, i)
					}
					return nil
				}
				if err := fields(b, func(field protowire.Number, kind protowire.Type, packed []byte, v uint64) error {
					if field == 1 {
						identity = int64(v)
					}
					if field != 8 {
						return nil
					}
					if kind == protowire.VarintType {
						return consume(v)
					}
					if kind != protowire.BytesType {
						return malformed
					}
					for len(packed) > 0 {
						delta, n := protowire.ConsumeVarint(packed)
						if n < 0 {
							return malformed
						}
						if err := consume(delta); err != nil {
							return err
						}
						packed = packed[n:]
					}
					return nil
				}); err != nil {
					return err
				}
				if identity <= 0 {
					return malformed
				}
				if first < 0 {
					return nil
				}
				first = r.root(first)
				if outside {
					r.escapes[first] = true
				}
				if err := loadStrings(); err != nil {
					return err
				}
				var way pb.Way
				if proto.Unmarshal(b, &way) != nil || len(way.GetKeys()) != len(way.GetVals()) {
					return malformed
				}
				tags := map[string]string{}
				for i, key := range way.GetKeys() {
					value := way.GetVals()[i]
					if int(key) >= len(strings) || int(value) >= len(strings) {
						return malformed
					}
					tags[strings[key]] = strings[value]
				}
				class := tags["highway"]
				if outside || !(class == "residential" || class == "unclassified" || class == "service" || class == "tertiary" || class == "secondary") {
					return nil
				}
				refs := make([]int64, len(way.GetRefs()))
				points := make([][2]float64, len(refs))
				var current int64
				for i, delta := range way.GetRefs() {
					current += delta
					refs[i] = current
					points[i] = r.points[r.index[current]]
				}
				if len(refs) < 2 || len(refs) > 4096 {
					return nil
				}
				if len(r.roads) >= 25000 {
					return errors.New("REGION_ROAD_BUDGET")
				}
				r.roads = append(r.roads, roadSeed{ID: strconv.FormatInt(identity, 10), Refs: refs, Coordinates: points, Tags: tags})
			}
			return nil
		})
		if err != nil {
			return err
		}
	}
	return nil
}

func (r *regionGraph) closedRoads() []map[string]any {
	group := map[int][]roadSeed{}
	for _, road := range r.roads {
		root := r.root(r.index[road.Refs[0]])
		if !r.escapes[root] {
			group[root] = append(group[root], road)
		}
	}
	roots := []int{}
	for root, roads := range group {
		if len(roads) >= 5 {
			roots = append(roots, root)
		}
	}
	sort.Slice(roots, func(i, j int) bool { return r.size[roots[i]] > r.size[roots[j]] })
	rows := []map[string]any{}
	for _, root := range roots {
		rows = append(rows, map[string]any{"root_node_id": r.ids[root], "component_nodes": r.size[root], "road_count": len(group[root]), "roads": group[root]})
		if len(rows) == 8 {
			break
		}
	}
	return rows
}

func executeRegion(path, expected string, started time.Time) int {
	fail := func(code string) int {
		_ = json.NewEncoder(os.Stdout).Encode(map[string]any{"status": "failed", "operation": "source_region_components", "stage": "scan", "run_id": runID, "error_kind": code, "elapsed_seconds": time.Since(started).Seconds()})
		return 1
	}
	info, err := os.Lstat(path)
	if err != nil || !info.Mode().IsRegular() || info.Size() > 2<<30 {
		return fail("SOURCE_UNAVAILABLE")
	}
	file, err := os.Open(path)
	if err != nil {
		return fail("SOURCE_UNAVAILABLE")
	}
	defer file.Close()
	ctx, cancel := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer cancel()
	ctx, stop := context.WithTimeout(ctx, 90*time.Second)
	defer stop()
	region := newRegion()
	result, err := scan(ctx, file, nil, region.block)
	if err != nil {
		return fail(err.Error())
	}
	after, err := file.Stat()
	if err != nil || !os.SameFile(info, after) || info.Size() != after.Size() || !info.ModTime().Equal(after.ModTime()) || result.SHA != expected {
		return fail("SOURCE_CHANGED")
	}
	var usage syscall.Rusage
	_ = syscall.Getrusage(syscall.RUSAGE_SELF, &usage)
	peak := usage.Maxrss
	if runtime.GOOS != "darwin" {
		peak *= 1024
	}
	if peak > 1<<30 {
		return fail("SOURCE_MEMORY_BUDGET")
	}
	_ = json.NewEncoder(os.Stdout).Encode(map[string]any{"status": "passed_complete_region_component_review", "operation": "source_region_components", "stage": "complete",
		"run_id": runID, "error_kind": "none",
		"source_sha256": result.SHA, "source_nodes_processed": region.nodesSeen, "original_ways_scanned": result.Ways, "region_nodes": len(region.ids), "review_window_wgs84": []int{92, 6, 94, 14},
		"closed_road_components": region.closedRoads(), "connectivity_scope": "All original ways, even non-roads, in both directions; every way leaving the review window marks its component as escaping. Negative connectivity is conservative and source-relative only.",
		"peak_rss_bytes": peak, "elapsed_seconds": time.Since(started).Seconds()})
	return 0
}
