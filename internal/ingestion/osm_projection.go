package ingestion

import (
	"bytes"
	"encoding/json"
	"strconv"
	"strings"
)

// loadOSMConfig and projectOSMFeature keep small and disk-backed preparation on
// the same public subset policy. Reference validation stays with each owner.
func loadOSMConfig(config []byte) (OSMConfig, error) {
	var cfg OSMConfig
	if len(config) > ManifestLimit {
		return cfg, issue(413, "PAYLOAD_TOO_LARGE", "config")
	}
	if err := strict(config); err != nil {
		return cfg, err
	}
	dec := json.NewDecoder(bytes.NewReader(config))
	dec.DisallowUnknownFields()
	if dec.Decode(&cfg) != nil || cfg.Version != OSMTransformVersion || len(cfg.CategoryKeys) == 0 || len(cfg.CategoryKeys) > 16 || len(cfg.AreaKeys) > 16 {
		return cfg, issue(400, "INVALID_OSM_CONFIG", "config")
	}
	for _, keys := range [][]string{cfg.CategoryKeys, cfg.AreaKeys} {
		seen := map[string]bool{}
		for _, key := range keys {
			if len(key) == 0 || len(key) > 80 || seen[key] {
				return cfg, issue(400, "INVALID_OSM_CONFIG", "keys")
			}
			seen[key] = true
		}
	}
	return cfg, nil
}

func projectOSMFeature(cfg OSMConfig, el OSMElement, node func(int64) ([]float64, error)) (OSMPublicFeature, error) {
	f := OSMPublicFeature{ID: osmKey(el.XMLName.Local, el.ID), Type: el.XMLName.Local, OSMID: strconv.FormatInt(el.ID, 10), Names: map[string]string{}, Address: map[string]string{}, Tags: map[string]string{}, Geometry: json.RawMessage("null"), GeometryStatus: "unsupported_relation"}
	for _, t := range el.Tags {
		f.Tags[t.Key] = t.Value
		if t.Key == "name" || strings.HasPrefix(t.Key, "name:") {
			f.Names[t.Key] = t.Value
		}
		if strings.HasPrefix(t.Key, "addr:") {
			f.Address[t.Key] = t.Value
		}
	}
	if name := f.Tags["name"]; name != "" {
		f.Name = &name
	}
	for _, k := range cfg.CategoryKeys {
		if value := f.Tags[k]; value != "" {
			category := k + ":" + value
			f.Category = &category
			f.POI = true
			break
		}
	}
	var geometry any
	if f.Type == "node" {
		geometry = map[string]any{"type": "Point", "coordinates": []float64{*el.Lon, *el.Lat}}
	}
	if f.Type == "way" {
		coords := [][]float64{}
		for _, ref := range el.Nodes {
			coord, err := node(ref.Ref)
			if err != nil {
				return f, err
			}
			coords = append(coords, coord)
		}
		area := f.Tags["area"] == "yes"
		if f.Tags["area"] != "no" {
			for _, k := range cfg.AreaKeys {
				if f.Tags[k] != "" && f.Tags[k] != "no" {
					area = true
				}
			}
		}
		if area {
			if len(coords) < 4 || el.Nodes[0].Ref != el.Nodes[len(el.Nodes)-1].Ref {
				return f, issue(422, "INVALID_OSM_AREA", f.ID)
			}
			geometry = map[string]any{"type": "Polygon", "coordinates": [][][]float64{coords}}
		} else {
			geometry = map[string]any{"type": "LineString", "coordinates": coords}
		}
	}
	if geometry != nil {
		f.Geometry, _ = json.Marshal(geometry)
		f.GeometryStatus = "available"
	}
	return f, nil
}
