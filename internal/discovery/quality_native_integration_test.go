//go:build integration

package discovery

import (
	"context"
	"encoding/json"
	"net/http/httptest"
	"net/url"
	"os"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/httpapi"
)

func testNativeEnglish(t *testing.T, ctx context.Context, input *ingestion.OSM, index *os.Root, service Service) {
	x, e := NewEnglishIndex(ctx, input, index)
	if e != nil {
		t.Fatal(e)
	}
	var corpus struct {
		Cases []struct {
			ID    string `json:"id"`
			Query string `json:"query"`
		} `json:"cases"`
	}
	raw, e := os.ReadFile("/acquired/english-corpus.json")
	if e != nil || json.Unmarshal(raw, &corpus) != nil {
		t.Fatal(e)
	}
	variants := map[string][]map[string]any{}
	for _, variant := range []string{"native", "english"} {
		svc := service
		if variant == "english" {
			svc.English = x
		}
		var logs strings.Builder
		srv := httptest.NewTLSServer(httpapi.NewTelemetry("spatial", &logs).Wrap(Handler(svc)))
		t.Run("EnglishCorpusCapture-"+variant, func(t *testing.T) {
			for _, c := range corpus.Cases {
				res, e := srv.Client().Get(srv.URL + "/api/v1/search?lang=en&limit=5&q=" + url.QueryEscape(c.Query))
				if e != nil {
					t.Fatal(e)
				}
				var body map[string]any
				e = json.NewDecoder(res.Body).Decode(&body)
				res.Body.Close()
				if e != nil {
					t.Fatal(e)
				}
				if res.Header.Get("Cache-Control") != "private, no-store" || res.StatusCode >= 500 {
					t.Fatal(c.ID, res.StatusCode, body)
				}
				variants[variant] = append(variants[variant], map[string]any{"id": c.ID, "status": res.StatusCode, "body": body})
			}
			for _, s := range []string{"Meridian", "Library", "77.6", "012345", "Shared", "Unlisted"} {
				if strings.Contains(logs.String(), s) {
					t.Fatal("query/location in ordinary telemetry")
				}
			}
		})
		srv.Close()
	}
	b, _ := json.MarshalIndent(map[string]any{"corpus_sha256": ingestion.Digest(raw), "source_sha256": x.source, "index_release": x.index, "policy": EnglishPolicy, "variants": variants}, "", "  ")
	if e := os.WriteFile("/results/quality-observations.json", b, 0600); e != nil {
		t.Fatal(e)
	}
	t.Run("EnglishSourceContextCoverageAndNoNativeBypass", func(t *testing.T) {
		v, e := service.Store.geocode(ctx, service.Native, "Outside Test Cafe", nil, 50)
		if e != nil {
			t.Fatal(e)
		}
		v, e = service.Store.english(ctx, x, v.(Page), "Outside Test Cafe", 5)
		if e != nil || len(v.(Page).Features) != 0 {
			t.Fatal(v, e)
		}
		bad := *x
		bad.source = strings.Repeat("a", 64)
		_, e = service.Store.english(ctx, &bad, Page{Release: Release{SourceSHA: x.source, PreparedSHA: x.prepared, Index: x.index}}, "Meridian Test Library", 5)
		code(t, e, "SOURCE_CONTEXT_MISMATCH")
		svc := service
		svc.English = x
		svc.Native = Native{}
		_, e = svc.Search(ctx, "Meridian Test Libary", 5)
		code(t, e, "SEARCH_UNAVAILABLE")
		cancelled, cancel := context.WithCancel(ctx)
		cancel()
		_, e = service.Store.english(cancelled, x, Page{Release: Release{SourceSHA: x.source, PreparedSHA: x.prepared, Index: x.index}}, "Meridian Test Library", 5)
		if e == nil {
			t.Fatal("cancelled candidate query succeeded")
		}
	})
}
