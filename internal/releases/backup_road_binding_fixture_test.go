//go:build integration

package releases

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"os"
	"reflect"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/recoveryfence"
	"mapsservice.local/maps/internal/roads"
)

const bindingGraphA = "backup-road-binding-A"
const bindingGraphB = "backup-road-binding-B"
const bindingProfile = "backup-road-profile"
const bindingEdge = "9007199254740993"

type backupRoadBinding struct {
	Section       string `json:"section_id"`
	Record        string `json:"metadata_id"`
	OriginalRoad  string `json:"original_road_id"`
	UnrelatedRoad string `json:"unrelated_road_id"`
	SelectionHash string `json:"original_selection_sha256"`
}

func backupBindingCatalogue(t *testing.T, graph, road string) *roads.Catalog {
	t.Helper()
	geometry := [2]roads.Point{{77, 12}, {77.001, 12}}
	if graph == bindingGraphB {
		geometry = [2]roads.Point{{77, 12.002}, {77.001, 12.002}}
	}
	catalog, err := roads.NewCatalog(roads.CatalogDocument{
		Schema: 1, Graph: graph, Profile: bindingProfile, SourceSHA256: digest.Hex([]byte(graph)),
		Edges: []roads.Edge{{ID: bindingEdge, Segment: graph + "-segment", RoadID: road, Forward: true,
			Carriageway: "east", Geometry: geometry, Nodes: [2]string{"a", "b"}}},
	})
	if err != nil {
		t.Fatal("owned road catalogue unavailable")
	}
	return catalog
}

func backupBindingPool(t *testing.T, ctx context.Context) *pgxpool.Pool {
	t.Helper()
	pool, err := pgxpool.New(ctx, dsn(t, "routing"))
	if err != nil {
		t.Fatal("routing pool unavailable")
	}
	t.Cleanup(pool.Close)
	return pool
}

func applyBackupRoadBindingFixture(t *testing.T, ctx context.Context, admin *pgx.Conn, phase string) *backupRoadBinding {
	t.Helper()
	pool := backupBindingPool(t, ctx)
	owner := backupPublisher()
	register := func(graph, road string) *roads.Catalog {
		t.Helper()
		catalog := backupBindingCatalogue(t, graph, road)
		if _, err := admin.Exec(ctx, "INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES($1,$2,$3,$4)", graph, bindingProfile, catalog.Hash(), catalog.JSON()); err != nil {
			t.Fatal("owned road catalogue registration failed")
		}
		return catalog
	}
	if phase == "A" {
		store := roads.NewStore(pool, nil)
		road, err := store.CreateRoad(ctx, owner, "backup-binding-road-A", "Original fixture road")
		if err != nil {
			t.Fatal("original fixture road unavailable")
		}
		other, err := store.CreateRoad(ctx, owner, "backup-binding-road-B", "Unrelated fixture road")
		if err != nil {
			t.Fatal("unrelated fixture road unavailable")
		}
		catalog := register(bindingGraphA, road.ResourceID)
		store = roads.NewStore(pool, catalog)
		selection, err := catalog.Resolve(roads.Request{
			RoadID: road.ResourceID, Scope: "interval", Direction: "selected", Method: "selected_edges", Confidence: 1000,
			Spans: []roads.Span{{EdgeID: bindingEdge, From: 0, To: roads.FractionScale}}, Anchors: [2]roads.Point{{77, 12}, {77.001, 12}},
		})
		if err != nil {
			t.Fatal("original road selection failed")
		}
		section, err := store.CreateSection(ctx, owner, "backup-binding-section-A", selection)
		if err != nil {
			t.Fatal("original road section unavailable")
		}
		raw := fmt.Sprintf(`{"schema_version":1,"subject_kind":"road_section","subject_id":%q,"subject_revision":"1","attributes":{"kind":"owned binding fixture","exact":0.123456789012345678901}}`, section.ResourceID)
		doc, err := metadata.DecodeRecord(strings.NewReader(raw))
		if err != nil {
			t.Fatal("authored binding metadata invalid")
		}
		record, err := store.PutMetadata(ctx, owner, "", "backup-binding-metadata-A", 0, doc)
		if err != nil {
			t.Fatal("authored binding metadata write failed")
		}
		record, err = store.PublishMetadata(ctx, owner, record.ResourceID, "backup-binding-publish-A", record.Revision, true)
		if err != nil || record.Revision != 2 {
			t.Fatal("authored binding metadata publication failed")
		}
		proof := &backupRoadBinding{section.ResourceID, record.ResourceID, road.ResourceID, other.ResourceID, digest.Hex(selection.JSON())}
		verifyBackupRoadBinding(t, ctx, pool, proof, phase)
		return proof
	}
	proof := backupSecurityCheckpoint(t).RoadBinding
	if proof == nil {
		t.Fatal("original binding checkpoint missing")
	}
	catalog := register(bindingGraphB, proof.UnrelatedRoad)
	reviewed, err := roads.NewStore(pool, catalog).ReviewRebinding(ctx, owner, proof.Section, "backup-binding-quarantine-B", 1, "quarantine", "New graph reuses an edge ID on another physical road", nil)
	if err != nil || reviewed.Revision != 2 {
		t.Fatal("binding quarantine was not acknowledged")
	}
	verifyBackupRoadBinding(t, ctx, pool, proof, phase)
	return proof
}

func verifyBackupRoadBinding(t *testing.T, ctx context.Context, pool *pgxpool.Pool, proof *backupRoadBinding, phase string) {
	t.Helper()
	owner := backupPublisher()
	_, viewer := backupSecurityActors()
	original := backupBindingCatalogue(t, bindingGraphA, proof.OriginalRoad)
	other := backupBindingCatalogue(t, bindingGraphB, proof.UnrelatedRoad)
	originalStore, otherStore := roads.NewStore(pool, original), roads.NewStore(pool, other)
	historical, err := originalStore.ReadSection(ctx, owner, proof.Section, 1)
	if err != nil || historical.Selection.Graph() != bindingGraphA || historical.Selection.State() != "matched" || digest.Hex(historical.Selection.JSON()) != proof.SelectionHash {
		t.Fatal("original compatible binding bytes changed")
	}
	current, err := originalStore.ReadSection(ctx, owner, proof.Section, 0)
	if err != nil || current.Selection.Graph() != bindingGraphA {
		t.Fatal("current binding lost its exact source graph")
	}
	wantRevision, wantState, wantEnrichment := int64(1), "matched", 1
	if phase == "B" {
		wantRevision, wantState, wantEnrichment = 2, "review_required", 0
	}
	if current.Revision != wantRevision || current.Selection.State() != wantState {
		t.Fatal("restored binding lifecycle incorrect")
	}
	if _, err = originalStore.ReadSection(ctx, viewer, proof.Section, 1); !errors.Is(err, access.ErrNotFound) {
		t.Fatal("unrelated principal can read protected road history")
	}
	export, err := originalStore.ExportMetadata(ctx, owner, proof.Record, "backup-binding-export")
	if err != nil {
		t.Fatalf("owner road export unavailable: %T", err)
	}
	var exported, originalBinding any
	exportDecoder := json.NewDecoder(bytes.NewReader(export.Context()))
	exportDecoder.UseNumber()
	originalDecoder := json.NewDecoder(bytes.NewReader(historical.Selection.JSON()))
	originalDecoder.UseNumber()
	if exportDecoder.Decode(&exported) != nil || originalDecoder.Decode(&originalBinding) != nil || !reflect.DeepEqual(exported, originalBinding) {
		t.Fatal("road export lost the original reviewed binding")
	}
	if _, err = originalStore.ExportMetadata(ctx, viewer, proof.Record, "backup-binding-export"); !errors.Is(err, access.ErrNotFound) && !errors.Is(err, access.ErrDenied) {
		t.Fatal("unrelated principal can export protected road binding")
	}
	route := roads.Path{ID: "backup-path", Revision: "checkpoint", Graph: bindingGraphA, Profile: bindingProfile, CatalogSHA256: original.Hash(), Spans: []roads.Span{{EdgeID: bindingEdge, From: 0, To: roads.FractionScale}}}
	page, err := originalStore.Enrich(ctx, nil, route, time.Now(), "")
	if err != nil || len(page.Items) != wantEnrichment || wantEnrichment == 1 && page.Items[0].ID != proof.Record {
		t.Fatal("route enrichment differs from reviewed checkpoint lifecycle")
	}
	route.Graph, route.CatalogSHA256 = bindingGraphB, other.Hash()
	page, err = otherStore.Enrich(ctx, nil, route, time.Now(), "")
	if err != nil || len(page.Items) != 0 {
		t.Fatal("different physical road inherited metadata through a reused edge ID")
	}
}

func TestNativeBackupRoadBinding(t *testing.T) {
	if os.Getenv("MAPS_BACKUP_ROAD_BINDING_FIXTURE") != "owned" {
		t.Skip("requires opt-in physical road binding fixture")
	}
	ctx, _ := backupAdmin(t)
	phase := os.Getenv("MAPS_BACKUP_PHASE")
	raw, err := os.ReadFile(os.Getenv("MAPS_BACKUP_CHECKPOINT"))
	var checkpoint backupCheckpoint
	if err != nil || json.Unmarshal(raw, &checkpoint) != nil || checkpoint.RoadBinding == nil || checkpoint.Phase != phase || phase != "A" && phase != "B" {
		t.Fatal("named binding checkpoint unavailable")
	}
	proof := checkpoint.RoadBinding
	pool := backupBindingPool(t, ctx)
	store := roads.NewStore(pool, backupBindingCatalogue(t, bindingGraphA, proof.OriginalRoad))
	owner := backupPublisher()
	calls := 0
	next := roads.Handler(store, func(*http.Request) access.Identity { calls++; return owner })
	fence, err := recoveryfence.New([]recoveryfence.Scope{recoveryfence.Roads}, 64<<10, 2, nil)
	if err != nil {
		t.Fatal("road fence unavailable")
	}
	defer fence.Close()
	w := httptest.NewRecorder()
	fence.Handler(recoveryfence.Roads, next).ServeHTTP(w, httptest.NewRequest(http.MethodGet, "/api/v1/roads/sections/"+proof.Section, nil))
	if w.Code != 503 || calls != 0 || strings.Contains(w.Body.String(), proof.Section) {
		t.Fatal("closed road scope reached the private resolver")
	}
	verifyBackupRoadBinding(t, ctx, pool, proof, phase)
	t.Logf("physical graph binding verified phase=%s historical_sha256=%s", phase, proof.SelectionHash)
}
