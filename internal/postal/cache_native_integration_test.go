//go:build integration

package postal

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/platform/server"
)

type measuredCache struct {
	Cache
	hits   atomic.Int32
	poison atomic.Bool
	mu     sync.Mutex
	keys   map[string]bool
}

func (c *measuredCache) Get(ctx context.Context, k string) ([]byte, error) {
	c.mu.Lock()
	if c.keys == nil {
		c.keys = map[string]bool{}
	}
	c.keys[k] = true
	c.mu.Unlock()
	b, e := c.Cache.Get(ctx, k)
	if c.poison.Load() {
		return []byte("unsigned corrupt cache"), nil
	}
	if len(b) > 0 && e == nil {
		c.hits.Add(1)
	}
	return b, e
}
func runCacheNative(t *testing.T, ctx context.Context, admin *pgx.Conn, pool *pgxpool.Pool, original *Store) {
	suite := t
	const a = "00000000-0000-4000-8000-000000000701"
	const b = "00000000-0000-4000-8000-000000000702"
	must := func(q string, args ...any) {
		t.Helper()
		if _, e := admin.Exec(ctx, q, args...); e != nil {
			t.Fatal(e)
		}
	}
	password, e := os.ReadFile("/secrets/cache_password")
	if e != nil {
		t.Fatal(e)
	}
	redis, e := NewRedisCache("cache:6379", "", strings.TrimSpace(string(password)), nil, true)
	if e != nil {
		t.Fatal(e)
	}
	measured := &measuredCache{Cache: redis}
	key := bytes.Repeat([]byte{7}, 32)
	cached, _ := original.WithCache(measured, key)
	h := Handler(cached)
	srv := httptest.NewTLSServer(server.Handler("spatial", h))
	defer srv.Close()
	client := srv.Client()
	base := "/api/v1/countries/IN/postal-codes/"
	rows := []map[string]any{}
	request := func(path string, status int, code string) map[string]any {
		t.Helper()
		resp, e := client.Get(srv.URL + path)
		if e != nil {
			t.Fatal(e)
		}
		defer resp.Body.Close()
		var data map[string]any
		if json.NewDecoder(resp.Body).Decode(&data) != nil {
			t.Fatal("invalid JSON")
		}
		rows = append(rows, map[string]any{"path": path, "status": resp.StatusCode, "body": data, "cache_control": resp.Header.Get("Cache-Control"), "content_type": resp.Header.Get("Content-Type"), "etag": resp.Header.Get("ETag"), "request_id": resp.Header.Get("X-Request-ID")})
		if resp.StatusCode != status {
			t.Fatalf("path %s status %d body %v", path, resp.StatusCode, data)
		}
		if code != "" && data["error"].(map[string]any)["code"] != code {
			t.Fatal(data)
		}
		if code == "RELEASE_MISMATCH" {
			message := data["error"].(map[string]any)["message"].(string)
			if !strings.Contains(message, "release") || !strings.Contains(message, "boundary") || !strings.Contains(message, "cursor") {
				t.Fatal("release mismatch omitted safe context/remedy")
			}
		}
		return data
	}
	// The graph is a test-only precomputed read fixture; topology construction is
	// independently exercised by P07-W02. W03 never mutates it.
	must(`INSERT INTO spatial.postal_relationships VALUES($1,'123456','567890','POINT_CONTACT',0)`, a)
	t.Run("SeededColdWarmHotspotGeographicDistributions", func(t *testing.T) {
		cacheVariantDistributions(t, ctx, measured, redis, request, base)
	})
	t.Run("W03WarmColdCacheDownAndPoisonFallback", func(t *testing.T) {
		cold := request(base+"123456/neighbors?include_corners=true", 200, "")
		before := measured.hits.Load()
		warm := request(base+"123456/neighbors?include_corners=true", 200, "")
		if digest(cold) != digest(warm) || measured.hits.Load() <= before {
			t.Fatal("cache not used or semantic drift")
		}
		measured.poison.Store(true)
		poison := request(base+"123456/neighbors?include_corners=true", 200, "")
		measured.poison.Store(false)
		if digest(cold) != digest(poison) {
			t.Fatal("poisoned data accepted")
		}
		duringOutage, afterRefill := prepareCacheSecurity(t, ctx, admin, pool, srv, base+"123456/neighbors?include_corners=true")
		control(t, "cache-down")
		duringOutage()
		down := request(base+"123456/neighbors?include_corners=true", 200, "")
		if digest(cold) != digest(down) {
			t.Fatal("cache-down changed response")
		}
		control(t, "cache-up")
		restored := request(base+"123456/neighbors?include_corners=true", 200, "")
		if digest(cold) != digest(restored) {
			t.Fatal("cache recovery drift")
		}
		afterRefill()
	})
	t.Run("W03ColdBurstReducedDatabaseCapacityAndRecovery", func(t *testing.T) {
		cfg := pool.Config()
		cfg.MaxConns = 2
		reduced, err := pgxpool.NewWithConfig(ctx, cfg)
		if err != nil {
			t.Fatal(err)
		}
		defer reduced.Close()
		bounded, _ := New(reduced, a, true)
		bounded, _ = bounded.WithCache(measured, key)
		host := httptest.NewTLSServer(server.Handler("spatial", Handler(bounded)))
		defer host.Close()
		type observation struct {
			Code       string `json:"code"`
			Status     int    `json:"status"`
			ElapsedMS  int64  `json:"elapsed_ms"`
			SHA        string `json:"body_sha256"`
			Correlated bool   `json:"correlated"`
		}
		codes := []string{"123456", "234567", "567890"}
		oracles := map[string]string{}
		fetch := func(code string) observation {
			start := time.Now()
			row := observation{Code: code}
			r, err := host.Client().Get(host.URL + base + code + "/neighbors")
			if err != nil {
				return row
			}
			defer r.Body.Close()
			body, err := io.ReadAll(io.LimitReader(r.Body, OutputLimit+1))
			if err != nil {
				return row
			}
			row.Status = r.StatusCode
			row.SHA = digest(json.RawMessage(body))
			row.ElapsedMS = time.Since(start).Milliseconds()
			row.Correlated = len(r.Header.Get("X-Request-ID")) == 32
			return row
		}
		for _, code := range codes {
			row := fetch(code)
			if row.Status != 200 {
				t.Fatal("warm oracle", row)
			}
			oracles[code] = row.SHA
		}
		measured.mu.Lock()
		keys := make([]string, 0, len(measured.keys))
		for k := range measured.keys {
			keys = append(keys, k)
		}
		measured.mu.Unlock()
		for _, k := range keys {
			if err = redis.Set(ctx, k, nil, time.Minute); err != nil {
				t.Fatal(err)
			}
			if b, e := redis.Get(ctx, k); e != nil || len(b) != 0 {
				t.Fatal("exact hot key not evicted", e)
			}
		}
		lock, err := admin.Begin(ctx)
		if err != nil {
			t.Fatal(err)
		}
		defer lock.Rollback(ctx)
		if _, err = lock.Exec(ctx, `LOCK spatial.postal_relationships IN ACCESS EXCLUSIVE MODE`); err != nil {
			t.Fatal(err)
		}
		const arrivals = 20
		results := make(chan observation, arrivals)
		start := time.Now()
		for i := 0; i < arrivals; i++ {
			code := codes[i%len(codes)]
			go func() { results <- fetch(code) }()
			time.Sleep(10 * time.Millisecond)
		}
		for time.Since(start) < 650*time.Millisecond {
			if reduced.Stat().TotalConns() > 2 {
				t.Fatal("connection amplification")
			}
			time.Sleep(5 * time.Millisecond)
		}
		if err = lock.Rollback(ctx); err != nil {
			t.Fatal(err)
		}
		all := []observation{}
		statuses := map[int]int{}
		for i := 0; i < arrivals; i++ {
			select {
			case row := <-results:
				all = append(all, row)
				statuses[row.Status]++
				if !row.Correlated || row.ElapsedMS > 3500 || (row.Status != 200 && row.Status != 503) {
					t.Fatal("unreported/bad arrival", row)
				}
				if row.Status == 200 && row.SHA != oracles[row.Code] {
					t.Fatal("incorrect successful answer", row)
				}
			case <-time.After(4 * time.Second):
				t.Fatal("burst dropped arrival")
			}
		}
		if statuses[503] == 0 || statuses[200] == 0 || reduced.Stat().AcquiredConns() != 0 || reduced.Stat().TotalConns() > 2 {
			t.Fatal("failure or recovery not observed", statuses)
		}
		for _, code := range codes {
			row := fetch(code)
			if row.Status != 200 || row.SHA != oracles[code] {
				t.Fatal("repopulation recovery", row)
			}
		}
		raw, _ := json.Marshal(map[string]any{"arrivals": all, "statuses": statuses, "pool_limit": 2, "arrival_interval_ms": 10, "evicted_hot_keys": len(keys), "final_acquired": reduced.Stat().AcquiredConns(), "scope": "Actual Valkey cache eviction, SQL lock and open-arrival TLS burst; bounded local fixture, no production rated-load claim"})
		if err = os.WriteFile("/results/cold-burst.json", raw, 0600); err != nil {
			t.Fatal(err)
		}
	})
	t.Run("W03InlinePagesCornersAndSummaryBudget", func(t *testing.T) {
		summary := request(base+"123456/neighbors", 200, "")
		if summary["total_count"] != float64(1) || summary["neighbors"].([]any)[0].(map[string]any)["postal_code"] != "234567" {
			t.Fatal(summary)
		}
		encoded, _ := json.Marshal(summary)
		if len(encoded) > SummaryLimit || summary["geometry"] != nil || summary["features"] != nil {
			t.Fatal("bulk summary")
		}
		path := base + "123456/neighbors?include_corners=true&include_geometry=true&format=geojson&limit=1"
		seen := []string{}
		for {
			page := request(path, 200, "")
			features := page["features"].([]any)
			if len(features) != 1 || page["returned_count"] != float64(1) || page["total_count"] != float64(2) {
				t.Fatal(page)
			}
			f := features[0].(map[string]any)
			seen = append(seen, f["id"].(string))
			code := f["properties"].(map[string]any)["postal_code"].(string)
			direct := request(base+code+"/geometry", 200, "")
			if digest(direct["geometry"]) != digest(f["geometry"]) {
				t.Fatal("inline canonical mismatch")
			}
			if page["next_cursor"] == nil {
				break
			}
			path = base + "123456/neighbors?include_corners=true&include_geometry=true&format=geojson&limit=1&cursor=" + url.QueryEscape(page["next_cursor"].(string))
		}
		if strings.Join(seen, ",") != "IN:234567,IN:567890" {
			t.Fatal(seen)
		}
	})
	t.Run("W03CursorValidationAndReleaseMismatchOnWarmCache", func(t *testing.T) {
		p := request(base+"123456/neighbors?include_corners=true&limit=1", 200, "")
		cursor := p["next_cursor"].(string)
		request(base+"123456/neighbors?include_corners=true&limit=1&cursor="+url.QueryEscape(cursor+"x"), 400, "MALFORMED_REQUEST")
		request(base+"123456/neighbors?limit=1&cursor="+url.QueryEscape(cursor), 409, "RELEASE_MISMATCH")
		expired := cached.encodeCursor(pageCursor{Context: strings.Repeat("a", 64), After: "234567", Expires: time.Now().Add(-time.Second).Unix()})
		request(base+"123456/neighbors?limit=1&cursor="+url.QueryEscape(expired), 400, "MALFORMED_REQUEST")
		must(`UPDATE spatial.postal_graphs SET boundary_release_id=$2 WHERE release_id=$1`, a, b)
		request(base+"123456/neighbors?include_corners=true", 409, "RELEASE_MISMATCH")
		must(`UPDATE spatial.postal_graphs SET boundary_release_id=$1 WHERE release_id=$1`, a)
		for _, query := range []string{"limit=0", "limit=129", "limit=01", "include_corners=1", "include_geometry=true", "format=geojson", "include_geometry=false&format=geojson", "cursor=", "limit=1&limit=2", "bad=1"} {
			request(base+"123456/neighbors?"+query, 400, "MALFORMED_REQUEST")
		}
	})
	t.Run("W03ConditionalCanonicalGeometry", func(t *testing.T) {
		first := request(base+"123456/geometry", 200, "")
		req, _ := http.NewRequest("GET", srv.URL+base+"123456/geometry", nil)
		probe, e := client.Get(req.URL.String())
		if e != nil {
			t.Fatal(e)
		}
		tag := probe.Header.Get("ETag")
		probe.Body.Close()
		req.Header.Set("If-None-Match", "\"different\", W/"+tag)
		resp, e := client.Do(req)
		if e != nil {
			t.Fatal(e)
		}
		body, _ := io.ReadAll(resp.Body)
		resp.Body.Close()
		if resp.StatusCode != 304 || len(body) != 0 || resp.Header.Get("ETag") != tag {
			t.Fatal("conditional failed")
		}
		second := request(base+"123456/geometry", 200, "")
		if digest(first) != digest(second) {
			t.Fatal("geometry drift")
		}
		coords := second["geometry"].(map[string]any)["coordinates"].([]any)
		if len(coords) != 2 || len(coords[0].([]any)) != 2 {
			t.Fatal("parts/holes lost")
		}
		if coords[0].([]any)[0].([]any)[1].([]any)[0].(float64) != 4.000000000123456 {
			t.Fatal("precision lost")
		}
	})
	t.Run("W03PageCountVertexAndOutputLimits", func(t *testing.T) {
		must(`INSERT INTO spatial.postal_codes VALUES($1,'699999','active',true,true)`, a)
		must(`INSERT INTO spatial.postal_boundaries SELECT $1,'699999',ARRAY['target'],public.ST_Multi(public.ST_MakeEnvelope(50,20,51,21,4326))`, a)
		for _, count := range []int{127, 128, 129} {
			must(`INSERT INTO spatial.postal_codes SELECT $1,(700000+n)::text,'active',true,true FROM generate_series(1,$2) n`, a, count)
			must(`INSERT INTO spatial.postal_boundaries SELECT $1,(700000+n)::text,ARRAY['fixture'],public.ST_Multi(public.ST_MakeEnvelope(51+n*.001,20,51.0005+n*.001,21,4326)) FROM generate_series(1,$2) n`, a, count)
			must(`INSERT INTO spatial.postal_relationships SELECT $1,'699999',(700000+n)::text,'EDGE_NEIGHBOUR',1 FROM generate_series(1,$2) n`, a, count)
			status := 200
			code := ""
			if count == 129 {
				status = 422
				code = "TOO_COMPLEX"
			}
			p := request(base+"699999/neighbors?limit=128", status, code)
			if status == 200 && p["total_count"] != float64(count) {
				t.Fatal(p)
			}
			// Clear this exact fixture cache entry by changing the algorithm namespace.
			must(`UPDATE spatial.postal_graphs SET algorithm_version=algorithm_version||'-next' WHERE release_id=$1`, a)
			must(`DELETE FROM spatial.postal_relationships WHERE release_id=$1 AND code_low='699999'`, a)
			must(`DELETE FROM spatial.postal_boundaries WHERE release_id=$1 AND postal_code>'700000'`, a)
			must(`DELETE FROM spatial.postal_codes WHERE release_id=$1 AND postal_code>'700000'`, a)
		}
		// Four independently valid 6001-point polygons exceed the 20000 page budget.
		must(`INSERT INTO spatial.postal_codes SELECT $1,(700000+n)::text,'active',true,true FROM generate_series(1,4) n`, a)
		must(`INSERT INTO spatial.postal_boundaries SELECT $1,(700000+n)::text,ARRAY['dense'],public.ST_Multi(public.ST_Buffer(public.ST_SetSRID(public.ST_MakePoint(52+n,20),4326),0.1,1500)) FROM generate_series(1,4) n`, a)
		must(`INSERT INTO spatial.postal_relationships SELECT $1,'699999',(700000+n)::text,'EDGE_NEIGHBOUR',1 FROM generate_series(1,4) n`, a)
		request(base+"699999/neighbors", 200, "")
		request(base+"699999/neighbors?include_geometry=true&format=geojson", 422, "TOO_COMPLEX")
		request(base+"699999/neighbors?include_geometry=true&format=geojson&limit=1", 200, "")
		must(`DELETE FROM spatial.postal_relationships WHERE release_id=$1 AND code_low='699999'`, a)
		must(`DELETE FROM spatial.postal_boundaries WHERE release_id=$1 AND postal_code>'700000'`, a)
		must(`DELETE FROM spatial.postal_codes WHERE release_id=$1 AND postal_code>'700000'`, a)
		for _, total := range []int{19999, 20000, 20001} {
			for i, n := range []int{total - 10002, 9998, 4} {
				code := fmt.Sprint(700001 + i)
				must(`INSERT INTO spatial.postal_codes VALUES($1,$2,'active',true,true)`, a, code)
				// n-1 independent circle vertices plus the exact closing point.
				must(`INSERT INTO spatial.postal_boundaries SELECT $1,$2,ARRAY['inclusive'],public.ST_Multi(public.ST_MakePolygon(public.ST_AddPoint(g,public.ST_StartPoint(g)))) FROM (SELECT public.ST_MakeLine(public.ST_SetSRID(public.ST_MakePoint(55+cos(2*pi()*i/($3-1)),20+sin(2*pi()*i/($3-1))),4326) ORDER BY i) g FROM generate_series(0,$3-2) i) ring`, a, code, n)
				must(`INSERT INTO spatial.postal_relationships VALUES($1,'699999',$2,'EDGE_NEIGHBOUR',1)`, a, code)
			}
			status := 200
			code := ""
			if total > 20000 {
				status = 422
				code = "TOO_COMPLEX"
			}
			request(base+"699999/neighbors?include_geometry=true&format=geojson&limit=3", status, code)
			must(`UPDATE spatial.postal_graphs SET algorithm_version=algorithm_version||'-vertex' WHERE release_id=$1`, a)
			must(`DELETE FROM spatial.postal_relationships WHERE release_id=$1 AND code_low='699999'`, a)
			must(`DELETE FROM spatial.postal_boundaries WHERE release_id=$1 AND postal_code>'700000'`, a)
			must(`DELETE FROM spatial.postal_codes WHERE release_id=$1 AND postal_code>'700000'`, a)
		}

	})
	t.Run("W03DatabaseFailureIsNotCachedEmptyAndRecovery", func(t *testing.T) {
		// Even a warm cache requires fresh release metadata; a stopped DB is 503.
		request(base+"567890/neighbors", 200, "")
		// A new algorithm namespace has never had a cache entry. Exercise a
		// genuine cold request during the outage, in addition to the warm case.
		must(`UPDATE spatial.postal_graphs SET algorithm_version=algorithm_version||'-cold-outage' WHERE release_id=$1`, a)
		control(t, "database-down")
		request(base+"567890/neighbors", 503, "POSTAL_UNAVAILABLE")
		request(base+"123456/neighbors", 503, "POSTAL_UNAVAILABLE")
		control(t, "database-up")
		restored, e := pgx.ConnectConfig(ctx, admin.Config())
		if e != nil {
			t.Fatal(e)
		}
		admin = restored
		suite.Cleanup(func() { _ = restored.Close(context.Background()) })
		request(base+"567890/neighbors", 200, "")
		complete := request(base+"123456/neighbors", 200, "")
		if complete["state"] != "COMPLETE" || len(complete["neighbors"].([]any)) != 1 || complete["neighbors"].([]any)[0].(map[string]any)["postal_code"] != "234567" {
			t.Fatal("cold outage cached an empty or incomplete result")
		}
		canceled, cancel := context.WithCancel(ctx)
		cancel()
		if _, e := cached.NeighborPage(canceled, "123456", PageOptions{Limit: 1}); e == nil {
			t.Fatal("cancel ignored")
		}
	})
	t.Run("W03ConcurrentServingSwitchPinsCompletePair", func(t *testing.T) {
		must(`INSERT INTO spatial.postal_releases SELECT $2,country_iso,source_kind,$2,$2,$2,directory_complete,boundary_complete FROM spatial.postal_releases WHERE id=$1`, a, b)
		for _, table := range []string{"postal_sources", "postal_codes", "postal_offices", "postal_boundaries", "postal_coverage"} {
			// All tables put release_id first; copy all remaining named columns explicitly.
			var cols string
			if e := admin.QueryRow(ctx, `SELECT string_agg(quote_ident(column_name),',' ORDER BY ordinal_position) FROM information_schema.columns WHERE table_schema='spatial' AND table_name=$1 AND column_name<>'release_id'`, table).Scan(&cols); e != nil {
				t.Fatal(e)
			}
			must("INSERT INTO spatial."+table+" SELECT $2,"+cols+" FROM spatial."+table+" WHERE release_id=$1", a, b)
		}
		must(`INSERT INTO spatial.postal_graphs VALUES($1,$1,$1,'switch-fixture')`, b)
		must(`INSERT INTO spatial.postal_relationships VALUES($1,'123456','234567','EDGE_NEIGHBOUR',999)`, b)
		next, _ := New(pool, b, true)
		next, _ = next.WithCache(measured, key)
		var active atomic.Pointer[Store]
		active.Store(cached)
		paused, release := make(chan struct{}), make(chan struct{})
		var barrier atomic.Bool
		var releaseOnce sync.Once
		switcher := httptest.NewTLSServer(server.Handler("spatial", http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			pinned := active.Load()
			// Explicit retained release routing belongs to this owned fixture;
			// each real postal handler still validates its own release/cursor.
			switch r.URL.Query().Get("release_id") {
			case a:
				pinned = cached
			case b:
				pinned = next
			}
			if r.Header.Get("X-Owned-Pin-Barrier") == "yes" && !barrier.Swap(true) {
				close(paused)
				select {
				case <-release:
				case <-r.Context().Done():
					return
				}
			}
			Handler(pinned).ServeHTTP(w, r)
		})))
		defer switcher.Close()
		defer releaseOnce.Do(func() { close(release) })
		var wg sync.WaitGroup
		for i := 0; i < 20; i++ {
			wg.Add(1)
			go func(i int) {
				defer wg.Done()
				if i%2 == 0 {
					active.Store(next)
				} else {
					active.Store(cached)
				}
				resp, e := switcher.Client().Get(switcher.URL + base + "123456/neighbors")
				if e != nil {
					t.Error(e)
					return
				}
				defer resp.Body.Close()
				var n Neighborhood
				if json.NewDecoder(resp.Body).Decode(&n) != nil || resp.StatusCode != 200 {
					t.Error("switch response")
					return
				}
				if n.Target.Release.ID != n.AdjacencyRelease || n.Target.Release.ID != n.Target.Release.Boundary {
					t.Error("mixed pair")
				}
				if n.AdjacencyRelease == b && n.Neighbors[0].SharedBorderM != 999 {
					t.Error("stale relation")
				}
			}(i)
		}
		wg.Wait()
		// A valid A cursor passed to B is incompatible, even with a shared key.
		old := request(base+"123456/neighbors?include_corners=true&limit=1", 200, "")
		if _, e := next.NeighborPage(ctx, "123456", PageOptions{Corners: true, Limit: 1, Cursor: old["next_cursor"].(string)}); e == nil {
			t.Fatal("cross-release cursor accepted")
		}
		get := func(path string, hold bool) (map[string]any, error) {
			req, e := http.NewRequestWithContext(ctx, "GET", switcher.URL+path, nil)
			if e != nil {
				return nil, e
			}
			if hold {
				req.Header.Set("X-Owned-Pin-Barrier", "yes")
			}
			response, e := switcher.Client().Do(req)
			if e != nil {
				return nil, e
			}
			defer response.Body.Close()
			var body map[string]any
			if e := json.NewDecoder(response.Body).Decode(&body); e != nil {
				return nil, e
			}
			rows = append(rows, map[string]any{"path": path, "status": response.StatusCode, "body": body, "cache_control": response.Header.Get("Cache-Control"), "content_type": response.Header.Get("Content-Type"), "etag": response.Header.Get("ETag"), "request_id": response.Header.Get("X-Request-ID")})
			if response.StatusCode != 200 {
				return nil, fmt.Errorf("pinned postal response status %d", response.StatusCode)
			}
			return body, nil
		}
		active.Store(cached)
		pagePath := base + "123456/neighbors?include_corners=true&include_geometry=true&format=geojson&limit=1"
		type result struct {
			body map[string]any
			err  error
		}
		held := make(chan result, 1)
		go func() { body, err := get(pagePath, true); held <- result{body, err} }()
		select {
		case <-paused:
		case <-ctx.Done():
			t.Fatal("postal pin barrier not reached")
		}
		active.Store(next)
		releaseOnce.Do(func() { close(release) })
		first := <-held
		if first.err != nil {
			t.Fatal(first.err)
		}
		current, e := get(base+"123456/neighbors", false)
		if e != nil || current["adjacency_release_id"] != b || current["neighbors"].([]any)[0].(map[string]any)["shared_border_m"] != float64(999) {
			t.Fatal("B not active", e)
		}
		page := first.body
		seen := []string{}
		for {
			if page["adjacency_release_id"] != a || page["target"].(map[string]any)["release"].(map[string]any)["boundary_release_id"] != a {
				t.Fatal("in-flight A pin mixed B")
			}
			for _, raw := range page["features"].([]any) {
				feature := raw.(map[string]any)
				properties := feature["properties"].(map[string]any)
				code := properties["postal_code"].(string)
				geometry, e := get(base+code+"/geometry?release_id="+a, false)
				if e != nil || geometry["release"].(map[string]any)["release_id"] != a || properties["boundary_release_id"] != a || digest(geometry["geometry"]) != digest(feature["geometry"]) {
					t.Fatal("retained geometry pin/canonical mismatch", e)
				}
				canonical := request(base+code+"/geometry", 200, "")
				if digest(canonical["geometry"]) != digest(geometry["geometry"]) {
					t.Fatal("retained canonical geometry changed")
				}
				seen = append(seen, code)
			}
			if page["next_cursor"] == nil {
				break
			}
			page, e = get(pagePath+"&release_id="+a+"&cursor="+url.QueryEscape(page["next_cursor"].(string)), false)
			if e != nil {
				t.Fatal(e)
			}
		}
		if strings.Join(seen, ",") != "234567,567890" {
			t.Fatal("retained A pages lost relation", seen)
		}
		t.Log("Controlled in-flight A request survives B activation; B relation999, retained A geometry URLs/canonical inline pages and exact2-neighbour set remain usable; actual cursor rejects another release")
	})
	if e := os.WriteFile("/results/cache-http.json", mustJSON(rows), 0600); e != nil {
		t.Fatal(e)
	}
	t.Logf("cache_http_observations=%d actual_hits=%d", len(rows), measured.hits.Load())
}
func control(t *testing.T, action string) {
	t.Helper()
	if e := os.WriteFile("/results/"+action+".request", []byte(action), 0600); e != nil {
		t.Fatal(e)
	}
	deadline := time.Now().Add(25 * time.Second)
	for time.Now().Before(deadline) {
		if _, e := os.Stat("/results/" + action + ".done"); e == nil {
			return
		}
		time.Sleep(50 * time.Millisecond)
	}
	t.Fatal(fmt.Sprintf("runner did not complete %s", action))
}
