//go:build integration

package roads

import (
	"context"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/metadata"
)

type crossingNative struct {
	Catalog CatalogDocument `json:"catalog"`
	Paths   map[string]Path `json:"paths"`
}

func readNativeCrossing(t *testing.T) (crossingNative, bool) {
	t.Helper()
	var x crossingNative
	raw, err := os.ReadFile(filepath.Join(os.Getenv("MAPS_NATIVE_ROAD_RESULTS"), "crossing.json"))
	if os.IsNotExist(err) {
		return x, false
	}
	if err != nil || json.Unmarshal(raw, &x) != nil || len(x.Catalog.Edges) != 4 || len(x.Paths) != 2 {
		t.Fatal("invalid native crossing inputs", err)
	}
	return x, true
}
func appendCrossingCatalog(t *testing.T, ctx context.Context, store Store, a fixtureIdentity, d CatalogDocument) CatalogDocument {
	t.Helper()
	x, ok := readNativeCrossing(t)
	if !ok {
		return d
	}
	if x.Catalog.Graph != d.Graph || x.Catalog.Profile != d.Profile || x.Catalog.SourceSHA256 != d.SourceSHA256 {
		t.Fatal("crossing graph/profile/source mismatch")
	}
	flyover, err := store.CreateRoad(ctx, a, "native-flyover-road-001", "Owned native flyover")
	if err != nil {
		t.Fatal(err)
	}
	for _, edge := range x.Catalog.Edges {
		if edge.OSMWay == "9001" {
			found := false
			for _, base := range d.Edges {
				found = found || base.ID == edge.ID && base.Level == 0
			}
			if !found {
				t.Fatal("crossing ground edge differs from original native curve")
			}
			continue
		}
		if edge.OSMWay != "9002" || edge.Level != 1 {
			t.Fatal("unexpected crossing source")
		}
		edge.RoadID = flyover.ResourceID
		d.Edges = append(d.Edges, edge)
	}
	return d
}
func runNativeCrossingPersistence(t *testing.T, ctx context.Context, admin *pgx.Conn, pool *pgxpool.Pool, a fixtureIdentity) {
	t.Helper()
	x, ok := readNativeCrossing(t)
	if !ok {
		t.Skip("native crossing not selected")
	}
	var raw []byte
	if err := admin.QueryRow(ctx, `SELECT canonical_document FROM routing.road_graph_catalogs WHERE graph_release=$1 AND profile_release=$2`, x.Catalog.Graph, x.Catalog.Profile).Scan(&raw); err != nil {
		t.Fatal(err)
	}
	var doc CatalogDocument
	if json.Unmarshal(raw, &doc) != nil {
		t.Fatal("combined crossing catalogue")
	}
	catalog := mustCatalog(t, doc)
	store := NewStore(pool, catalog)
	ground, flyover := x.Paths["ground"], x.Paths["flyover"]
	ground.CatalogSHA256 = catalog.Hash()
	flyover.CatalogSHA256 = catalog.Hash()
	if err := catalog.ValidatePath(ground); err != nil {
		t.Fatal(err)
	}
	if err := catalog.ValidatePath(flyover); err != nil {
		t.Fatal(err)
	}
	g, f := catalog.edges[ground.Spans[0].EdgeID], catalog.edges[flyover.Spans[0].EdgeID]
	if g.OSMWay != "9001" || g.Level != 0 || f.OSMWay != "9002" || f.Level != 1 || g.RoadID == f.RoadID || g.Segment == f.Segment {
		t.Fatal("graph crossing identity/level isolation")
	}
	var intersects bool
	geometry := func(e Edge) string {
		b, _ := json.Marshal(map[string]any{"type": "LineString", "coordinates": e.Shape})
		return string(b)
	}
	if err := admin.QueryRow(ctx, `SELECT public.ST_Intersects(public.ST_GeomFromGeoJSON($1::text),public.ST_GeomFromGeoJSON($2::text))`, geometry(g), geometry(f)).Scan(&intersects); err != nil || !intersects {
		t.Fatal("independent level crossing does not intersect", err)
	}
	span := flyover.Spans[0]
	sel, err := catalog.Resolve(Request{RoadID: f.RoadID, Scope: "interval", Direction: "selected", Method: "selected_edges", Confidence: 1000, Spans: []Span{span}, Anchors: [2]Point{pointAt(f, span.From), pointAt(f, span.To)}})
	if err != nil {
		t.Fatal(err)
	}
	saved, err := store.CreateSection(ctx, a, "native-flyover-section-001", sel)
	if err != nil {
		t.Fatal(err)
	}
	issuer, subject, _, _ := a.Authority()
	var previous string
	if err = admin.QueryRow(ctx, `SELECT role FROM routing.actor_authorities WHERE issuer=$1 AND subject=$2`, issuer, subject).Scan(&previous); err != nil {
		t.Fatal(err)
	}
	if _, err = admin.Exec(ctx, `UPDATE routing.actor_authorities SET role='publisher' WHERE issuer=$1 AND subject=$2`, issuer, subject); err != nil {
		t.Fatal(err)
	}
	defer admin.Exec(context.Background(), `UPDATE routing.actor_authorities SET role=$3 WHERE issuer=$1 AND subject=$2`, issuer, subject, previous)
	records := []string{}
	for i := 0; i < 2; i++ {
		input, err := metadata.DecodeRecord(strings.NewReader(fmt.Sprintf(`{"schema_version":1,"subject_kind":"road_section","subject_id":%q,"subject_revision":"1","attributes":{"flyover_only":true,"level":1,"claim":%d,"exact":0.12345678901234567890123456789},"sources":["independent-flyover-source-%d"]}`, saved.ResourceID, i, i)))
		if err != nil {
			t.Fatal(err)
		}
		record, err := store.PutMetadata(ctx, a, "", fmt.Sprintf("native-flyover-record-%03d", i), 0, input)
		if err != nil {
			t.Fatal(err)
		}
		if _, err = store.PublishMetadata(ctx, a, record.ResourceID, fmt.Sprintf("native-flyover-publish-%03d", i), 1, true); err != nil {
			t.Fatal(err)
		}
		records = append(records, record.ResourceID)
	}
	at := time.Now().UTC()
	beforeGround, err := store.Enrich(ctx, nil, ground, at, "")
	if err != nil || len(beforeGround.Items) != 0 {
		t.Fatal("flyover record transferred by geometric crossing", err, beforeGround)
	}
	beforeFlyover, err := store.Enrich(ctx, nil, flyover, at, "")
	if err != nil || len(beforeFlyover.Items) != 2 {
		t.Fatal("actual native flyover route metadata missing", err)
	}
	for _, item := range beforeFlyover.Items {
		if item.ID != records[0] && item.ID != records[1] {
			t.Fatal("unexpected crossing record")
		}
	}
	proof, _ := json.Marshal(map[string]any{"catalog": json.RawMessage(catalog.JSON()), "ground_path": ground, "flyover_path": flyover, "ground_edge": g, "flyover_edge": f, "geometrically_intersects": intersects, "flyover_records": records, "ground_enrichment": beforeGround, "flyover_enrichment": beforeFlyover, "flyover_section": saved.ResourceID, "scope": "Actual source9001/9002 native paths, exact graph/level groups, fixed-principal persisted metadata; no Java/source admission."})
	if out := os.Getenv("MAPS_ROAD_CROSSING_RESULTS"); out != "" {
		if err = os.WriteFile(filepath.Join(out, "crossing-native.json"), proof, 0600); err != nil {
			t.Fatal(err)
		}
	}
}

func runNativeCrossingRecovery(t *testing.T, ctx context.Context, pool *pgxpool.Pool) {
	t.Helper()
	dir := os.Getenv("MAPS_ROAD_CROSSING_RESULTS")
	if dir == "" {
		return
	}
	raw, err := os.ReadFile(filepath.Join(dir, "crossing-native.json"))
	if os.IsNotExist(err) {
		return
	}
	if err != nil {
		t.Fatal(err)
	}
	var proof struct {
		Catalog     CatalogDocument     `json:"catalog"`
		Ground      Path                `json:"ground_path"`
		Flyover     Path                `json:"flyover_path"`
		Records     []string            `json:"flyover_records"`
		FlyoverPage metadata.Enrichment `json:"flyover_enrichment"`
	}
	if json.Unmarshal(raw, &proof) != nil || len(proof.Records) != 2 {
		t.Fatal("native crossing recovery proof incomplete")
	}
	catalog := mustCatalog(t, proof.Catalog)
	var stored []byte
	if err = pool.QueryRow(ctx, `SELECT canonical_document FROM routing.road_graph_catalogs WHERE catalog_sha256=$1`, catalog.Hash()).Scan(&stored); err != nil || string(stored) != string(catalog.JSON()) {
		t.Fatal("native crossing catalogue changed after restart", err)
	}
	store := NewStore(pool, catalog)
	ground, err := store.Enrich(ctx, nil, proof.Ground, time.Now().UTC(), "")
	if err != nil {
		t.Fatal(err)
	}
	for _, item := range ground.Items {
		for _, id := range proof.Records {
			if item.ID == id {
				t.Fatal("native flyover record leaked after restart")
			}
		}
	}
	flyover, err := store.Enrich(ctx, nil, proof.Flyover, time.Now().UTC(), "")
	if err != nil || len(flyover.Items) != 2 {
		t.Fatal("native flyover records lost after restart", err)
	}
	flyover.At = ""
	proof.FlyoverPage.At = ""
	actual, _ := json.Marshal(flyover)
	expected, _ := json.Marshal(proof.FlyoverPage)
	if string(actual) != string(expected) {
		t.Fatal("native flyover provenance changed after restart")
	}
	t.Log("Native level-separated route metadata and exact catalogue preserved after database/process restart")
}
