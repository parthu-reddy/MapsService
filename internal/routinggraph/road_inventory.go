package routinggraph

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"encoding/xml"
	"log/slog"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"time"

	"mapsservice.local/maps/internal/routingcontrols"
)

const RoadInventoryBytes = 1 << 20

// RoadInventorySeal is trusted host configuration for an offline SDK export.
// Never decode this from public requests. ToolSHA256 must match the operator's
// pinned exporter build receipt; output hashes do not by themselves grant trust,
// road grouping, source admission or routing legality.
type RoadInventorySeal struct {
	Graph, SourceSHA256, ToolSHA256, OutputSHA256 string
	EngineImage                                   string
}

type inventoryEdge struct {
	ID               string      `json:"id"`
	Way              string      `json:"way"`
	Start            string      `json:"start_node"`
	End              string      `json:"end_node"`
	Opposite         string      `json:"opposite"`
	Forward          *bool       `json:"forward"`
	Access           *uint32     `json:"forward_access"`
	Reverse          *uint32     `json:"reverse_access"`
	Shape            [][]float64 `json:"shape"`
	Restriction      *uint32     `json:"access_restriction"`
	Turns            *uint32     `json:"turn_restrictions"`
	StartRestriction *uint32     `json:"start_restriction"`
	EndRestriction   *uint32     `json:"end_restriction"`
}

// InspectRoadInventory consumes the complete bounded SDK inventory, rather than
// locating samples. The owning host verifies the tool/output receipt and exact
// read-only graph mount. The pool verifies its original graph closure and live
// engine before and after import, retaining the opaque evidence capability.
func (l Lease) InspectRoadInventory(ctx context.Context, raw []byte, seal RoadInventorySeal) (out RoadCatalogEvidence, err error) {
	started, stage := time.Now(), "seal"
	var entropy [16]byte
	_, _ = rand.Read(entropy[:])
	run := hex.EncodeToString(entropy[:])
	defer func() {
		if err != nil {
			cause := "inventory_invalid"
			if ctx.Err() != nil {
				cause = "context_unavailable"
			} else if stage == "graph_integrity" || stage == "final_graph" {
				cause = "graph_or_dependency_unavailable"
			}
			slog.Error("native_road_inventory_failed", "operation", "native_road_inventory", "stage", stage, "run_id", run, "duration_seconds", time.Since(started).Seconds(), "error_kind", cause)
		}
	}()
if l.pool == nil || l.pool.root == nil || !digestPattern.MatchString(seal.SourceSHA256) || seal.Graph != l.GraphRelease || seal.SourceSHA256 != l.pool.manifest.SourceSHA || seal.EngineImage != l.pool.manifest.Engine || !approvedEngine(seal.EngineImage) || !digestPattern.MatchString(seal.ToolSHA256) || !digestPattern.MatchString(seal.OutputSHA256) {
		return RoadCatalogEvidence{}, ErrInvalid
	}
	stage = "graph_integrity"
	if _, err := l.Check(ctx); err != nil {
		return RoadCatalogEvidence{}, err
	}
	stage = "inventory_decode"
	edges, err := decodeRoadInventory(raw, seal.OutputSHA256)
	if err != nil {
		return RoadCatalogEvidence{}, err
	}
	stage = "source_eligibility"
	var doc struct {
		Edges []inventoryEdge `json:"edges"`
	}
	if json.Unmarshal(raw, &doc) != nil {
		return RoadCatalogEvidence{}, ErrInvalid
	}
	source, err := Read(l.pool.root, "source.osm", 1<<20)
	if err != nil {
		return RoadCatalogEvidence{}, err
	}
	sourceHash := sha256.Sum256(source)
	if hex.EncodeToString(sourceHash[:]) != seal.SourceSHA256 {
		return RoadCatalogEvidence{}, ErrInvalid
	}
	var original struct {
		Ways []struct {
			ID   string `xml:"id,attr"`
			Tags []struct {
				K string `xml:"k,attr"`
				V string `xml:"v,attr"`
			} `xml:"tag"`
		} `xml:"way"`
	}
	if xml.Unmarshal(source, &original) != nil {
		return RoadCatalogEvidence{}, ErrInvalid
	}
	ways := map[string]map[string]string{}
	for _, w := range original.Ways {
		if !nativeID(json.Number(w.ID)) {
			return RoadCatalogEvidence{}, ErrInvalid
		}
		if _, ok := ways[w.ID]; ok {
			return RoadCatalogEvidence{}, ErrInvalid
		}
		tags := map[string]string{}
		for _, t := range w.Tags {
			if _, ok := tags[t.K]; ok {
				return RoadCatalogEvidence{}, ErrInvalid
			}
			tags[t.K] = t.V
		}
		ways[w.ID] = tags
	}
	legal, err := inventoryEligibility(doc.Edges, ways)
	if err != nil {
		return RoadCatalogEvidence{}, err
	}
	stage = "final_graph"
	if _, err = l.Check(ctx); err != nil {
		return RoadCatalogEvidence{}, err
	}
	return RoadCatalogEvidence{graph: l.GraphRelease, source: seal.SourceSHA256, edges: edges, eligibility: legal}, nil
}

func decodeRoadInventory(raw []byte, expected string) ([]NativeRoadEdge, error) {
	sum := sha256.Sum256(raw)
	if hex.EncodeToString(sum[:]) != expected {
		return nil, ErrInvalid
	}
	var doc struct {
		Version  int             `json:"version"`
		Engine   string          `json:"engine_version"`
		Tiles    int             `json:"tiles"`
		Edges    []inventoryEdge `json:"edges"`
		Count    int             `json:"edge_count"`
		Vertices int             `json:"vertices"`
	}
	if decodeLimit(raw, &doc, RoadInventoryBytes) != nil || doc.Version != 1 || doc.Engine != "3.9.1" || doc.Tiles < 1 || doc.Tiles > 64 || len(doc.Edges) < 1 || len(doc.Edges) > 1024 || doc.Count != len(doc.Edges) || doc.Vertices < 2 || doc.Vertices > 8192 {
		return nil, ErrInvalid
	}
	byID := map[string]inventoryEdge{}
	vertices := 0
	for _, e := range doc.Edges {
		if !nativeID(json.Number(e.ID)) || !nativeID(json.Number(e.Way)) || !nativeID(json.Number(e.Start)) || !nativeID(json.Number(e.End)) || !nativeID(json.Number(e.Opposite)) || e.ID == e.Opposite || e.Forward == nil || e.Access == nil || e.Reverse == nil || e.Restriction == nil || e.Turns == nil || e.StartRestriction == nil || e.EndRestriction == nil || *e.Access > 4095 || *e.Reverse > 4095 || *e.Restriction > 4095 || *e.StartRestriction > 4095 || *e.EndRestriction > 4095 || len(e.Shape) < 2 || len(e.Shape) > 256 {
			return nil, ErrInvalid
		}
		if _, ok := byID[e.ID]; ok {
			return nil, ErrInvalid
		}
		vertices += len(e.Shape)
		if vertices > 8192 {
			return nil, ErrInvalid
		}
		for i, p := range e.Shape {
			if len(p) != 2 || !validInventoryPoint(p) || i > 0 && (slices.Equal(p, e.Shape[i-1]) || abs(p[0]-e.Shape[i-1][0]) > 180) {
				return nil, ErrInvalid
			}
		}
		closed := slices.Equal(e.Shape[0], e.Shape[len(e.Shape)-1])
		if (e.Start == e.End) != closed {
			return nil, ErrInvalid
		}
		if closed {
			distinct := map[[2]float64]bool{}
			for _, p := range e.Shape {
				distinct[[2]float64{p[0], p[1]}] = true
			}
			if len(e.Shape) < 4 || len(distinct) < 3 {
				return nil, ErrInvalid
			}
		}
		byID[e.ID] = e
	}
	if vertices != doc.Vertices {
		return nil, ErrInvalid
	}
	out := make([]NativeRoadEdge, 0, len(doc.Edges))
	for _, e := range doc.Edges {
		opposite, ok := byID[e.Opposite]
		if !ok || opposite.Opposite != e.ID || opposite.Start != e.End || opposite.End != e.Start || opposite.Way != e.Way || *opposite.Forward == *e.Forward || *opposite.Access != *e.Reverse || *opposite.Reverse != *e.Access || len(opposite.Shape) != len(e.Shape) {
			return nil, ErrInvalid
		}
		shape := make([][2]float64, len(e.Shape))
		for i, p := range e.Shape {
			if !slices.Equal(p, opposite.Shape[i]) {
				return nil, ErrInvalid
			}
			shape[i] = [2]float64{p[0], p[1]}
		}
		out = append(out, NativeRoadEdge{ID: e.ID, Way: e.Way, EndNode: e.End, Forward: *e.Forward, Shape: shape})
	}
	return out, nil
}

var inventoryHeight = regexp.MustCompile(`^[0-9]+(?:\.[0-9]+)?(?: m)?$`)

func inventoryEligibility(edges []inventoryEdge, ways map[string]map[string]string) (map[string]routingcontrols.Legality, error) {
	out := map[string]routingcontrols.Legality{}
	for _, edge := range edges {
		tags, ok := ways[edge.Way]
		if !ok {
			return nil, ErrInvalid
		}
		for profile, mask := range map[string]uint32{"car": 1, "truck": 8, "bicycle": 4, "pedestrian": 2} {
			if edge.Access == nil || edge.Restriction == nil || edge.Turns == nil || edge.StartRestriction == nil || edge.EndRestriction == nil {
				return nil, ErrInvalid
			}
			if *edge.Restriction&mask != 0 || *edge.StartRestriction&mask != 0 || *edge.EndRestriction&mask != 0 || *edge.Turns != 0 {
				continue
			}
			unknown := false
			for k := range tags {
				if strings.Contains(k, ":conditional") || strings.HasPrefix(k, "maxwidth") || strings.HasPrefix(k, "maxweight") || strings.HasPrefix(k, "maxaxleload") || strings.HasPrefix(k, "maxlength") || strings.HasPrefix(k, "minspeed") || strings.HasPrefix(k, "hazmat") || strings.HasPrefix(k, "restriction") || strings.HasPrefix(k, "maxheight:") {
					unknown = true
				}
			}
			if unknown {
				continue
			}
			value := sourceAccess(tags, profile)
			allowed := *edge.Access&mask != 0
			switch value {
			case "", "yes", "designated", "permissive":
			case "no", "private", "destination":
				allowed = false
			default:
				continue
			}
			height := 0.0
			if raw, ok := tags["maxheight"]; ok {
				if !inventoryHeight.MatchString(raw) {
					continue
				}
				height, _ = strconv.ParseFloat(strings.TrimSuffix(raw, " m"), 64)
				if !finite(height) || height <= 0 || height > 100 {
					continue
				}
			}
			out[profile+":"+edge.ID] = routingcontrols.Legality{Allowed: allowed, MaximumHeight: height}
		}
	}
	return out, nil
}

func validInventoryPoint(p []float64) bool {
	return finite(p[0]) && finite(p[1]) && abs(p[0]) <= 180 && abs(p[1]) <= 90
}

func abs(x float64) float64 {
	if x < 0 {
		return -x
	}
	return x
}
