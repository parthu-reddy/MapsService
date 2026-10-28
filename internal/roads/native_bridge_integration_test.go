//go:build integration

package roads

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"os"
	"path/filepath"
	"testing"
)

func nativeBridgeInputs(t *testing.T) (CatalogDocument, []Path) {
	t.Helper()
	dir := os.Getenv("MAPS_NATIVE_ROAD_RESULTS")
	if dir == "" {
		t.Skip("native bridge input not selected")
	}
	read := func(n string) []byte {
		v, e := os.ReadFile(filepath.Join(dir, n))
		if e != nil {
			t.Fatal(e)
		}
		return v
	}
	var d CatalogDocument
	var paths []Path
	if json.Unmarshal(read("catalog.json"), &d) != nil || json.Unmarshal(read("paths.json"), &paths) != nil || len(d.Edges) != 2 || len(paths) != 2 || len(d.Edges[0].Shape) < 3 {
		t.Fatal("native inputs")
	}
	return d, paths
}
func runNativeBridgePersistence(t *testing.T, ctx context.Context, admin *pgx.Conn, pool *pgxpool.Pool, a fixtureIdentity) {
	t.Run("NativeCurvedCatalogPersistenceAndExactPathMatch", func(t *testing.T) {
		d, paths := nativeBridgeInputs(t)
		store := NewStore(pool, nil)
		road, e := store.CreateRoad(ctx, a, "native-curved-road-001", "Owned native curve")
		if e != nil {
			t.Fatal(e)
		}
		for i := range d.Edges {
			d.Edges[i].RoadID = road.ResourceID
		}
		if raw, err := os.ReadFile(filepath.Join(os.Getenv("MAPS_NATIVE_ROAD_RESULTS"), "breadth.json")); err == nil {
			var fixtures []struct {
				Name    string
				Catalog CatalogDocument
			}
			if json.Unmarshal(raw, &fixtures) != nil || len(fixtures) != 3 {
				t.Fatal("breadth catalogues")
			}
			for i, f := range fixtures {
				if f.Catalog.Graph != d.Graph || f.Catalog.Profile != d.Profile || f.Catalog.SourceSHA256 != d.SourceSHA256 {
					t.Fatal("breadth context drift")
				}
				road, err := store.CreateRoad(ctx, a, fmt.Sprintf("native-breadth-road-%02d", i), f.Name)
				if err != nil {
					t.Fatal(err)
				}
				for _, edge := range f.Catalog.Edges {
					edge.RoadID = road.ResourceID
					d.Edges = append(d.Edges, edge)
				}
			}
		}
		d = appendCrossingCatalog(t, ctx, store, a, d)
		c := mustCatalog(t, d)
		store = NewStore(pool, c)
		if _, e = admin.Exec(ctx, `INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES($1,$2,$3,$4)`, d.Graph, d.Profile, c.Hash(), c.JSON()); e != nil {
			t.Fatal(e)
		}
		p := paths[0]
		p.CatalogSHA256 = c.Hash()
		span := p.Spans[0]
		edge := c.edges[span.EdgeID]
		selection := resolve(t, c, Request{RoadID: road.ResourceID, Scope: "interval", Direction: "selected", Method: "selected_edges", Confidence: 1000, Spans: []Span{span}, Anchors: [2]Point{pointAt(edge, span.From), pointAt(edge, span.To)}})
		if selection.State() != "matched" {
			t.Fatal("native anchors")
		}
		created, e := store.CreateSection(ctx, a, "native-curved-section-01", selection)
		if e != nil {
			t.Fatal(e)
		}
		saved, e := store.ReadSection(ctx, a, created.ResourceID, 0)
		if e != nil || !bytes.Equal(saved.Selection.JSON(), selection.JSON()) {
			t.Fatal("native persistence", e)
		}
		matches, e := c.Match(saved.Selection, p)
		if e != nil || len(matches) != 1 || matches[0].From != span.From || matches[0].To != span.To {
			t.Fatal(matches, e)
		}
		reverse := paths[1]
		reverse.CatalogSHA256 = c.Hash()
		matches, e = c.Match(saved.Selection, reverse)
		if e != nil || len(matches) != 0 {
			t.Fatal("reverse leaked", matches, e)
		}
		seed, _ := json.Marshal(map[string]any{"catalog": json.RawMessage(c.JSON()), "section": created.ResourceID, "selection": json.RawMessage(selection.JSON()), "path": p})
		if _, e = admin.Exec(ctx, `INSERT INTO routing.engineering_fixtures(id,source_kind,label,revision,geom,private_value) VALUES('00000000-0000-4000-8000-000000000123','synthetic','owned-native-curve-restart',1,public.ST_GeomFromText('LINESTRING(77 12,77.001 12)',4326),$1::jsonb)`, string(seed)); e != nil {
			t.Fatal(e)
		}
	})
	if _, err := os.Stat(filepath.Join(os.Getenv("MAPS_NATIVE_ROAD_RESULTS"), "breadth.json")); err == nil {
		t.Run("NativeBreadthCatalogPersistenceAndExactPathMatch", func(t *testing.T) {
			runNativeBreadthPersistence(t, ctx, admin, pool, a)
		})
	}
	if _, ok := readNativeCrossing(t); ok {
		t.Run("NativeLevelSeparatedCrossingEnrichment", func(t *testing.T) { runNativeCrossingPersistence(t, ctx, admin, pool, a) })
	}
	t.Run("NativeCurvedBindingCorrectionAndRecovery", func(t *testing.T) { runNativeCurvedCorrections(t, ctx, admin, pool, a) })
}

type breadthStored struct {
	Catalog   CatalogDocument
	Section   string
	Selection json.RawMessage
	Path      Path
}

func runNativeBreadthPersistence(t *testing.T, ctx context.Context, admin *pgx.Conn, pool *pgxpool.Pool, a fixtureIdentity) {
	t.Helper()
	raw, err := os.ReadFile(filepath.Join(os.Getenv("MAPS_NATIVE_ROAD_RESULTS"), "breadth.json"))
	var fixtures []struct {
		Name    string          `json:"name"`
		Catalog CatalogDocument `json:"catalog"`
		Paths   []Path          `json:"paths"`
	}
	if err != nil || json.Unmarshal(raw, &fixtures) != nil || len(fixtures) != 3 {
		t.Fatal("breadth inputs", err)
	}
	seeds := []breadthStored{}
	for i, f := range fixtures {
		if len(f.Paths) != 1 || len(f.Paths[0].Spans) == 0 {
			t.Fatal("native breadth path absent")
		}
		// One trusted catalogue per graph/profile: reuse the combined fixture,
		// rather than registering conflicting partial catalogues for each road.
		var catalogRaw []byte
		if err := pool.QueryRow(ctx, `SELECT canonical_document FROM routing.road_graph_catalogs WHERE graph_release=$1 AND profile_release=$2`, f.Catalog.Graph, f.Catalog.Profile).Scan(&catalogRaw); err != nil {
			t.Fatal(err)
		}
		var combined CatalogDocument
		if json.Unmarshal(catalogRaw, &combined) != nil {
			t.Fatal("combined catalogue")
		}
		c := mustCatalog(t, combined)
		p := f.Paths[0]
		p.CatalogSHA256 = c.Hash()
		span := p.Spans[0]
		sel := resolve(t, c, request(c, span))
		if sel.State() != "matched" {
			t.Fatal("breadth anchors")
		}
		store := NewStore(pool, c)
		created, err := store.CreateSection(ctx, a, fmt.Sprintf("native-breadth-section-%02d", i), sel)
		if err != nil {
			t.Fatal(err)
		}
		read, err := store.ReadSection(ctx, a, created.ResourceID, 0)
		if err != nil || !bytes.Equal(read.Selection.JSON(), sel.JSON()) {
			t.Fatal("breadth canonical persistence", err)
		}
		match, err := c.Match(read.Selection, p)
		if err != nil || len(match) != 1 || match[0].From != span.From || match[0].To != span.To {
			t.Fatal(match, err)
		}
		seeds = append(seeds, breadthStored{combined, created.ResourceID, sel.JSON(), p})
	}
	raw, _ = json.Marshal(seeds)
	if _, err := admin.Exec(ctx, `INSERT INTO routing.engineering_fixtures(id,source_kind,label,revision,geom,private_value) VALUES('00000000-0000-4000-8000-000000000124','synthetic','owned-native-breadth-restart',1,public.ST_GeomFromText('LINESTRING(77 12,77.001 12)',4326),$1::jsonb)`, string(raw)); err != nil {
		t.Fatal(err)
	}
}
func runNativeBridgeRecovery(t *testing.T, ctx context.Context, pool *pgxpool.Pool, a fixtureIdentity) {
	if os.Getenv("MAPS_NATIVE_ROAD_RESULTS") == "" {
		return
	}
	runNativeCurvedCorrectionRecovery(t, ctx, pool, a)
	var raw []byte
	if e := pool.QueryRow(ctx, `SELECT private_value::text FROM routing.engineering_fixtures WHERE id='00000000-0000-4000-8000-000000000123'`).Scan(&raw); e != nil {
		t.Fatal(e)
	}
	var seed struct {
		Catalog   CatalogDocument
		Section   string
		Selection json.RawMessage
		Path      Path
	}
	if json.Unmarshal(raw, &seed) != nil {
		t.Fatal("seed")
	}
	c := mustCatalog(t, seed.Catalog)
	store := NewStore(pool, c)
	saved, e := store.ReadSection(ctx, a, seed.Section, 0)
	if e != nil {
		t.Fatal(e)
	}
	// JSONB seed changes whitespace/order. Real canonical bytes remain self-hashed
	// by ReadSection; compare the independently retained semantic selection too.
	var left, right any
	json.Unmarshal(seed.Selection, &left)
	json.Unmarshal(saved.Selection.JSON(), &right)
	l, _ := json.Marshal(left)
	r, _ := json.Marshal(right)
	if !bytes.Equal(l, r) {
		t.Fatal("native selection lost after restart")
	}
	m, e := c.Match(saved.Selection, seed.Path)
	if e != nil || len(m) != 1 {
		t.Fatal("native match lost after restart", m, e)
	}
	if _, err := os.Stat(filepath.Join(os.Getenv("MAPS_NATIVE_ROAD_RESULTS"), "breadth.json")); err != nil {
		return
	}
	if err := pool.QueryRow(ctx, `SELECT private_value::text FROM routing.engineering_fixtures WHERE id='00000000-0000-4000-8000-000000000124'`).Scan(&raw); err != nil {
		t.Fatal(err)
	}
	var seeds []breadthStored
	if json.Unmarshal(raw, &seeds) != nil || len(seeds) != 3 {
		t.Fatal("breadth restart seed")
	}
	for _, seed := range seeds {
		c := mustCatalog(t, seed.Catalog)
		read, err := NewStore(pool, c).ReadSection(ctx, a, seed.Section, 0)
		if err != nil {
			t.Fatal(err)
		}
		var before, after any
		json.Unmarshal(seed.Selection, &before)
		json.Unmarshal(read.Selection.JSON(), &after)
		left, _ := json.Marshal(before)
		right, _ := json.Marshal(after)
		match, err := c.Match(read.Selection, seed.Path)
		if !bytes.Equal(left, right) || err != nil || len(match) != 1 {
			t.Fatal("breadth restart changed", err)
		}
	}
}
