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
	"mapsservice.local/maps/internal/platform/digest"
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
	b, _ := json.MarshalIndent(map[string]any{"corpus_sha256": digest.Hex(raw), "source_sha256": x.source, "index_release": x.index, "policy": EnglishPolicy, "variants": variants}, "", "  ")
	if e := os.WriteFile("/results/quality-observations.json", b, 0600); e != nil {
		t.Fatal(e)
	}
	t.Run("EnglishSameNameStateAndTypoUncertainty", func(t *testing.T) {
		svc := service
		svc.English = x
		srv := httptest.NewTLSServer(httpapi.NewTelemetry("spatial", &strings.Builder{}).Wrap(Handler(svc)))
		defer srv.Close()
		observations := []map[string]any{}
		for _, c := range []struct {
			query string
			ids   []string
		}{
			{"Shared Fixture Locality", []string{"osm:node:801", "osm:node:802"}},
			{"Shared Fixture Locality, Southern Fixture State", []string{"osm:node:801"}},
			{"Shared Fixture Locality, Northern Fixture State", []string{"osm:node:802"}},
			{"Shared Fixture Localty", []string{"osm:node:801", "osm:node:802"}},
		} {
			res, e := srv.Client().Get(srv.URL + "/api/v1/search?lang=en&limit=5&q=" + url.QueryEscape(c.query))
			if e != nil {
				t.Fatal(e)
			}
			var p Page
			e = json.NewDecoder(res.Body).Decode(&p)
			res.Body.Close()
			if e != nil || res.StatusCode != 200 || p.RankingPolicy != EnglishPolicy || len(p.Features) < len(c.ids) || p.Interpretation == nil || p.Interpretation.Ambiguity != "not_resolved" || p.Interpretation.AddressVerified || p.Interpretation.Confidence != "unassessed" {
				t.Fatal(c.query, p, e)
			}
			for i, id := range c.ids {
				f := p.Features[i]
				state := "Southern Fixture State"
				if id == "osm:node:802" {
					state = "Northern Fixture State"
				}
				if f.ID != id || f.Address["addr:state"] != state || f.Name == nil || *f.Name != "Shared Fixture Locality" || p.Release.SourceSHA != x.source || p.Release.Index != x.index {
					t.Fatal("source identity/state/ranking", c.query, p)
				}
			}
			observations = append(observations, map[string]any{"query": c.query, "expected_prefix": c.ids, "response": p})
		}
		// Unsupported caller location/role parameters cannot manufacture bias or
		// admission. The supported state bias is explicit source-qualified text.
		for _, extra := range []string{"&state=Other", "&lon=77.605&lat=28.605", "&role=admin"} {
			res, e := srv.Client().Get(srv.URL + "/api/v1/search?q=Shared+Test+Cafe" + extra)
			if e != nil {
				t.Fatal(e)
			}
			res.Body.Close()
			if res.StatusCode != 400 {
				t.Fatal("unsupported bias accepted", extra, res.StatusCode)
			}
		}
		raw, _ := json.MarshalIndent(observations, "", "  ")
		if e := os.WriteFile("/results/same-name-policy.json", raw, 0600); e != nil {
			t.Fatal(e)
		}
	})
	t.Run("ReverseAddressRuralWaterSourceTruth", func(t *testing.T) {
		srv := httptest.NewTLSServer(Handler(service))
		defer srv.Close()
		observations := []map[string]any{}
		// Literal fixtures are independent of returned/native ranking. Rural and
		// water queries carry no address: any result is nearest-source context.
		for _, c := range []struct {
			name, query string
			addressed   bool
		}{
			{"near-address", "lon=77.6&lat=12.98", true},
			{"unaddressed-rural-fixture", "lon=77.612&lat=28.612", false},
			{"inside-authored-pond", "lon=77.617&lat=28.617", false},
		} {
			res, e := srv.Client().Get(srv.URL + "/api/v1/reverse?" + c.query + "&lang=en")
			if e != nil {
				t.Fatal(e)
			}
			var p Page
			e = json.NewDecoder(res.Body).Decode(&p)
			res.Body.Close()
			if e != nil || res.StatusCode != 200 || p.Interpretation == nil || p.Interpretation.Method != "native_nearest_suitable_source" || p.Interpretation.AddressVerified || p.Interpretation.Confidence != "unassessed" || p.Release.SourceSHA != x.source || p.Release.Index != x.index {
				t.Fatal(c.name, "status", res.StatusCode, p, e)
			}
			if c.addressed && (len(p.Features) != 1 || p.Features[0].ID != "osm:node:101") {
				t.Fatal("address source oracle", p)
			}
			for _, f := range p.Features {
				allowed := map[string]map[string]string{
					"osm:node:101": {"addr:street": "Meridian Test Road", "addr:housenumber": "7"},
					"osm:node:510": {}, "osm:node:511": {"addr:housenumber": "11", "addr:street": "Northern Test Road", "addr:state": "Northern Fixture State"},
					"osm:node:602": {"addr:state": "Northern Fixture State"}, "osm:node:801": {"addr:state": "Southern Fixture State"}, "osm:node:802": {"addr:state": "Northern Fixture State"}, "osm:way:701": {}, "osm:node:100": {},
				}
				want, ok := allowed[f.ID]
				if !ok || len(f.Address) != len(want) {
					t.Fatal("unreviewed reverse identity/address", c.name, f)
				}
				for k, v := range want {
					if f.Address[k] != v {
						t.Fatal("invented reverse address", c.name, f)
					}
				}
			}
			observations = append(observations, map[string]any{"fixture": c.name, "response": p})
		}
		// There is one supported public detail policy; native zoom/provider
		// controls are not silently interpreted as an address-verification level.
		res, e := srv.Client().Get(srv.URL + "/api/v1/reverse?lon=77.6&lat=12.98&zoom=18")
		if e != nil {
			t.Fatal(e)
		}
		res.Body.Close()
		if res.StatusCode != 400 {
			t.Fatal("undeclared detail admitted")
		}
		raw, _ := json.MarshalIndent(observations, "", "  ")
		if e := os.WriteFile("/results/reverse-strata.json", raw, 0600); e != nil {
			t.Fatal(e)
		}
	})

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
