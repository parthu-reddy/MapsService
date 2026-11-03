//go:build integration

package postal

import (
	"context"
	"encoding/json"
	"fmt"
	"math/rand"
	"os"
	"sort"
	"testing"
	"time"
)

// The corpus spans the original mainland/hole/island fixture and the eastern
// standalone polygon. These are labelled synthetic geography, not India data.
// "Cold" always means the owned response cache, never OS or DB buffer caches.
func cacheVariantDistributions(t *testing.T, ctx context.Context, cache *measuredCache, redis *RedisCache, request func(string, int, string) map[string]any, base string) {
	t.Helper()
	type entry struct {
		Path, Code      string
		Corners, Inline bool
		Expected        []string
		Location        [2]float64
	}
	corpus := []entry{}
	for _, row := range []struct {
		code  string
		point [2]float64
	}{{"123456", [2]float64{1, 1}}, {"234567", [2]float64{5, 1}}, {"567890", [2]float64{10.5, 1.5}}} {
		for _, corners := range []bool{false, true} {
			for _, inline := range []bool{false, true} {
				expected := []string{}
				if row.code == "123456" {
					expected = []string{"234567"}
					if corners {
						expected = append(expected, "567890")
					}
				}
				if row.code == "234567" {
					expected = []string{"123456"}
				}
				if row.code == "567890" && corners {
					expected = []string{"123456"}
				}
				path := fmt.Sprintf("%s%s/neighbors?limit=64&include_corners=%t", base, row.code, corners)
				if inline {
					path += "&include_geometry=true&format=geojson"
				}
				corpus = append(corpus, entry{path, row.code, corners, inline, expected, row.point})
			}
		}
	}
	oracles := map[string]string{}
	for _, row := range corpus {
		body := request(row.Path, 200, "")
		got := []string{}
		if row.Inline {
			for _, item := range body["features"].([]any) {
				got = append(got, item.(map[string]any)["properties"].(map[string]any)["postal_code"].(string))
			}
		} else {
			for _, item := range body["neighbors"].([]any) {
				got = append(got, item.(map[string]any)["postal_code"].(string))
			}
		}
		if fmt.Sprint(got) != fmt.Sprint(row.Expected) {
			t.Fatal("independent adjacency oracle", row.Path, got, row.Expected)
		}
		oracles[row.Path] = digest(body)
	}
	reset := func() {
		t.Helper()
		cache.mu.Lock()
		keys := make([]string, 0, len(cache.keys))
		for key := range cache.keys {
			keys = append(keys, key)
		}
		cache.mu.Unlock()
		for _, key := range keys {
			if err := redis.Set(ctx, key, nil, time.Minute); err != nil {
				t.Fatal(err)
			}
			raw, err := redis.Get(ctx, key)
			if err != nil || len(raw) != 0 {
				t.Fatal("owned exact-key cache reset failed", err)
			}
		}
	}
	const seed = 14003
	rng := rand.New(rand.NewSource(seed))
	uniform := []int{}
	for repeat := 0; repeat < 8; repeat++ {
		uniform = append(uniform, rng.Perm(len(corpus))...)
	}
	hotspot := rng.Perm(len(corpus))
	for len(hotspot) < len(uniform) {
		index := 0
		if rng.Intn(10) >= 8 {
			index = 1 + rng.Intn(len(corpus)-1)
		}
		hotspot = append(hotspot, index)
	}
	type sample struct {
		Index     int    `json:"index"`
		Corpus    int    `json:"corpus"`
		ElapsedUS int64  `json:"elapsed_us"`
		Status    int    `json:"status"`
		CacheHit  bool   `json:"cache_hit"`
		Correct   bool   `json:"correct"`
		BodySHA   string `json:"body_sha256"`
	}
	variants := map[string]any{}
	for _, phase := range []string{"cold", "warm", "hotspot"} {
		reset()
		if phase == "warm" {
			for _, row := range corpus {
				request(row.Path, 200, "")
			}
		}
		sequence := uniform
		if phase == "hotspot" {
			sequence = hotspot
		}
		rows := []sample{}
		latencies := []int64{}
		hits := 0
		for i, index := range sequence {
			if phase == "cold" {
				reset()
			}
			before := cache.hits.Load()
			started := time.Now()
			body := request(corpus[index].Path, 200, "")
			elapsed := time.Since(started).Microseconds()
			hit := cache.hits.Load() - before
			actual := digest(body)
			correct := actual == oracles[corpus[index].Path]
			if !correct || hit < 0 || hit > 1 {
				t.Fatal("variant semantic/cache accounting mismatch", phase, i)
			}
			if hit == 1 {
				hits++
			}
			rows = append(rows, sample{i, index, elapsed, 200, hit == 1, correct, actual})
			latencies = append(latencies, elapsed)
		}
		sort.Slice(latencies, func(i, j int) bool { return latencies[i] < latencies[j] })
		percentile := func(n int) int64 { return latencies[(len(latencies)*n+99)/100-1] }
		if phase == "cold" && hits != 0 || phase == "warm" && hits != len(rows) || phase == "hotspot" && hits != len(rows)-len(corpus) {
			t.Fatal("cache-state boundary", phase, hits, len(rows))
		}
		variants[phase] = map[string]any{"samples": rows, "requests": len(rows), "hits": hits, "misses": len(rows) - hits, "hit_ratio": float64(hits) / float64(len(rows)), "errors": 0, "correct": len(rows), "latency_us": map[string]any{"p50": percentile(50), "p75": percentile(75), "p95": percentile(95), "p99": percentile(99), "max": latencies[len(latencies)-1]}, "sequence": sequence}
	}
	data := map[string]any{"seed": seed, "corpus": corpus, "body_oracles": oracles, "variants": variants, "cache_boundary": "Owned authenticated Valkey postal response cache; exact observed keys reset and verified empty. No OS/page-cache/PostgreSQL-buffer cold claim.", "latency_boundary": "Local client TLS request start through complete decoded response; reset/prewarm time is separate setup, not removed response samples.", "geography": "Three independent authored polygon targets spanning0–11longitude, mainland hole/island and separate eastern polygon; no actual India corpus/admission.", "capacity_rated": false}
	raw, err := json.MarshalIndent(data, "", "  ")
	if err != nil {
		t.Fatal(err)
	}
	if err = os.WriteFile("/results/cache-variants.json", raw, 0600); err != nil {
		t.Fatal(err)
	}
}
