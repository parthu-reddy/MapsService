//go:build integration

package roads

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/digest"
)

type curvedCorrectionSeed struct {
	Catalog                                                   CatalogDocument
	Section, Record, SourceSHA256, TargetSHA256, RecordSHA256 string
}

func runNativeCurvedCorrections(t *testing.T, ctx context.Context, admin *pgx.Conn, pool *pgxpool.Pool, a fixtureIdentity) {
	t.Helper()
	exec := func(sql string, args ...any) {
		t.Helper()
		if _, e := admin.Exec(ctx, sql, args...); e != nil {
			t.Fatal(e)
		}
	}
	count := func() string {
		t.Helper()
		var out string
		if e := pool.QueryRow(ctx, `SELECT (SELECT count(*) FROM routing.road_section_revisions)||'|'||(SELECT count(*) FROM routing.road_rebinding_reviews)||'|'||(SELECT count(*) FROM routing.permission_events)||'|'||(SELECT count(*) FROM routing.mutation_receipts)||'|'||(SELECT count(*) FROM routing.mutation_outbox)`).Scan(&out); e != nil {
			t.Fatal(e)
		}
		return out
	}
	d, _ := nativeBridgeInputs(t)
	road, e := NewStore(pool, nil).CreateRoad(ctx, a, "curved-correction-road", "Owned native correction")
	if e != nil {
		t.Fatal(e)
	}
	// Native geometry is retained; these graph aliases model the domain review
	// boundary only, not a newly built engine graph or operator upgrade.
	d.Graph = "native-correction-source"
	for i := range d.Edges {
		d.Edges[i].RoadID = road.ResourceID
	}
	source := mustCatalog(t, d)
	install := func(c *Catalog) {
		exec(`INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) VALUES($1,$2,$3,$4)`, c.doc.Graph, c.doc.Profile, c.hash, c.raw)
	}
	install(source)
	edge := d.Edges[0].ID
	original := resolve(t, source, request(source, Span{edge, 0, FractionScale}))
	s := NewStore(pool, source)
	section, e := s.CreateSection(ctx, a, "curved-correction-section", original)
	if e != nil {
		t.Fatal(e)
	}
	document, e := metadata.DecodeRecord(strings.NewReader(fmt.Sprintf(`{"schema_version":1,"subject_kind":"road_section","subject_id":%q,"subject_revision":"1","attributes":{"exact":0.123456789012345678901,"null":null},"sources":["owned native geometry fixture"]}`, section.ResourceID)))
	if e != nil {
		t.Fatal(e)
	}
	record, e := s.PutMetadata(ctx, a, "", "curved-correction-record", 0, document)
	if e != nil {
		t.Fatal(e)
	}
	record, e = s.PublishMetadata(ctx, a, record.ResourceID, "curved-correction-publish", 1, true)
	if e != nil {
		t.Fatal(e)
	}
	var shortcut CatalogDocument
	if json.Unmarshal(source.JSON(), &shortcut) != nil {
		t.Fatal("catalog clone")
	}
	shortcut.Graph = "native-correction-shortcut"
	for i := range shortcut.Edges {
		shortcut.Edges[i].Shape = nil
	}
	bad := mustCatalog(t, shortcut)
	install(bad)
	candidate := request(bad, Span{edge, 0, FractionScale})
	before := count()
	if _, e = NewStore(pool, bad).ReviewRebinding(ctx, a, section.ResourceID, "curved-correction-refuse", 1, "accept", "Same endpoints must not approve a shortcut", &candidate); !errors.Is(e, ErrReview) {
		t.Fatal("native curve shortcut accepted", e)
	}
	if count() != before {
		t.Fatal("refused curve changed effects")
	}
	var next CatalogDocument
	if json.Unmarshal(source.JSON(), &next) != nil {
		t.Fatal("catalog clone")
	}
	next.Graph = "native-correction-preserved"
	target := mustCatalog(t, next)
	install(target)
	s2 := NewStore(pool, target)
	candidate = request(target, Span{edge, 0, FractionScale})
	reviewed, e := s2.ReviewRebinding(ctx, a, section.ResourceID, "curved-correction-accept", 1, "accept", "Explicit unchanged native curve review", &candidate)
	if e != nil || reviewed.Revision != 2 {
		t.Fatal("native curve review", e)
	}
	for _, store := range []Store{s, s2} {
		page, e := store.Enrich(ctx, nil, path(store.catalog, Span{edge, 0, FractionScale}), time.Now(), "")
		if e != nil || len(page.Items) != 0 {
			t.Fatal("old publication survived graph review", e)
		}
	}
	corrected, e := s2.CorrectMetadataBinding(ctx, a, record.ResourceID, "curved-correction-bind", 2, 2, "Preserve exact native curve content")
	if e != nil {
		t.Fatal(e)
	}
	page, e := s2.Enrich(ctx, nil, path(target, Span{edge, 0, FractionScale}), time.Now(), "")
	if e != nil || len(page.Items) != 0 {
		t.Fatal("corrected draft leaked", e)
	}
	_, e = s2.PublishMetadata(ctx, a, record.ResourceID, "curved-correction-republish", corrected.Revision, true)
	if e != nil {
		t.Fatal(e)
	}
	head, e := s2.ReadSection(ctx, a, section.ResourceID, 0)
	if e != nil {
		t.Fatal(e)
	}
	current, e := (roadEditor{s2}).GetRevision(ctx, a, record.ResourceID, 0)
	if e != nil {
		t.Fatal(e)
	}
	seed, _ := json.Marshal(curvedCorrectionSeed{next, section.ResourceID, record.ResourceID, digest.Hex(original.JSON()), digest.Hex(head.Selection.JSON()), digest.Hex(current.Document.JSON())})
	exec(`INSERT INTO routing.engineering_fixtures(id,source_kind,label,revision,geom,private_value) VALUES('00000000-0000-4000-8000-000000000125','synthetic','native-curve-correction-restart',1,public.ST_GeomFromText('LINESTRING(77 12,77.001 12)',4326),$1::jsonb)`, string(seed))
	runNativeCurvedCorrectionRecovery(t, ctx, pool, a)
}

func runNativeCurvedCorrectionRecovery(t *testing.T, ctx context.Context, pool *pgxpool.Pool, a fixtureIdentity) {
	t.Helper()
	var raw []byte
	if e := pool.QueryRow(ctx, `SELECT private_value::text FROM routing.engineering_fixtures WHERE id='00000000-0000-4000-8000-000000000125'`).Scan(&raw); e != nil {
		t.Fatal(e)
	}
	var seed curvedCorrectionSeed
	if json.Unmarshal(raw, &seed) != nil {
		t.Fatal("curve recovery seed")
	}
	c := mustCatalog(t, seed.Catalog)
	s := NewStore(pool, c)
	source, e := s.ReadSection(ctx, a, seed.Section, 1)
	if e != nil || digest.Hex(source.Selection.JSON()) != seed.SourceSHA256 {
		t.Fatal("native source history changed", e)
	}
	target, e := s.ReadSection(ctx, a, seed.Section, 0)
	if e != nil || target.Revision != 2 || digest.Hex(target.Selection.JSON()) != seed.TargetSHA256 {
		t.Fatal("native reviewed curve changed", e)
	}
	record, e := (roadEditor{s}).GetRevision(ctx, a, seed.Record, 0)
	if e != nil || digest.Hex(record.Document.JSON()) != seed.RecordSHA256 || !bytes.Contains(record.Document.JSON(), []byte(`0.123456789012345678901`)) {
		t.Fatal("native corrected content changed", e)
	}
	edge := c.doc.Edges[0].ID
	page, e := s.Enrich(ctx, nil, path(c, Span{edge, 0, FractionScale}), time.Now(), "")
	if e != nil || len(page.Items) != 1 || page.Items[0].ID != seed.Record {
		t.Fatal("native corrected projection changed", e)
	}
}
