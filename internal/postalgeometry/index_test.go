package postalgeometry

import (
	"context"
	"encoding/json"
	"mapsservice.local/maps/internal/platform/digest"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

const first = `{"type":"Feature","properties":{"Pincode":"012345","Office_Name":"Original"},"geometry":{"type":"Polygon","coordinates":[[[77.000000000000001,12],[78,12],[78,13],[77.000000000000001,12]],[[77.2,12.2],[77.3,12.2],[77.3,12.3],[77.2,12.2]]]}}`
const second = `{"type":"Feature","properties":{"Pincode":"999999"},"geometry":{"type":"MultiPolygon","coordinates":[[[[80,12],[81,12],[81,13],[80,12]]],[[[82,12],[83,12],[83,13],[82,12]]]]}}`

func fixture(t *testing.T, body string) (string, string) {
	t.Helper()
	dir, e := filepath.EvalSymlinks(t.TempDir())
	if e != nil {
		t.Fatal(e)
	}
	path := filepath.Join(dir, "source.geojson")
	if e = os.WriteFile(path, []byte(body), 0600); e != nil {
		t.Fatal(e)
	}
	return path, digest.Hex([]byte(body))
}
func collection(body string) string {
	return `{"type":"FeatureCollection","crs":{"type":"name","properties":{"name":"urn:ogc:def:crs:OGC:1.3:CRS84"}},"features":[ ` + body + ` ]}`
}
func seal(t *testing.T, path string, m Manifest) Config {
	t.Helper()
	raw, _ := json.Marshal(m)
	index := filepath.Join(filepath.Dir(path), "index.json")
	os.WriteFile(index, raw, 0600)
	return Config{Source: path, Index: index, IndexSHA: digest.Hex(raw)}
}
func TestOriginalRangesPrecisionHolesPartsAndIndependentByteReads(t *testing.T) {
	ctx := context.Background()
	path, sha := fixture(t, collection(second+",\n "+first))
	m, e := Inspect(ctx, path, sha)
	if e != nil || len(m.Rows) != 2 || m.Rows[0].Code != "012345" || m.Rows[0].Vertices != 8 || m.Rows[1].Vertices != 8 || m.Vertices != 16 {
		t.Fatal(m, e)
	}
	data, _ := os.ReadFile(path)
	for _, row := range m.Rows {
		raw := data[row.Offset : row.Offset+int64(row.Bytes)]
		expected := first
		if row.Code == "999999" {
			expected = second
		}
		if string(raw) != expected || digest.Hex(raw) != row.SHA {
			t.Fatal("byte range changed source", row)
		}
	}
	c := seal(t, path, m)
	s, e := Open(ctx, c)
	if e != nil {
		t.Fatal(e)
	}
	defer s.Close()
	g, e := s.Read(ctx, "012345")
	var f Feature
	json.Unmarshal([]byte(first), &f)
	if e != nil || string(g) != string(f.Geometry) || !strings.Contains(string(g), "77.000000000000001") {
		t.Fatal("canonical geometry rounded or hole changed", string(g), e)
	}
	g, e = s.Read(ctx, "999999")
	json.Unmarshal([]byte(second), &f)
	if e != nil || string(g) != string(f.Geometry) {
		t.Fatal("island parts changed")
	}
	if s.Has("12345") {
		t.Fatal("PIN coerced")
	}
	if _, e = s.Read(ctx, "111111"); e == nil {
		t.Fatal("missing geometry fabricated")
	}
	cancelled, cancel := context.WithCancel(ctx)
	cancel()
	if _, e = s.Read(cancelled, "012345"); e == nil {
		t.Fatal("cancel ignored")
	}
	os.WriteFile(path, []byte("changed"), 0600)
	if _, e = s.Read(ctx, "012345"); e == nil {
		t.Fatal("changed source served")
	}
}
func TestOriginalSourceMalformedDuplicateCRSAndSourceIdentityRefuse(t *testing.T) {
	for _, raw := range []string{collection(first + "," + first), strings.Replace(collection(first), `"Pincode":"012345"`, `"Pincode":"012345","Pincode":"999999"`, 1), strings.Replace(collection(first), "CRS84", "EPSG:3857", 1), strings.Replace(collection(first), `"Polygon"`, `"Point"`, 1), strings.Replace(collection(first), "78,13", "181,13", 1), strings.Replace(collection(first), "[77.2,12.2]]]", "[77.21,12.2]]]", 1), collection(first) + "{}", strings.Replace(collection(first), `"type":"FeatureCollection"`, `"type":"FeatureCollection","type":"FeatureCollection"`, 1)} {
		path, sha := fixture(t, raw)
		if _, e := Inspect(context.Background(), path, sha); e == nil {
			t.Fatal("invalid source accepted", raw)
		}
	}
	path, sha := fixture(t, collection(first))
	if _, e := Inspect(context.Background(), path, strings.Repeat("0", 64)); e == nil {
		t.Fatal("wrong hash accepted")
	}
	link := filepath.Join(filepath.Dir(path), "link")
	os.Symlink(path, link)
	if _, e := Inspect(context.Background(), link, sha); e == nil {
		t.Fatal("source alias accepted")
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, e := Inspect(ctx, path, sha); e == nil {
		t.Fatal("cancel ignored")
	}
}
func TestIndexHashRangeIdentityAndDisplayBudgetRemainSeparate(t *testing.T) {
	path, sha := fixture(t, collection(first))
	m, e := Inspect(context.Background(), path, sha)
	if e != nil {
		t.Fatal(e)
	}
	c := seal(t, path, m)
	bad := c
	bad.IndexSHA = strings.Repeat("0", 64)
	if _, e := Open(context.Background(), bad); e == nil {
		t.Fatal("wrong index admitted")
	}
	m.Rows[0].Offset++
	c = seal(t, path, m)
	s, e := Open(context.Background(), c)
	if e != nil {
		t.Fatal(e)
	}
	defer s.Close()
	if _, e = s.Read(context.Background(), "012345"); e == nil {
		t.Fatal("wrong range served")
	}
	m.Rows[0].Offset--
	m.Production = true
	c = seal(t, path, m)
	if _, e := Open(context.Background(), c); e == nil {
		t.Fatal("unadmitted adapter accepted production marker")
	}
}
