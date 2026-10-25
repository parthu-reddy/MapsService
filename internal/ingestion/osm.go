package ingestion

import (
	"bytes"
	"context"
	"encoding/json"
	"encoding/xml"
	"io"
	"math"
	"os"
	"sort"
	"strconv"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
)

// These limits apply to the bounded XML adapter, not to a national PBF build.
const OSMElementLimit = 1000
const OSMReferenceLimit = 10000
const OSMTransformVersion = "osm-preserve-v1"

type OSMConfig struct {
	Version      string   `json:"version"`
	CategoryKeys []string `json:"category_keys"`
	AreaKeys     []string `json:"area_keys"`
}
type OSMTag struct {
	Key   string `xml:"k,attr"`
	Value string `xml:"v,attr"`
}
type OSMRef struct {
	Ref int64 `xml:"ref,attr"`
}
type OSMMember struct {
	Type string `xml:"type,attr"`
	Ref  int64  `xml:"ref,attr"`
	Role string `xml:"role,attr"`
}
type OSMElement struct {
	XMLName xml.Name
	ID      int64       `xml:"id,attr"`
	Lat     *float64    `xml:"lat,attr"`
	Lon     *float64    `xml:"lon,attr"`
	Visible string      `xml:"visible,attr"`
	Tags    []OSMTag    `xml:"tag"`
	Nodes   []OSMRef    `xml:"nd"`
	Members []OSMMember `xml:"member"`
}
type OSMPublicFeature struct {
	ID             string            `json:"id"`
	Type           string            `json:"osm_type"`
	OSMID          string            `json:"osm_id"`
	Name           *string           `json:"name"`
	Category       *string           `json:"category"`
	Names          map[string]string `json:"names"`
	Address        map[string]string `json:"address"`
	Tags           map[string]string `json:"tags"`
	POI            bool              `json:"poi"`
	Geometry       json.RawMessage   `json:"geometry"`
	GeometryStatus string            `json:"geometry_status"`
}
type OSM struct {
	Source      Manifest           `json:"source"`
	ManifestSHA string             `json:"manifest_sha256"`
	ConfigSHA   string             `json:"config_sha256"`
	PreparedSHA string             `json:"prepared_sha256"`
	Elements    int                `json:"elements"`
	References  int                `json:"references"`
	Public      []OSMPublicFeature `json:"features"`
	XML         []byte             `json:"-"`
	PBF         []byte             `json:"-"`
	Config      []byte             `json:"-"`
	Manifest    []byte             `json:"-"`
}

func osmKey(kind string, id int64) string { return "osm:" + kind + ":" + strconv.FormatInt(id, 10) }

// ValidateOSM hashes the acquired object before parsing a bounded complete OSM
// snapshot. No URL resolution, clipping, coordinate snapping or repair occurs.
// PBF uses ValidateOSMPBF. Diffs and compressed XML remain disabled.
func ValidateOSM(ctx context.Context, root *os.Root, manifest, config []byte) (*OSM, error) {
	m, raw, err := acquired(ctx, root, manifest, &Observation{})
	if err != nil {
		return nil, err
	}
	return validateOSM(ctx, m, raw, manifest, config)
}

// Both source formats share the same reference, topology and projection rules.
func validateOSM(ctx context.Context, m Manifest, raw, manifest, config []byte) (*OSM, error) {
	var err error
	if m.CRS != "EPSG:4326" {
		return nil, issue(422, "CRS_UNRESOLVED", "osm.crs")
	}
	if len(config) > ManifestLimit {
		return nil, issue(413, "PAYLOAD_TOO_LARGE", "config")
	}
	if err = strict(config); err != nil {
		return nil, err
	}
	var cfg OSMConfig
	dec := json.NewDecoder(bytes.NewReader(config))
	dec.DisallowUnknownFields()
	if dec.Decode(&cfg) != nil || cfg.Version != OSMTransformVersion || len(cfg.CategoryKeys) == 0 || len(cfg.CategoryKeys) > 16 || len(cfg.AreaKeys) > 16 {
		return nil, issue(400, "INVALID_OSM_CONFIG", "config")
	}
	for _, keys := range [][]string{cfg.CategoryKeys, cfg.AreaKeys} {
		seen := map[string]bool{}
		for _, key := range keys {
			if len(key) == 0 || len(key) > 80 || seen[key] {
				return nil, issue(400, "INVALID_OSM_CONFIG", "keys")
			}
			seen[key] = true
		}
	}
	// Token scanning before DecodeElement rejects DTDs, namespaces and unknown
	// nesting even though encoding/xml normally ignores unmatched fields.
	decoder := xml.NewDecoder(bytes.NewReader(raw))
	depth := 0
	rootSeen := false
	closed := false
	for {
		if ctx.Err() != nil {
			return nil, issue(408, "CANCELLED", "worker")
		}
		tok, e := decoder.Token()
		if e == io.EOF {
			break
		}
		if e != nil {
			return nil, issue(400, "MALFORMED_OSM", "xml")
		}
		switch v := tok.(type) {
		case xml.Directive:
			return nil, issue(400, "OSM_DIRECTIVE_DISABLED", "xml")
		case xml.ProcInst:
			if v.Target != "xml" || rootSeen {
				return nil, issue(400, "OSM_DIRECTIVE_DISABLED", "xml")
			}
		case xml.StartElement:
			if v.Name.Space != "" || closed {
				return nil, issue(400, "INVALID_OSM", "xml")
			}
			allowed := false
			switch depth {
			case 0:
				allowed = v.Name.Local == "osm"
				rootSeen = true
				if allowed {
					version := ""
					for _, a := range v.Attr {
						if a.Name.Local == "version" {
							version = a.Value
						}
					}
					allowed = version == "0.6"
				}
			case 1:
				allowed = v.Name.Local == "node" || v.Name.Local == "way" || v.Name.Local == "relation" || v.Name.Local == "bounds"
			case 2:
				allowed = v.Name.Local == "tag" || v.Name.Local == "nd" || v.Name.Local == "member"
			}
			if !allowed {
				return nil, issue(400, "INVALID_OSM", "xml.structure")
			}
			attrs := map[string]bool{}
			for _, a := range v.Attr {
				if a.Name.Space != "" || attrs[a.Name.Local] {
					return nil, issue(400, "INVALID_OSM", "xml.attributes")
				}
				attrs[a.Name.Local] = true
			}
			depth++
		case xml.EndElement:
			depth--
			if depth == 0 {
				closed = true
			}
		case xml.CharData:
			if len(bytes.TrimSpace(v)) != 0 {
				return nil, issue(400, "INVALID_OSM", "xml.text")
			}
		}
	}
	if !rootSeen || !closed || depth != 0 {
		return nil, issue(400, "MALFORMED_OSM", "xml")
	}
	decoder = xml.NewDecoder(bytes.NewReader(raw))
	elements := map[string]OSMElement{}
	keys := []string{}
	refs := 0
	for {
		if ctx.Err() != nil {
			return nil, issue(408, "CANCELLED", "worker")
		}
		tok, e := decoder.Token()
		if e == io.EOF {
			break
		}
		if e != nil {
			return nil, issue(400, "MALFORMED_OSM", "xml")
		}
		start, ok := tok.(xml.StartElement)
		if !ok || (start.Name.Local != "node" && start.Name.Local != "way" && start.Name.Local != "relation") {
			continue
		}
		var element OSMElement
		if decoder.DecodeElement(&element, &start) != nil || element.ID <= 0 || (element.Visible != "" && element.Visible != "true") {
			return nil, issue(400, "INVALID_OSM_ELEMENT", "osm")
		}
		kind := start.Name.Local
		key := osmKey(kind, element.ID)
		if _, exists := elements[key]; exists {
			return nil, issue(409, "DUPLICATE_SOURCE_ID", key)
		}
		if len(elements) >= OSMElementLimit {
			return nil, issue(422, "TOO_COMPLEX", "osm.elements")
		}
		tags := map[string]bool{}
		for _, tag := range element.Tags {
			if tag.Key == "" || len(tag.Key) > 256 || len(tag.Value) > 4096 || tags[tag.Key] {
				return nil, issue(400, "INVALID_OSM_TAG", key)
			}
			tags[tag.Key] = true
		}
		if len(tags) > 128 {
			return nil, issue(422, "TOO_COMPLEX", "osm.tags")
		}
		switch kind {
		case "node":
			if element.Lat == nil || element.Lon == nil || math.IsNaN(*element.Lat) || math.IsNaN(*element.Lon) || math.IsInf(*element.Lat, 0) || math.IsInf(*element.Lon, 0) || *element.Lat < -90 || *element.Lat > 90 || *element.Lon < -180 || *element.Lon > 180 {
				return nil, issue(422, "INVALID_COORDINATE", key)
			}
			if len(element.Nodes)+len(element.Members) != 0 {
				return nil, issue(400, "INVALID_OSM_ELEMENT", key)
			}
		case "way":
			if len(element.Nodes) < 2 || len(element.Members) != 0 || element.Lat != nil || element.Lon != nil {
				return nil, issue(400, "INVALID_OSM_ELEMENT", key)
			}
		case "relation":
			if len(element.Members) == 0 || len(element.Nodes) != 0 || element.Lat != nil || element.Lon != nil {
				return nil, issue(400, "INVALID_OSM_ELEMENT", key)
			}
		}
		refs += len(element.Nodes) + len(element.Members)
		if refs > OSMReferenceLimit {
			return nil, issue(422, "TOO_COMPLEX", "osm.references")
		}
		elements[key] = element
		keys = append(keys, key)
	}
	if len(elements) == 0 {
		return nil, issue(400, "EMPTY_OSM", "osm")
	}
	sort.Strings(keys)
	// Check ALL references including nested relations, preserving missing-ID
	// diagnostics deterministically. Cycles need no expansion: raw relations stay
	// intact and relation geometry is explicitly unavailable in this adapter.
	for _, key := range keys {
		el := elements[key]
		for _, ref := range el.Nodes {
			if _, ok := elements[osmKey("node", ref.Ref)]; !ok {
				return nil, issue(422, "OSM_MISSING_REFERENCE", key+"/"+osmKey("node", ref.Ref))
			}
		}
		for _, member := range el.Members {
			if member.Type != "node" && member.Type != "way" && member.Type != "relation" {
				return nil, issue(400, "INVALID_OSM_MEMBER", key)
			}
			if _, ok := elements[osmKey(member.Type, member.Ref)]; !ok {
				return nil, issue(422, "OSM_MISSING_REFERENCE", key+"/"+osmKey(member.Type, member.Ref))
			}
		}
	}
	result := &OSM{Source: m, ManifestSHA: Digest(manifest), ConfigSHA: Digest(config), XML: raw, Config: config, Manifest: manifest, Elements: len(elements), References: refs, Public: []OSMPublicFeature{}}
	for _, key := range keys {
		if ctx.Err() != nil {
			return nil, issue(408, "CANCELLED", "worker")
		}
		el := elements[key]
		if len(el.Tags) == 0 {
			continue
		}
		f := OSMPublicFeature{ID: key, Type: el.XMLName.Local, OSMID: strconv.FormatInt(el.ID, 10), Names: map[string]string{}, Address: map[string]string{}, Tags: map[string]string{}, Geometry: json.RawMessage("null"), GeometryStatus: "unsupported_relation"}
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
				node := elements[osmKey("node", ref.Ref)]
				coords = append(coords, []float64{*node.Lon, *node.Lat})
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
					return nil, issue(422, "INVALID_OSM_AREA", key)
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
		result.Public = append(result.Public, f)
	}
	// The exact original, config and version pin the build inputs; the stable
	// feature projection is additionally hashed independent of release identity.
	prepared, _ := json.Marshal(result.Public)
	result.PreparedSHA = Digest(prepared)
	return result, nil
}

// StageOSM stores prepared inputs and owned indexed features in one inactive
// transaction. No serving role can read these tables and no activation exists.
func StageOSM(ctx context.Context, conn *pgx.Conn, release string, input *OSM) error {
	if !ReleaseID.MatchString(release) {
		return issue(400, "INVALID_RELEASE", "release")
	}
	tx, err := conn.Begin(ctx)
	if err != nil {
		return issue(503, "STAGING_UNAVAILABLE", "database")
	}
	defer func() {
		cleanup, cancel := context.WithTimeout(context.Background(), time.Second)
		defer cancel()
		_ = tx.Rollback(cleanup)
	}()
	if _, err = tx.Exec(ctx, `SET LOCAL ROLE maps_ingest; SET LOCAL statement_timeout='10s'; SET LOCAL lock_timeout='2s'; SET LOCAL search_path=pg_catalog`); err != nil {
		return issue(503, "STAGING_UNAVAILABLE", "database")
	}
	_, err = tx.Exec(ctx, `INSERT INTO ingest.osm_batches(release_id,source_id,source_sha256,manifest_sha256,config_sha256,prepared_sha256,synthetic,source_manifest,config,osm_xml,element_count,reference_count) VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12)`, release, input.Source.SourceID, input.Source.SHA256, input.ManifestSHA, input.ConfigSHA, input.PreparedSHA, input.Source.Synthetic, string(input.Manifest), string(input.Config), input.XML, input.Elements, input.References)
	if err != nil {
		return issue(409, "STAGING_CONFLICT", "candidate")
	}
	for _, f := range input.Public {
		names, _ := json.Marshal(f.Names)
		address, _ := json.Marshal(f.Address)
		tags, _ := json.Marshal(f.Tags)
		_, err = tx.Exec(ctx, `INSERT INTO ingest.osm_features(release_id,feature_id,osm_type,osm_id,name,category,names,address,tags,poi,geometry_status,canonical) VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,CASE WHEN $12::text='null' THEN NULL ELSE public.ST_SetSRID(public.ST_GeomFromGeoJSON($12::text),4326) END)`, release, f.ID, f.Type, f.OSMID, f.Name, f.Category, string(names), string(address), string(tags), f.POI, f.GeometryStatus, string(f.Geometry))
		if err != nil {
			return issue(422, "INVALID_GEOMETRY", f.ID)
		}
	}
	if err = tx.Commit(ctx); err != nil {
		return issue(503, "STAGING_UNAVAILABLE", "database")
	}
	return nil
}

// WriteOSMBundle exports deterministic inactive build inputs beneath an owned
// output root. Exclusive files prevent clobber; partial failed bundles stay
// inactive for W05 cleanup. It never follows source-provided filesystem paths.
func WriteOSMBundle(root *os.Root, release string, input *OSM) (string, error) {
	if !ReleaseID.MatchString(release) {
		return "", issue(400, "INVALID_RELEASE", "release")
	}
	name := release
	if root.Mkdir(name, 0o700) != nil {
		return "", issue(409, "ARTIFACT_CONFLICT", "bundle")
	}
	files := map[string][]byte{"source.osm": input.XML, "config.json": input.Config, "source-manifest.json": input.Manifest}
	features, _ := json.Marshal(struct {
		Type     string `json:"type"`
		Features []any  `json:"features"`
	}{Type: "FeatureCollection", Features: func() []any {
		rows := []any{}
		for _, f := range input.Public {
			rows = append(rows, map[string]any{"type": "Feature", "id": f.ID, "geometry": f.Geometry, "properties": f})
		}
		return rows
	}()})
	files["features.geojson"] = features
	if input.PBF != nil {
		files["source.osm.pbf"] = input.PBF
	}
	hashes := map[string]string{}
	for n, raw := range files {
		hashes[n] = Digest(raw)
	}
	manifest, _ := json.Marshal(map[string]any{"schema_version": 1, "release_id": release, "source": input.Source, "source_manifest_sha256": input.ManifestSHA, "config_sha256": input.ConfigSHA, "transform_version": OSMTransformVersion, "prepared_sha256": input.PreparedSHA, "elements": input.Elements, "references": input.References, "production_admitted": false, "input_roles": map[string]string{"graph": "source.osm", "basemap": "source.osm", "search": "features.geojson"}, "artifacts_sha256": hashes, "relation_geometry": "unavailable; original members retained in source.osm"})
	if input.PBF != nil {
		var value map[string]any
		_ = json.Unmarshal(manifest, &value)
		value["source_format"] = "osm-pbf"
		value["conversion_version"] = PBFConversionVersion
		value["decoded_sha256"] = Digest(input.XML)
		var sourceFields map[string]json.RawMessage
		_ = json.Unmarshal(input.Manifest, &sourceFields)
		value["source"] = sourceFields // Preserve original/derived locators and pending gates exactly.
		if parent := sourceFields["parent_sha256"]; len(parent) > 0 {
			value["parent_sha256"] = parent
		}
		value["input_roles"] = map[string]string{"graph": "source.osm.pbf", "basemap": "source.osm.pbf", "search": "features.geojson"}
		manifest, _ = json.Marshal(value)
	}
	files["build-inputs.json"] = manifest
	names := []string{"source.osm", "config.json", "source-manifest.json", "features.geojson"}
	if input.PBF != nil {
		names = append(names, "source.osm.pbf")
	}
	names = append(names, "build-inputs.json") // Completion manifest is written last.
	for _, n := range names {
		f, err := root.OpenFile(name+"/"+n, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0o400)
		if err != nil {
			return "", issue(503, "ARTIFACT_UNAVAILABLE", "bundle")
		}
		_, err = f.Write(files[n])
		if err == nil {
			err = f.Sync()
		}
		closeErr := f.Close()
		if err != nil || closeErr != nil {
			return "", issue(503, "ARTIFACT_UNAVAILABLE", "bundle")
		}
	}
	return name, nil
}

func (o *OSM) Summary(release, bundle string) map[string]any {
	return map[string]any{"status": "prepared", "release_id": release, "bundle": bundle, "production_admitted": false, "source_sha256": o.Source.SHA256, "config_sha256": o.ConfigSHA, "prepared_sha256": o.PreparedSHA, "elements": o.Elements, "references": o.References, "public_features": len(o.Public), "transform_version": OSMTransformVersion}
}
