package ingestion

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"mapsservice.local/maps/internal/platform/digest"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestPostalDirectoryContracts(t *testing.T) {
	validate := func(t *testing.T, directory []byte, want string) {
		t.Helper()
		dir := t.TempDir()
		root, err := os.OpenRoot(dir)
		if err != nil {
			t.Fatal(err)
		}
		defer root.Close()
		manifests := map[string]json.RawMessage{}
		for _, role := range []string{"directory", "boundaries", "coverage"} {
			body := directory
			if role != "directory" {
				body, err = os.ReadFile("../../tests/fixtures/ingestion/postal/" + role + ".json")
				if err != nil {
					t.Fatal(err)
				}
			}
			sha := digest.Hex(body)
			uri := "data/originals/sha256/" + sha[:2] + "/" + sha + "/original"
			path := filepath.Join(dir, uri)
			_ = os.MkdirAll(filepath.Dir(path), 0700)
			_ = os.WriteFile(path, body, 0400)
			m := Manifest{SchemaVersion: 1, SourceID: "synthetic-" + role, RecordKind: "original", SHA256: sha, Bytes: int64(len(body)), OriginalURI: uri, CRS: "EPSG:4326", Synthetic: true, Acquisition: "acquired", Availability: "passed"}
			manifests[role], _ = json.Marshal(m)
		}
		p, err := ValidatePostal(context.Background(), root, manifests)
		if want == "" {
			if err != nil || p == nil {
				t.Fatalf("unexpected rejection: %v", err)
			}
			return
		}
		var i *Issue
		if !errors.As(err, &i) || i.Code != want {
			t.Fatalf("want %s got %v", want, err)
		}
	}
	office := func(name string) map[string]any {
		return map[string]any{"source_office_id": "office-one", "postal_code": "012345", "name": name, "status": "unknown"}
	}
	document := func(offices []map[string]any) []byte {
		raw, err := json.Marshal(map[string]any{"schema_version": 1, "country_iso": "IN", "offices": offices})
		if err != nil {
			t.Fatal(err)
		}
		return raw
	}
	for _, size := range []int{255, 256, 257} {
		t.Run(fmt.Sprint("NameBytes", size), func(t *testing.T) {
			want := ""
			if size > 256 {
				want = "INVALID_OFFICE"
			}
			validate(t, document([]map[string]any{office(strings.Repeat("x", size))}), want)
		})
	}
	t.Run("UnicodeBytesNotCharacters", func(t *testing.T) {
		validate(t, document([]map[string]any{office(strings.Repeat("界", 86))}), "INVALID_OFFICE")
	})
	for _, count := range []int{999, 1000, 1001} {
		t.Run(fmt.Sprint("OfficeCount", count), func(t *testing.T) {
			offices := make([]map[string]any, count)
			for n := range offices {
				offices[n] = office("Synthetic")
				offices[n]["source_office_id"] = fmt.Sprint("office-", n)
			}
			want := ""
			if count > 1000 {
				want = "TOO_COMPLEX"
			}
			raw := document(offices)
			if len(raw) > AcquiredLimit {
				t.Fatal("non-target acquired limit exceeded")
			}
			validate(t, raw, want)
		})
	}
	for _, coordinates := range []any{[]any{nil, 1}, []int{1}, []int{1, 1, 1}, []int{181, 1}, map[string]int{"lon": 1, "lat": 1}} {
		t.Run(fmt.Sprint("Coordinates", coordinates), func(t *testing.T) {
			o := office("Synthetic")
			o["coordinates"] = coordinates
			validate(t, document([]map[string]any{o}), "INVALID_COORDINATE")
		})
	}
	t.Run("UnknownStatusAndColumnsAreNotGuessed", func(t *testing.T) {
		o := office("Synthetic")
		o["status"] = "closed"
		validate(t, document([]map[string]any{o}), "INVALID_OFFICE")
		o = office("Synthetic")
		o["pincode"] = "012345"
		validate(t, document([]map[string]any{o}), "INVALID_DIRECTORY")
	})
}
