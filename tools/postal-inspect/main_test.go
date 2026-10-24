package main

import (
	"strings"
	"testing"
)

const a = `{"type":"Feature","properties":{"Pincode":"110001","note":"हिन्दी"},"geometry":{"type":"Polygon","coordinates":[[[77,12],[78,12],[78,13],[77,12]]]}}`
const b = `{"type":"Feature","properties":{"Pincode":"682553"},"geometry":{"type":"MultiPolygon","coordinates":[[[[72,10],[73,10],[73,11],[72,10]],[[72.1,10.1],[72.2,10.1],[72.2,10.2],[72.1,10.1]]]]}}`

func collection(features string) string {
	return `{"type":"FeatureCollection","features":[` + features + `]}`
}
func TestIndependentCountsAndOrderInvariantFingerprint(t *testing.T) {
	x, s, e := inspect(strings.NewReader(collection(a+","+b)), 10000, 3)
	if e != nil {
		t.Fatal(e)
	}
	if x.Features != 2 || x.UniquePINs != 2 || x.Parts != 2 || x.Holes != 1 || x.Vertices != 12 || x.GeometryErrorCount != 0 || len(s) != 2 {
		t.Fatalf("unexpected independent counts: %+v", x)
	}
	y, _, e := inspect(strings.NewReader(collection(b+","+a)), 10000, 3)
	if e != nil || x.FeatureSetSHA != y.FeatureSetSHA {
		t.Fatal("feature order changed multiset identity")
	}
	z, _, _ := inspect(strings.NewReader(collection(a+","+a)), 10000, 3)
	if z.DuplicatePINs["110001"] != 2 || z.FeatureSetSHA == x.FeatureSetSHA {
		t.Fatal("duplicates lost")
	}
}
func TestMalformedAndBoundedInputs(t *testing.T) {
	for _, input := range []string{`[]`, `{}`, `{"type":"FeatureCollection","features":null}`, collection(a) + ` {}`, collection(a) + `junk`, `{"type":"FeatureCollection","features":[`, collection(`{"type":"Point"}`)} {
		if _, _, e := inspect(strings.NewReader(input), 10000, 3); e == nil {
			t.Fatalf("accepted malformed input %s", input)
		}
	}
	if _, _, e := inspect(strings.NewReader(`{"type":"FeatureCollection","type":"FeatureCollection","features":[]}`), 10000, 3); e == nil {
		t.Fatal("duplicate root key accepted")
	}
	if _, _, e := inspect(strings.NewReader(collection(a+","+b)), 10000, 1); e == nil {
		t.Fatal("feature limit ignored")
	}
	if _, _, e := inspect(strings.NewReader(collection(a)), 20, 3); e == nil {
		t.Fatal("byte limit ignored")
	}
}

func TestPolygonWrapperNormalizationIsExplicit(t *testing.T) {
	multi := `{"type":"Feature","properties":{"Pincode":"110001","note":"हिन्दी"},"geometry":{"type":"MultiPolygon","coordinates":[[[[77,12],[78,12],[78,13],[77,12]]]]}}`
	x, _, e := inspect(strings.NewReader(collection(a)), 10000, 3)
	if e != nil {
		t.Fatal(e)
	}
	y, _, e := inspect(strings.NewReader(collection(multi)), 10000, 3)
	if e != nil {
		t.Fatal(e)
	}
	if len(x.Index) != 1 || x.Index[0]["properties_sha256"] != y.Index[0]["properties_sha256"] || x.Index[0]["normalized_geometry_sha256"] != y.Index[0]["normalized_geometry_sha256"] {
		t.Fatal("separate property/geometry fingerprints differ")
	}
	if x.FeatureSetSHA == y.FeatureSetSHA || x.NormalizedSHA != y.NormalizedSHA {
		t.Fatal("raw identity and explicit polygon normalization were conflated")
	}
}
func TestGeometryAndPINFailuresStayExplicit(t *testing.T) {
	for _, bad := range []string{
		strings.Replace(a, `[77,12]]]`, `[77,14]]]`, 1),
		strings.Replace(a, `[78,12]`, `[181,12]`, 1),
		strings.Replace(a, `[78,12]`, `[78,12,1]`, 1),
		strings.Replace(a, `"Polygon"`, `"LineString"`, 1),
	} {
		r, _, e := inspect(strings.NewReader(collection(bad)), 10000, 3)
		if e != nil || r.GeometryErrorCount == 0 {
			t.Fatalf("missing geometry finding: %+v %v", r, e)
		}
	}
	r, _, e := inspect(strings.NewReader(collection(strings.Replace(a, `110001`, `bad`, 1))), 10000, 3)
	if e != nil || r.BadPINs != 1 {
		t.Fatal("invalid PIN not reported")
	}
}

func TestTargetedSampleDoesNotUseFirstFeatureFallback(t *testing.T) {
	r, s, e := inspect(strings.NewReader(collection(a+","+b)), 10000, 3, "682553")
	if e != nil || len(s) != 1 || r.SampleFeatures != 1 || !strings.Contains(string(s[0]), "682553") {
		t.Fatal("target selection not exact")
	}
}
