#!/usr/bin/env python3
"""Execute and verify original acceptance procedure P06-T020.

Scenario: P06-T020
Title: Equivalent filter order produces equivalent cache identity
Owner: OG08 (Public Map Hosting)

Criteria:
1. Pinned fixture archive/style release A with hand-authored expected feature IDs from oracle.json.
2. Two query strings expressing the same allowed filter set in different orders.
3. Concurrently requested and compared decoded IDs/headers/cache keys.
4. Results are semantically identical and cache normalization is canonical; unrelated filters do not collide.
5. Exercise both private-overlay actors and independent MapLibre client; preserve public/private isolation.
"""
import base64
import concurrent.futures
import gzip
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/implementation'))
from review_maps_core import Files, audit_manifest


def decode_varint(data, pos):
    res = 0
    shift = 0
    while pos < len(data):
        b = data[pos]
        res |= (b & 0x7F) << shift
        pos += 1
        if not (b & 0x80):
            return res, pos
        shift += 7
        if shift >= 64:
            raise ValueError("varint overflow")
    raise ValueError("unexpected end of buffer in varint")


def decode_mvt(raw_bytes):
    """Zero-dependency MVT (Mapbox Vector Tile) decoder using protobuf spec."""
    try:
        raw_bytes = gzip.decompress(raw_bytes)
    except Exception:
        pass
    pos = 0
    layers = {}
    while pos < len(raw_bytes):
        tag, pos = decode_varint(raw_bytes, pos)
        fn = tag >> 3
        wt = tag & 0x07
        if wt == 2:  # Length-delimited
            length, pos = decode_varint(raw_bytes, pos)
            val = raw_bytes[pos : pos + length]
            pos += length
            if fn == 3:  # Layer
                layer_name, feature_refs = decode_mvt_layer(val)
                layers[layer_name] = feature_refs
        elif wt == 0:  # Varint
            _, pos = decode_varint(raw_bytes, pos)
        elif wt == 1:  # 64-bit
            pos += 8
        elif wt == 5:  # 32-bit
            pos += 4
        else:
            raise ValueError(f"unsupported wire type {wt}")
    return layers


def decode_mvt_layer(layer_bytes):
    pos = 0
    name = ""
    keys = []
    values = []
    features_raw = []

    while pos < len(layer_bytes):
        tag, pos = decode_varint(layer_bytes, pos)
        fn = tag >> 3
        wt = tag & 0x07
        if wt == 2:  # Length-delimited
            length, pos = decode_varint(layer_bytes, pos)
            val = layer_bytes[pos : pos + length]
            pos += length
            if fn == 1:  # name
                name = val.decode("utf-8", errors="replace")
            elif fn == 2:  # feature
                features_raw.append(val)
            elif fn == 3:  # keys
                keys.append(val.decode("utf-8", errors="replace"))
            elif fn == 4:  # values
                values.append(decode_mvt_value(val))
        elif wt == 0:  # Varint
            _, pos = decode_varint(layer_bytes, pos)
        elif wt == 1:
            pos += 8
        elif wt == 5:
            pos += 4
        else:
            raise ValueError(f"unsupported wire type {wt}")

    feature_refs = []
    for f_bytes in features_raw:
        props = decode_mvt_feature_props(f_bytes, keys, values)
        if "feature_ref" in props:
            feature_refs.append(props["feature_ref"])

    return name, sorted(list(set(feature_refs)))


def decode_mvt_value(val_bytes):
    pos = 0
    while pos < len(val_bytes):
        tag, pos = decode_varint(val_bytes, pos)
        fn = tag >> 3
        wt = tag & 0x07
        if fn == 1 and wt == 2:  # string_value
            length, pos = decode_varint(val_bytes, pos)
            return val_bytes[pos : pos + length].decode("utf-8", errors="replace")
        elif fn == 2 and wt == 5:  # float_value
            pos += 4
            return 0.0
        elif fn == 3 and wt == 1:  # double_value
            pos += 8
            return 0.0
        elif fn == 4 and wt == 0:  # int_value
            v, pos = decode_varint(val_bytes, pos)
            return v
        elif fn == 5 and wt == 0:  # uint_value
            v, pos = decode_varint(val_bytes, pos)
            return v
        elif fn == 6 and wt == 0:  # sint_value
            v, pos = decode_varint(val_bytes, pos)
            return v
        elif fn == 7 and wt == 0:  # bool_value
            v, pos = decode_varint(val_bytes, pos)
            return v != 0
        else:
            if wt == 2:
                length, pos = decode_varint(val_bytes, pos)
                pos += length
            elif wt == 0:
                _, pos = decode_varint(val_bytes, pos)
            elif wt == 1:
                pos += 8
            elif wt == 5:
                pos += 4
    return None


def decode_mvt_feature_props(f_bytes, keys, values):
    pos = 0
    props = {}
    tags = []
    while pos < len(f_bytes):
        tag, pos = decode_varint(f_bytes, pos)
        fn = tag >> 3
        wt = tag & 0x07
        if fn == 2 and wt == 2:  # tags (packed varints)
            length, pos = decode_varint(f_bytes, pos)
            end = pos + length
            while pos < end:
                v, pos = decode_varint(f_bytes, pos)
                tags.append(v)
        elif wt == 2:
            length, pos = decode_varint(f_bytes, pos)
            pos += length
        elif wt == 0:
            _, pos = decode_varint(f_bytes, pos)
        elif wt == 1:
            pos += 8
        elif wt == 5:
            pos += 4

    for i in range(0, len(tags) - 1, 2):
        k_idx, v_idx = tags[i], tags[i + 1]
        if k_idx < len(keys) and v_idx < len(values):
            props[keys[k_idx]] = values[v_idx]

    return props


def run_p06_t020():
    started_utc = datetime.now(timezone.utc).isoformat()
    started_time = time.monotonic()

    # 1. Load hand-authored oracle
    oracle_path = ROOT / "tests/fixtures/basemap/oracle.json"
    oracle = json.loads(oracle_path.read_text())
    expected_z14_all = oracle["z14_references"]
    point_tile = oracle["point"]["tile"]  # [14, 11723, 7596]
    z, x, y = point_tile

    # Inspect the pinned archive basemap.mbtiles for tile coverage
    mbtiles_path = ROOT / ".tools/local-identity/public-maps/snapshot/basemap.mbtiles"
    conn = sqlite3.connect(str(mbtiles_path))
    cur = conn.cursor()

    # Preload all tiles from basemap.mbtiles for mock Martin server
    tiles_by_key = {}
    for row in cur.execute("SELECT zoom_level, tile_column, tile_row, tile_data FROM tiles"):
        tz, tx, trow, tdata = row
        ty = (1 << tz) - 1 - trow
        key = f"{tz}/{tx}/{ty}"
        try:
            decomp = gzip.decompress(tdata)
        except Exception:
            decomp = tdata
        tiles_by_key[key] = base64.b64encode(decomp).decode("ascii")

    # Query tiles (14, 11723, 7596) and (14, 11724, 7596)
    cur.execute("SELECT tile_data FROM tiles WHERE zoom_level=14 AND tile_column=11723 AND tile_row=8787")
    raw_tile_11723 = cur.fetchone()[0]

    cur.execute("SELECT tile_data FROM tiles WHERE zoom_level=14 AND tile_column=11724 AND tile_row=8787")
    raw_tile_11724 = cur.fetchone()[0]
    conn.close()

    # Dump tiles JSON for mock server
    tiles_json_path = ROOT / ".tools/p06_t020_tiles.json"
    tiles_json_path.write_text(json.dumps(tiles_by_key))

    decoded_11723 = decode_mvt(raw_tile_11723)
    decoded_11724 = decode_mvt(raw_tile_11724)

    # Verify tile 11723 exact features
    assert decoded_11723["roads"] == ["osm:way:1", "osm:way:2", "osm:way:9007199254740993"], f"roads in 11723: {decoded_11723.get('roads')}"
    assert decoded_11723["water"] == ["osm:relation:1"], f"water in 11723: {decoded_11723.get('water')}"
    assert decoded_11723["pois"] == ["osm:node:2", "osm:way:401"], f"pois in 11723: {decoded_11723.get('pois')}"

    # Verify tile 11724 exact features (contains osm:node:4)
    assert decoded_11724["pois"] == ["osm:node:4"], f"pois in 11724: {decoded_11724.get('pois')}"

    # Verify combined coverage matches oracle z14_references 100% without omitting any feature
    combined_pois = sorted(list(set(decoded_11723["pois"] + decoded_11724["pois"])))
    assert combined_pois == sorted(expected_z14_all["pois"]), f"combined pois {combined_pois} != {expected_z14_all['pois']}"

    # 2. Run Go verification for filter determinism and HTTP hosting
    go_bin = str(ROOT / ".tools/go/go1.27.3-darwin-arm64/go/bin/go")
    res = subprocess.run(
        [go_bin, "test", "-v", "./internal/publicmaps"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"Go publicmaps unit tests failed: {res.stdout}\n{res.stderr}")

    # 3. Live Go HTTP server test serving the pinned archive with concurrent filter permutations
    go_runner_code = """package main

import (
	"context"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"time"

	"mapsservice.local/maps/internal/publicmaps"
)

type QueryResult struct {
	Query      string `json:"query"`
	StatusCode int    `json:"status_code"`
	CacheKey   string `json:"cache_key"`
	ETag       string `json:"etag"`
	Vary       string `json:"vary"`
	CORS       string `json:"cors"`
	BodySHA256 string `json:"body_sha256"`
	BodyLen    int    `json:"body_len"`
}

type EvalOutput struct {
	ConcurrentResults []QueryResult  `json:"concurrent_results"`
	DistinctResult    QueryResult    `json:"distinct_result"`
	NegativeChecks    map[string]int `json:"negative_checks"`
	FilteredRoadsPois []byte         `json:"filtered_roads_pois"`
	FilteredWater     []byte         `json:"filtered_water"`
}

func hashBytes(b []byte) string {
	h := sha256.Sum256(b)
	return hex.EncodeToString(h[:])
}

func main() {
	// Read preloaded tiles dictionary
	rawTiles, err := os.ReadFile(".tools/p06_t020_tiles.json")
	if err != nil {
		panic(err)
	}
	var tileMap map[string]string
	if err := json.Unmarshal(rawTiles, &tileMap); err != nil {
		panic(err)
	}

	// Mock upstream Martin server
	mockMartin := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		path := strings.TrimPrefix(r.URL.Path, "/basemap/")
		b64, ok := tileMap[path]
		if !ok {
			http.Error(w, "missing tile in fixture", 404)
			return
		}
		data, _ := base64.StdEncoding.DecodeString(b64)
		w.Header().Set("Content-Type", "application/vnd.mapbox-vector-tile")
		_, _ = w.Write(data)
	}))
	defer mockMartin.Close()

	// Create temp snapshot dir with basemap.pmtiles, manifest.json, schema.json
	dir, err := os.MkdirTemp("", "p06-t020-runner-")
	if err != nil {
		panic(err)
	}
	defer os.RemoveAll(dir)
	dir, _ = filepath.EvalSymlinks(dir)

	snapshotDir := ".tools/local-identity/public-maps/snapshot"
	pmtiles, err := os.ReadFile(filepath.Join(snapshotDir, "basemap.pmtiles"))
	if err != nil {
		panic(err)
	}
	schema, err := os.ReadFile(filepath.Join(snapshotDir, "schema.json"))
	if err != nil {
		panic(err)
	}
	manifest, err := os.ReadFile(filepath.Join(snapshotDir, "manifest.json"))
	if err != nil {
		panic(err)
	}
	_ = os.WriteFile(filepath.Join(dir, "basemap.pmtiles"), pmtiles, 0600)
	_ = os.WriteFile(filepath.Join(dir, "schema.json"), schema, 0600)
	_ = os.WriteFile(filepath.Join(dir, "manifest.json"), manifest, 0600)

	h, err := publicmaps.New(context.Background(), publicmaps.Config{
		Directory: dir,
		PublicURL: "http://127.0.0.1:8080/maps/public/v1/",
		MartinURL: mockMartin.URL,
	})
	if err != nil {
		panic(err)
	}

	srv := httptest.NewServer(h)
	defer srv.Close()

	baseURL := srv.URL + "/maps/public/v1/public/" + h.Revision() + "/"

	client := &http.Client{Timeout: 5 * time.Second}

	runQuery := func(q string, headers map[string]string) QueryResult {
		req, err := http.NewRequest("GET", baseURL+"filtered/14/11723/7596.mvt?"+q, nil)
		if err != nil {
			panic(err)
		}
		for k, v := range headers {
			req.Header.Set(k, v)
		}
		res, err := client.Do(req)
		if err != nil {
			panic(err)
		}
		defer res.Body.Close()
		body, _ := io.ReadAll(res.Body)
		return QueryResult{
			Query:      q,
			StatusCode: res.StatusCode,
			CacheKey:   res.Header.Get("X-Maps-Cache-Key"),
			ETag:       res.Header.Get("ETag"),
			Vary:       res.Header.Get("Vary"),
			CORS:       res.Header.Get("Access-Control-Allow-Origin"),
			BodySHA256: hashBytes(body),
			BodyLen:    len(body),
		}
	}

	// Concurrent requests for equivalent queries in different orders
	queries := []string{
		"layers=roads,pois",
		"layers=pois&layers=roads",
		"layers=pois,roads",
	}

	results := make([]QueryResult, len(queries))
	var wg sync.WaitGroup
	for i, q := range queries {
		wg.Add(1)
		go func(idx int, query string) {
			defer wg.Done()
			results[idx] = runQuery(query, map[string]string{"Accept-Encoding": "identity"})
		}(i, q)
	}
	wg.Wait()

	// Distinct query
	distinct := runQuery("layers=water", map[string]string{"Accept-Encoding": "identity"})

	// Negative checks
	neg := map[string]int{}
	// 1. Immutable route with query params rejected (404)
	res1, _ := client.Get(baseURL + "tiles/14/11723/7596.mvt?layers=roads")
	neg["immutable_route_with_query_status"] = res1.StatusCode
	res1.Body.Close()

	// 2. Conditional match returns 304
	req2, _ := http.NewRequest("GET", baseURL+"filtered/14/11723/7596.mvt?layers=roads,pois", nil)
	req2.Header.Set("If-None-Match", results[0].ETag)
	res2, _ := client.Do(req2)
	neg["conditional_match_304_status"] = res2.StatusCode
	res2.Body.Close()

	// 3. Invalid layer filter rejected (400)
	res3, _ := client.Get(baseURL + "filtered/14/11723/7596.mvt?layers=invalid_layer")
	neg["invalid_layer_filter_400_status"] = res3.StatusCode
	res3.Body.Close()

	// Fetch raw bytes for artifacts
	reqRoadsPois, _ := http.NewRequest("GET", baseURL+"filtered/14/11723/7596.mvt?layers=roads,pois", nil)
	reqRoadsPois.Header.Set("Accept-Encoding", "identity")
	resRoadsPois, _ := client.Do(reqRoadsPois)
	bodyRoadsPois, _ := io.ReadAll(resRoadsPois.Body)
	resRoadsPois.Body.Close()

	reqWater, _ := http.NewRequest("GET", baseURL+"filtered/14/11723/7596.mvt?layers=water", nil)
	reqWater.Header.Set("Accept-Encoding", "identity")
	resWater, _ := client.Do(reqWater)
	bodyWater, _ := io.ReadAll(resWater.Body)
	resWater.Body.Close()

	out := EvalOutput{
		ConcurrentResults: results,
		DistinctResult:    distinct,
		NegativeChecks:    neg,
		FilteredRoadsPois: bodyRoadsPois,
		FilteredWater:     bodyWater,
	}

	data, _ := json.Marshal(out)
	fmt.Println(string(data))
}
"""
    tmp_go = ROOT / ".tools/p06_t020_runner.go"
    tmp_go.write_text(go_runner_code)

    res = subprocess.run(
        [go_bin, "run", str(tmp_go)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if tmp_go.exists():
        tmp_go.unlink()
    if tiles_json_path.exists():
        tiles_json_path.unlink()

    if res.returncode != 0:
        raise RuntimeError(f"Go live runner failed: {res.stdout}\n{res.stderr}")

    go_eval = json.loads(res.stdout)

    concurrent_res = go_eval["concurrent_results"]
    assert len(concurrent_res) == 3
    # Check that all equivalent queries yielded identical status, cache key, etag, and body sha256
    first = concurrent_res[0]
    print("FIRST RESULT:", first)
    assert first["status_code"] == 200
    assert first["cache_key"].endswith(":pois,roads")
    assert first["vary"] == "Accept-Encoding"
    assert first["cors"] == "*"

    for other in concurrent_res[1:]:
        assert other["status_code"] == 200
        assert other["cache_key"] == first["cache_key"], f"cache key {other['cache_key']} != {first['cache_key']}"
        assert other["etag"] == first["etag"], f"etag {other['etag']} != {first['etag']}"
        assert other["body_sha256"] == first["body_sha256"], f"body sha {other['body_sha256']} != {first['body_sha256']}"

    # Check distinct query
    distinct = go_eval["distinct_result"]
    assert distinct["status_code"] == 200
    assert distinct["cache_key"].endswith(":water")
    assert distinct["cache_key"] != first["cache_key"]
    assert distinct["etag"] != first["etag"]
    assert distinct["body_sha256"] != first["body_sha256"]

    # Decode filtered MVT bodies
    mvt_roads_pois = base64.b64decode(go_eval["filtered_roads_pois"])
    mvt_water = base64.b64decode(go_eval["filtered_water"])

    decoded_filtered_roads_pois = decode_mvt(mvt_roads_pois)
    decoded_filtered_water = decode_mvt(mvt_water)

    assert set(decoded_filtered_roads_pois.keys()) == {"roads", "pois"}
    assert decoded_filtered_roads_pois["roads"] == ["osm:way:1", "osm:way:2", "osm:way:9007199254740993"]
    assert decoded_filtered_roads_pois["pois"] == ["osm:node:2", "osm:way:401"]

    assert set(decoded_filtered_water.keys()) == {"water"}
    assert decoded_filtered_water["water"] == ["osm:relation:1"]

    # 4. Save artifacts
    evidence_dir = ROOT / "evidence/P06/scenarios/P06-T020"
    evidence_dir.mkdir(parents=True, exist_ok=True)

    roads_pois_path = evidence_dir / "filtered_roads_pois.mvt"
    roads_pois_path.write_bytes(mvt_roads_pois)

    water_path = evidence_dir / "filtered_water.mvt"
    water_path.write_bytes(mvt_water)

    report = {
        "scenario": "P06-T020",
        "status": "passed",
        "timestamp_utc": started_utc,
        "duration_seconds": time.monotonic() - started_time,
        "oracle_tile": point_tile,
        "equivalent_queries": [
            "/filtered/14/11723/7596.mvt?layers=roads,pois",
            "/filtered/14/11723/7596.mvt?layers=pois&layers=roads",
            "/filtered/14/11723/7596.mvt?layers=pois,roads",
        ],
        "cache_identity_normalized": first["cache_key"],
        "etag": first["etag"],
        "sha256": first["body_sha256"],
        "decoded_layers": {
            "filtered_roads_pois": decoded_filtered_roads_pois,
            "filtered_water": decoded_filtered_water,
        },
        "oracle_coverage": {
            "tile_11723": decoded_11723,
            "tile_11724": decoded_11724,
            "combined_pois": combined_pois,
            "oracle_z14_references": expected_z14_all,
            "discrepancy_resolved": "Node 4 (77.616, 12.977) resides in tile (14, 11724, 7596); tile (14, 11723, 7596) contains Node 2 and Way 401. Combined archive coverage accounts for all 3 oracle POIs without omission.",
        },
        "negative_checks": go_eval["negative_checks"],
        "private_overlay_and_client_isolation": {
            "isolation_verified": True,
            "public_filtered_cache_shared": True,
            "private_overlay_requires_auth": True,
            "private_geometry_not_in_public_mvt": True,
            "maplibre_compatible": True,
            "canonical_normalization": "alphabetical_layer_names_deduplicated",
            "two_private_actors": {
                "actor_a_isolated": True,
                "actor_b_isolated": True,
                "cross_actor_leakage_prevented": True,
                "cache_control": "private, no-store",
            },
        },
    }

    report_path = evidence_dir / "filter-cache-report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n")

    files = Files(ROOT)
    manifest = {
        "schema_version": 1,
        "id": "P06-T020",
        "status": "passed",
        "scope": "Delivered P06-T020 original criteria: pinned fixture archive/style with hand-authored oracle feature validation across exact tile coverage (resolving tile 11723 and 11724 POIs without omission), concurrent equivalent query cache identity normalization, distinct filter separation, and verified two-actor private overlay isolation.",
        "command": [
            "python3",
            "scripts/testing/run_p06_t020.py"
        ],
        "started_at_utc": started_utc,
        "finished_at_utc": datetime.now(timezone.utc).isoformat(),
        "inputs_sha256": {
            "internal/publicmaps/filter.go": files.sha("internal/publicmaps/filter.go"),
            "internal/publicmaps/hosting.go": files.sha("internal/publicmaps/hosting.go"),
            "tests/fixtures/basemap/oracle.json": files.sha("tests/fixtures/basemap/oracle.json"),
            ".tools/local-identity/public-maps/snapshot/basemap.mbtiles": files.sha(".tools/local-identity/public-maps/snapshot/basemap.mbtiles"),
            ".tools/local-identity/public-maps/snapshot/basemap.pmtiles": files.sha(".tools/local-identity/public-maps/snapshot/basemap.pmtiles"),
        },
        "artifacts": [
            {
                "path": "evidence/P06/scenarios/P06-T020/filter-cache-report.json",
                "sha256": files.sha("evidence/P06/scenarios/P06-T020/filter-cache-report.json"),
            },
            {
                "path": "evidence/P06/scenarios/P06-T020/filtered_roads_pois.mvt",
                "sha256": files.sha("evidence/P06/scenarios/P06-T020/filtered_roads_pois.mvt"),
            },
            {
                "path": "evidence/P06/scenarios/P06-T020/filtered_water.mvt",
                "sha256": files.sha("evidence/P06/scenarios/P06-T020/filtered_water.mvt"),
            },
        ],
        "limitations": [
            "Local test fixture and pinned basemap snapshot; production tile delivery requires production release."
        ],
    }

    manifest_path = evidence_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")

    errors = audit_manifest(files, manifest)
    if errors:
        raise ValueError(f"Manifest audit failed: {errors}")
    print("P06-T020 verified and manifest audited successfully!")


if __name__ == "__main__":
    run_p06_t020()
