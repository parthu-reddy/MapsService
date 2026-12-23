package main

import (
	"bytes"
	"context"
	"encoding/json"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/suggest"
)

const (
	osmSHA      = `{"source_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}`
	overtureSHA = `{"source_sha256":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"}`
	cafe        = "overture:0000049d-5431-44b2-8711-a2a83cd4d597"
)

// The state is the square 77..78, 12..13 with a square hole at its middle; the district misses its east side, which
// is closed; the last outline misses too much.
const borders = `{"level":4,"name":"Karnataka","id":1,"missing_ways":0,"lines":[[[77,12],[78,12],[78,13]],[[78,13],[77,13],[77,12]],[[77.4,12.4],[77.6,12.4],[77.6,12.6],[77.4,12.6],[77.4,12.4]]]}
{"level":5,"name":"Bengaluru Urban","id":2,"missing_ways":1,"lines":[[[78,13],[77,13],[77,12],[78,12]]]}
{"level":4,"name":"Open","id":3,"missing_ways":2,"lines":[[[0,0],[99,0],[99,40]]]}
`
const places = `{"id":"osm:node:1","category":"place:city","names":{"name":"ಬೆಂಗಳೂರು","name:en":"Bengaluru"},"population":8000000,"known":true,"point":[77.2,12.2]}
{"id":"osm:node:2","category":"place:suburb","names":{"name":"Halasuru"},"population":0,"known":false,"point":[77.21,12.2]}
{"id":"osm:relation:3","category":"boundary:administrative","names":{"name":"Bengaluru"},"population":0,"known":true,"point":[77.25,12.21]}
{"id":"osm:node:4","category":"amenity:cafe","names":{"name":"Corner House"},"population":0,"known":false,"point":[77.211,12.2]}
{"id":"osm:node:5","category":"place:village","names":{"name":"Hole Village"},"population":0,"known":false,"point":[77.5,12.5]}
{"id":"osm:node:6","category":"railway:subway_entrance","names":{"name":"Halasuru"},"population":0,"known":false,"point":[77.21,12.2]}
{"id":"osm:way:7","category":"highway:primary","names":{"name":"Old Madras Road"},"population":0,"known":false,"point":[77.2101,12.2]}
{"id":"osm:node:8","category":"place:neighbourhood","names":{"name":"Small Part"},"population":0,"known":false,"point":[77.2101,12.2]}
`
const overtures = `{"id":"0000049d-5431-44b2-8711-a2a83cd4d597","category":"amenity:cafe","name":"Truffles","names":{"hi":"ट्रफल्स"},"confidence":0.9,"point":[77.22,12.2],"address":"22, St Marks Road, Near the very long landmark description that nobody wants to read, x","locality":"Bengaluru","region":"","postcode":"560001","website":"https://truffles.example/"}
{"id":"1000049d-5431-44b2-8711-a2a83cd4d597","category":"overture:ice_cream","name":"CORNER HOUSE","names":null,"confidence":0.9,"point":[77.212,12.201],"address":"","locality":"Bengaluru","region":"","postcode":"","website":""}
{"id":"2000049d-5431-44b2-8711-a2a83cd4d597","category":"overture:ice_cream","name":"Corner House","names":null,"confidence":0.9,"point":[77.23,12.2],"address":"","locality":"Bengaluru","region":"","postcode":"","website":""}
{"id":"3000049d-5431-44b2-8711-a2a83cd4d597","category":"overture:dessert","name":"Corner house","names":null,"confidence":0.8,"point":[77.2305,12.2],"address":"","locality":"Bengaluru","region":"","postcode":"","website":""}
`

func sources(t *testing.T) (string, string, string) {
	t.Helper()
	root, e := filepath.EvalSymlinks(t.TempDir())
	if e != nil {
		t.Fatal(e)
	}
	osm, overture := filepath.Join(root, "PRIVATE-canary-osm"), filepath.Join(root, "PRIVATE-canary-overture")
	for path, text := range map[string]string{osm + "/osm.json": osmSHA, osm + "/borders.ndjson": borders, osm + "/places.ndjson": places,
		overture + "/overture.json": overtureSHA, overture + "/overture.ndjson": overtures} {
		os.MkdirAll(filepath.Dir(path), 0700)
		if e := os.WriteFile(path, []byte(text), 0600); e != nil {
			t.Fatal(e)
		}
	}
	return osm, overture, filepath.Join(root, "index")
}

func TestMergesBothSources(t *testing.T) {
	osm, overture, index := sources(t)
	var stdout, logs bytes.Buffer
	if code := run(context.Background(), []string{"--osm", osm, "--overture", overture, "--output", index}, &stdout, &logs); code != 0 {
		t.Fatal(code, stdout.String(), logs.String())
	}
	var result struct {
		Status      string
		Manifest    suggest.Manifest
		ManifestSHA string `json:"manifest_sha256"`
		Merge       map[string]int64
	}
	if json.Unmarshal(stdout.Bytes(), &result) != nil || result.Status != "built" || result.Manifest.Rows != 8 || result.Manifest.OvertureRows != 2 ||
		result.Merge["overture_already_in_osm"] != 1 || result.Merge["overture_repeated"] != 1 || result.Merge["boundaries_dropped"] != 1 || result.Merge["borders_open"] != 1 || strings.Contains(stdout.String()+logs.String(), "canary") {
		t.Fatal(stdout.String(), logs.String())
	}
	x, e := suggest.Open(context.Background(), suggest.Config{Directory: index, ManifestSHA: result.ManifestSHA})
	if e != nil {
		t.Fatal(e)
	}
	defer x.Close()
	for q, want := range map[string][]string{
		"bengal":   {"osm:node:1|Bengaluru|Karnataka"}, // the point stands for the outline
		"halasuru": {"osm:node:2|Halasuru|Bengaluru, Karnataka"},
		"hole":     {"osm:node:5|Hole Village|Bengaluru Urban"}, // inside the inner ring, so not in the state
		"corner":   {"osm:node:4|Corner House|Small Part, Bengaluru, Karnataka", "overture:2000049d-5431-44b2-8711-a2a83cd4d597|Corner House|Bengaluru, Karnataka"},
		"old mad":  {"osm:way:7|Old Madras Road|Halasuru, Bengaluru, Karnataka"},
		"truff":    {cafe + "|Truffles|22, St Marks Road, Bengaluru, Karnataka"},
		"ट्रफ":     {cafe + "|Truffles|22, St Marks Road, Bengaluru, Karnataka"},
	} {
		items, e := x.Suggest(context.Background(), suggest.Query{Text: q, Limit: 10, Languages: []string{"en"}}, nil)
		got := []string{}
		for _, i := range items {
			got = append(got, i.ID+"|"+i.Label+"|"+i.Secondary)
		}
		if e != nil || !slices.Equal(got, want) {
			t.Errorf("%s: %v\n got %q\nwant %q", q, e, got, want)
		}
	}
	p, ok, e := x.Place(cafe, nil)
	if e != nil || !ok || p.Details != (suggest.Details{Street: "22, St Marks Road, Near the very long landmark description that nobody wants to read, x", City: "Bengaluru", State: "Karnataka", Postcode: "560001", Website: "https://truffles.example/"}) {
		t.Errorf("details %v %v %+v", ok, e, p)
	}
}

func TestRefusesAndLeavesNothing(t *testing.T) {
	osm, overture, index := sources(t)
	valid := []string{"--osm", osm, "--overture", overture, "--output", index}
	with := func(flag, value string) []string {
		args := slices.Clone(valid)
		args[slices.Index(args, flag)+1] = value
		return args
	}
	broken := filepath.Join(filepath.Dir(index), "broken")
	os.MkdirAll(broken, 0700)
	os.WriteFile(broken+"/overture.json", []byte(overtureSHA), 0600)
	os.WriteFile(broken+"/overture.ndjson", []byte(overtures[:len(overtures)-30]), 0600)
	for name, c := range map[string]struct {
		args []string
		code string
	}{
		"nothing":         {nil, "INVALID_ARGUMENTS"},
		"no overture":     {with("--overture", ""), "INVALID_ARGUMENTS"},
		"extra argument":  {append(slices.Clone(valid), "more"), "INVALID_ARGUMENTS"},
		"relative output": {with("--output", "index"), "INVALID_ARGUMENTS"},
		"output exists":   {with("--output", osm), "OUTPUT_EXISTS"},
		"missing source":  {with("--osm", index), "SOURCE_UNREADABLE"},
		"cut-off source":  {with("--overture", broken), "SOURCE_UNREADABLE"},
	} {
		var stdout, logs bytes.Buffer
		if code := run(context.Background(), c.args, &stdout, &logs); code != 1 {
			t.Error(name, "exit", code)
		}
		var result struct{ Status, Code string }
		if json.Unmarshal(stdout.Bytes(), &result) != nil || result.Status != "rejected" || result.Code != c.code {
			t.Errorf("%s: %s", name, stdout.String())
		}
		var row map[string]any
		lines := bytes.Split(bytes.TrimSpace(logs.Bytes()), []byte("\n"))
		if json.Unmarshal(lines[len(lines)-1], &row) != nil || row["operation"] != "suggest_build" || row["stage"] == nil || row["run_id"] == nil || row["elapsed_seconds"] == nil || row["error_kind"] != c.code {
			t.Errorf("%s: log %s", name, logs.String())
		}
		if strings.Contains(logs.String()+stdout.String(), "canary") {
			t.Error(name, "printed a path")
		}
		if _, e := os.Lstat(index); !os.IsNotExist(e) {
			t.Fatal(name, "left an output directory")
		}
	}
}
