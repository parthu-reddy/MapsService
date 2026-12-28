package ingestion

import (
	"bytes"
	"context"
	"encoding/csv"
	"encoding/json"
	"errors"
	"fmt"
	"mapsservice.local/maps/internal/platform/digest"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

const sourceHeader = "circlename,regionname,divisionname,officename,pincode,officetype,delivery,district,statename,latitude,longitude\n"
const sourceSample = `{"type":"FeatureCollection","features":[{"type":"Feature","properties":{"Pincode":"012345","Office_Name":"Source label"},"geometry":{"type":"Polygon","coordinates":[[[77.000000000000001,12],[78,12],[78,13],[77.000000000000001,12]]]}}]}`

func TestPostalSourceMapping(t *testing.T) {
	raw := sourceHeader + "Circle,Region,Division,First,012345,BO,Delivery,District,State,12.000000000000001,77.000000000000001\n" +
		"Circle,Region,Division,Second,012345,SO,Non Delivery,District,State,NA,77\n" +
		"Circle,Region,Division,Other,999999,BO,Delivery,District,State,NA,NA\n"
	p, err := AdaptPostalSource(context.Background(), strings.NewReader(raw), []byte(sourceSample))
	if err != nil {
		t.Fatal(err)
	}
	var directory struct{ Offices []Office }
	if json.Unmarshal(p.Directory, &directory) != nil || len(directory.Offices) != 2 || p.Scanned != 3 || len(p.Rows) != 2 || p.Rows[1].Ordinal != 2 || p.Rows[1].Values[9] != "NA" {
		t.Fatal("source rows or distinct offices lost")
	}
	for _, o := range directory.Offices {
		if o.Status != "unknown" || o.PostalCode != "012345" {
			t.Fatal("invented status or numeric PIN conversion")
		}
	}
	if string(directory.Offices[0].Coordinates) != "[77.000000000000001,12.000000000000001]" || string(directory.Offices[1].Coordinates) != "null" {
		t.Fatal("coordinates rounded or missing values invented")
	}
	if !strings.Contains(string(p.Boundaries), "77.000000000000001") || !strings.Contains(string(p.Boundaries), `"source_properties":{"Office_Name":"Source label","Pincode":"012345"}`) || p.Features[0].ID != "sample-feature-000001" {
		t.Fatal("geometry tokens or source properties lost")
	}
	// Equal content is a distinct source feature, not silently deduplicated.
	doubled := strings.Replace(sourceSample, `}]}`, `},`+strings.TrimSuffix(strings.SplitN(sourceSample, `"features":[`, 2)[1], `]}`)+`]}`, 1)
	p, err = AdaptPostalSource(context.Background(), strings.NewReader(raw), []byte(doubled))
	if err != nil || len(p.Features) != 2 || p.Features[0].ID == p.Features[1].ID {
		t.Fatal("legitimate repeated PIN feature was merged", err)
	}
}

func TestPostalSourceRefusals(t *testing.T) {
	valid := sourceHeader + "Circle,Region,Division,Office,012345,BO,Delivery,District,State,12,77\n"
	for _, c := range []struct{ name, csv, sample, code string }{
		{"unknown_crs", valid, strings.Replace(sourceSample, `"type":"FeatureCollection"`, `"type":"FeatureCollection","crs":"unknown"`, 1), "INVALID_POSTAL_SAMPLE"},
		{"invalid_utf8", strings.Replace(valid, "Office", string([]byte{0xff}), 1), sourceSample, "INVALID_DIRECTORY_CSV"},
		{"layout", strings.Replace(valid, "officename", "office_name", 1), sourceSample, "INVALID_DIRECTORY_LAYOUT"},
		{"column_count", valid + "too,few\n", sourceSample, "INVALID_DIRECTORY_CSV"},
		{"truncated_quote", valid + `"unterminated`, sourceSample, "INVALID_DIRECTORY_CSV"},
		{"numeric_pin", valid, strings.Replace(sourceSample, `"012345"`, `12345`, 1), "INVALID_POSTAL_SAMPLE"},
		{"duplicate_key", valid, strings.Replace(sourceSample, `"Pincode":`, `"Pincode":"999999","Pincode":`, 1), "DUPLICATE_KEY"},
		{"latitude_range", strings.Replace(valid, "12,77", "91,77", 1), sourceSample, "INVALID_COORDINATE"},
		{"nonfinite", strings.Replace(valid, "12,77", "NaN,77", 1), sourceSample, "INVALID_COORDINATE"},
		{"no_match", strings.Replace(valid, "012345", "999999", 1), sourceSample, "NO_SELECTED_OFFICES"},
	} {
		t.Run(c.name, func(t *testing.T) {
			_, err := AdaptPostalSource(context.Background(), strings.NewReader(c.csv), []byte(c.sample))
			var got *Issue
			if !errors.As(err, &got) || got.Code != c.code {
				t.Fatalf("want %s got %v", c.code, err)
			}
		})
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, err := AdaptPostalSource(ctx, strings.NewReader(valid), []byte(sourceSample)); err == nil {
		t.Fatal("cancellation ignored")
	}
}

func TestPostalDerivativeParentPins(t *testing.T) {
	dir := t.TempDir()
	root, err := os.OpenRoot(dir)
	if err != nil {
		t.Fatal(err)
	}
	defer root.Close()
	write := func(body []byte) string {
		t.Helper()
		h := digest.Hex(body)
		p := filepath.Join(dir, "data/originals/sha256", h[:2], h, "original")
		if err := os.MkdirAll(filepath.Dir(p), 0700); err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(p, body, 0600); err != nil {
			t.Fatal(err)
		}
		return h
	}
	csv := sourceHeader + "Circle,Region,Division,Office,012345,BO,Delivery,District,State,12,77\n"
	mapped, err := AdaptPostalSource(context.Background(), strings.NewReader(csv), []byte(sourceSample))
	if err != nil {
		t.Fatal(err)
	}
	manifests := map[string]json.RawMessage{}
	parents := map[string]string{}
	for _, role := range []string{"directory", "boundaries", "coverage"} {
		var body []byte
		if role == "directory" {
			body = mapped.Directory
		} else if role == "boundaries" {
			body = mapped.Boundaries
		} else {
			body, err = os.ReadFile("../../tests/fixtures/ingestion/postal/coverage.json")
			if err != nil {
				t.Fatal(err)
			}
		}
		h := write(body)
		uri := "data/originals/sha256/" + h[:2] + "/" + h + "/original"
		m := map[string]any{"schema_version": 1, "source_id": "adapter-" + role, "record_kind": "original", "sha256": h, "bytes": len(body), "original_object_uri": uri, "crs_declared": "EPSG:4326", "synthetic": false, "acquisition_status": "acquired", "availability_gate": "passed"}
		if role != "coverage" {
			parent := []byte(csv)
			if role == "boundaries" {
				parent = []byte(sourceSample)
			}
			parents[role] = write(parent)
			m["record_kind"] = "derived"
			m["parent_sha256"] = parents[role]
			m["original_object_uri"] = nil
			m["derived_object_uri"] = uri
		}
		manifests[role], _ = json.Marshal(m)
	}
	p, err := ValidatePostalDerivatives(context.Background(), root, manifests)
	if err != nil || p.DirectoryManifest.RecordKind != "derived" || string(p.Manifests["boundaries"]) != string(manifests["boundaries"]) {
		t.Fatal("derived lineage not retained", err)
	}
	if _, err := ValidatePostal(context.Background(), root, manifests); err == nil {
		t.Fatal("ordinary original-only contract relaxed")
	}
	parent := parents["directory"]
	path := filepath.Join(dir, "data/originals/sha256", parent[:2], parent, "original")
	if err := os.WriteFile(path, []byte("corrupt"), 0600); err != nil {
		t.Fatal(err)
	}
	_, err = ValidatePostalDerivatives(context.Background(), root, manifests)
	var got *Issue
	if !errors.As(err, &got) || got.Code != "HASH_MISMATCH" {
		t.Fatal("corrupt parent accepted", err)
	}
	if err := os.Remove(path); err != nil {
		t.Fatal(err)
	}
	_, err = ValidatePostalDerivatives(context.Background(), root, manifests)
	if !errors.As(err, &got) || got.Code != "POSTAL_PARENT_UNAVAILABLE" {
		t.Fatal("absent parent accepted", err)
	}
}

func TestPostalSourceRecordBytes(t *testing.T) {
	for _, size := range []int{65535, 65536, 65537} {
		t.Run(fmt.Sprint(size), func(t *testing.T) {
			row := []string{"", "Region", "Division", "Office", "012345", "BO", "Delivery", "District", "State", "12", "77"}
			other := 0
			for _, v := range row {
				other += len(v)
			}
			row[0] = strings.Repeat("x", size-other)
			var b bytes.Buffer
			b.WriteString(sourceHeader)
			w := csv.NewWriter(&b)
			if err := w.Write(row); err != nil {
				t.Fatal(err)
			}
			w.Flush()
			_, err := AdaptPostalSource(context.Background(), &b, []byte(sourceSample))
			if (err == nil) != (size <= 65536) {
				t.Fatal("decoded record byte boundary", size, err)
			}
		})
	}
}
