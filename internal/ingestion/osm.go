package ingestion

import (
	"bytes"
	"context"
	"encoding/json"
	"encoding/xml"
	"io"
	"maps"
	"os"
	"slices"
	"strconv"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/geodesy"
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
	if m.CRS != "EPSG:4326" {
		return nil, issue(422, "CRS_UNRESOLVED", "osm.crs")
	}
	cfg, err := loadOSMConfig(config)
	if err != nil {
		return nil, err
	}
	if err := checkOSMStructure(ctx, raw); err != nil {
		return nil, err
	}
	elements, refs, err := readOSMElements(ctx, raw)
	if err != nil {
		return nil, err
	}
	keys := slices.Sorted(maps.Keys(elements))
	if err := checkOSMReferences(elements, keys); err != nil {
		return nil, err
	}
	features, err := projectOSM(ctx, cfg, elements, keys)
	if err != nil {
		return nil, err
	}
	// The exact original, config and version pin the build inputs; the stable
	// feature projection is additionally hashed independent of release identity.
	prepared, _ := json.Marshal(features)
	return &OSM{Source: m, ManifestSHA: digest.Hex(manifest), ConfigSHA: digest.Hex(config), PreparedSHA: digest.Hex(prepared), XML: raw, Config: config, Manifest: manifest, Elements: len(elements), References: refs, Public: features}, nil
}

// eachOSMToken stops at the first refusal, malformed XML or a cancelled worker.
func eachOSMToken(ctx context.Context, raw []byte, visit func(*xml.Decoder, xml.Token) error) error {
	decoder := xml.NewDecoder(bytes.NewReader(raw))
	for {
		if ctx.Err() != nil {
			return issue(408, "CANCELLED", "worker")
		}
		tok, err := decoder.Token()
		if err == io.EOF {
			return nil
		}
		if err != nil {
			return issue(400, "MALFORMED_OSM", "xml")
		}
		if err := visit(decoder, tok); err != nil {
			return err
		}
	}
}

// checkOSMStructure reads every token before an element is decoded: it rejects DTDs, namespaces and unknown nesting,
// which encoding/xml otherwise ignores.
func checkOSMStructure(ctx context.Context, raw []byte) error {
	s := osmStructure{}
	if err := eachOSMToken(ctx, raw, func(_ *xml.Decoder, tok xml.Token) error { return s.token(tok) }); err != nil {
		return err
	}
	if !s.closed || s.depth != 0 {
		return issue(400, "MALFORMED_OSM", "xml")
	}
	return nil
}

type osmStructure struct {
	depth            int
	rootSeen, closed bool
}

func (s *osmStructure) token(tok xml.Token) error {
	switch v := tok.(type) {
	case xml.Directive:
		return issue(400, "OSM_DIRECTIVE_DISABLED", "xml")
	case xml.ProcInst:
		if v.Target != "xml" || s.rootSeen {
			return issue(400, "OSM_DIRECTIVE_DISABLED", "xml")
		}
	case xml.StartElement:
		return s.start(v)
	case xml.EndElement:
		s.depth--
		s.closed = s.closed || s.depth == 0
	case xml.CharData:
		if len(bytes.TrimSpace(v)) != 0 {
			return issue(400, "INVALID_OSM", "xml.text")
		}
	}
	return nil
}

// osmNesting names the elements of each depth.
var osmNesting = [][]string{{"osm"}, {"node", "way", "relation", "bounds"}, {"tag", "nd", "member"}}

func (s *osmStructure) start(v xml.StartElement) error {
	if v.Name.Space != "" || s.closed {
		return issue(400, "INVALID_OSM", "xml")
	}
	if s.depth >= len(osmNesting) || !slices.Contains(osmNesting[s.depth], v.Name.Local) {
		return issue(400, "INVALID_OSM", "xml.structure")
	}
	attributes, plain := map[string]string{}, true
	for _, a := range v.Attr {
		_, twice := attributes[a.Name.Local]
		plain = plain && !twice && a.Name.Space == ""
		attributes[a.Name.Local] = a.Value
	}
	if s.depth == 0 && attributes["version"] != "0.6" {
		return issue(400, "INVALID_OSM", "xml.structure")
	}
	if !plain {
		return issue(400, "INVALID_OSM", "xml.attributes")
	}
	s.rootSeen = true
	s.depth++
	return nil
}

// readOSMElements gives the elements by key, and how many references they hold.
func readOSMElements(ctx context.Context, raw []byte) (map[string]OSMElement, int, error) {
	elements, refs := map[string]OSMElement{}, 0
	err := eachOSMToken(ctx, raw, func(decoder *xml.Decoder, tok xml.Token) error {
		start, ok := tok.(xml.StartElement)
		if !ok || (start.Name.Local != "node" && start.Name.Local != "way" && start.Name.Local != "relation") {
			return nil
		}
		var element OSMElement
		if decoder.DecodeElement(&element, &start) != nil || element.ID <= 0 || (element.Visible != "" && element.Visible != "true") {
			return issue(400, "INVALID_OSM_ELEMENT", "osm")
		}
		key := osmKey(start.Name.Local, element.ID)
		if _, exists := elements[key]; exists {
			return issue(409, "DUPLICATE_SOURCE_ID", key)
		}
		if len(elements) >= OSMElementLimit {
			return issue(422, "TOO_COMPLEX", "osm.elements")
		}
		if err := checkOSMTags(key, element.Tags); err != nil {
			return err
		}
		if err := checkOSMShape(start.Name.Local, key, element); err != nil {
			return err
		}
		refs += len(element.Nodes) + len(element.Members)
		if refs > OSMReferenceLimit {
			return issue(422, "TOO_COMPLEX", "osm.references")
		}
		elements[key] = element
		return nil
	})
	if err != nil {
		return nil, 0, err
	}
	if len(elements) == 0 {
		return nil, 0, issue(400, "EMPTY_OSM", "osm")
	}
	return elements, refs, nil
}

func checkOSMTags(key string, tags []OSMTag) error {
	seen := map[string]bool{}
	for _, tag := range tags {
		if tag.Key == "" || len(tag.Key) > 256 || len(tag.Value) > 4096 || seen[tag.Key] {
			return issue(400, "INVALID_OSM_TAG", key)
		}
		seen[tag.Key] = true
	}
	if len(seen) > 128 {
		return issue(422, "TOO_COMPLEX", "osm.tags")
	}
	return nil
}

// checkOSMShape: a node has a position, a way nodes and a relation members, and none has what belongs to another.
func checkOSMShape(kind, key string, element OSMElement) error {
	placed := element.Lat != nil || element.Lon != nil
	sound := false
	switch kind {
	case "node":
		if element.Lat == nil || element.Lon == nil || !geodesy.Valid([2]float64{*element.Lon, *element.Lat}) {
			return issue(422, "INVALID_COORDINATE", key)
		}
		sound = len(element.Nodes)+len(element.Members) == 0
	case "way":
		sound = len(element.Nodes) >= 2 && len(element.Members) == 0 && !placed
	case "relation":
		sound = len(element.Members) > 0 && len(element.Nodes) == 0 && !placed
	}
	if !sound {
		return issue(400, "INVALID_OSM_ELEMENT", key)
	}
	return nil
}

// checkOSMReferences checks ALL references including nested relations, in the order of the keys so that the missing ID
// it names is always the same. Cycles need no expansion: raw relations stay
// intact and relation geometry is explicitly unavailable in this adapter.
func checkOSMReferences(elements map[string]OSMElement, keys []string) error {
	for _, key := range keys {
		for _, ref := range elements[key].Nodes {
			if _, ok := elements[osmKey("node", ref.Ref)]; !ok {
				return issue(422, "OSM_MISSING_REFERENCE", key+"/"+osmKey("node", ref.Ref))
			}
		}
		for _, member := range elements[key].Members {
			if member.Type != "node" && member.Type != "way" && member.Type != "relation" {
				return issue(400, "INVALID_OSM_MEMBER", key)
			}
			if _, ok := elements[osmKey(member.Type, member.Ref)]; !ok {
				return issue(422, "OSM_MISSING_REFERENCE", key+"/"+osmKey(member.Type, member.Ref))
			}
		}
	}
	return nil
}

func projectOSM(ctx context.Context, cfg OSMConfig, elements map[string]OSMElement, keys []string) ([]OSMPublicFeature, error) {
	features := []OSMPublicFeature{}
	for _, key := range keys {
		if ctx.Err() != nil {
			return nil, issue(408, "CANCELLED", "worker")
		}
		if len(elements[key].Tags) == 0 {
			continue
		}
		f, err := projectOSMFeature(cfg, elements[key], func(id int64) ([]float64, error) {
			n := elements[osmKey("node", id)]
			return []float64{*n.Lon, *n.Lat}, nil
		})
		if err != nil {
			return nil, err
		}
		features = append(features, f)
	}
	return features, nil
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
		hashes[n] = digest.Hex(raw)
	}
	manifest, _ := json.Marshal(map[string]any{"schema_version": 1, "release_id": release, "source": input.Source, "source_manifest_sha256": input.ManifestSHA, "config_sha256": input.ConfigSHA, "transform_version": OSMTransformVersion, "prepared_sha256": input.PreparedSHA, "elements": input.Elements, "references": input.References, "production_admitted": false, "input_roles": map[string]string{"graph": "source.osm", "basemap": "source.osm", "search": "features.geojson"}, "artifacts_sha256": hashes, "relation_geometry": "unavailable; original members retained in source.osm"})
	if input.PBF != nil {
		var value map[string]any
		_ = json.Unmarshal(manifest, &value)
		value["source_format"] = "osm-pbf"
		value["conversion_version"] = PBFConversionVersion
		value["decoded_sha256"] = digest.Hex(input.XML)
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
