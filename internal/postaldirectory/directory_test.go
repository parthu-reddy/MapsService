package postaldirectory

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

const header = "circlename,regionname,divisionname,officename,pincode,officetype,delivery,district,statename,latitude,longitude\n"

func fixture(t *testing.T, raw string) Config {
	t.Helper()
	dir, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	path := filepath.Join(dir, "directory.csv")
	os.WriteFile(path, []byte(raw), 0600)
	h := sha256.Sum256([]byte(raw))
	return Config{path, hex.EncodeToString(h[:])}
}
func TestDirectoryPreservesOfficeRowsPINTextUnknownStatusAndMissingGeometry(t *testing.T) {
	ctx := context.Background()
	c := fixture(t, header+"Circle,Region,Division,First,012345,BO,Delivery,District,State,12.000000000000001,77.000000000000001\nCircle,Region,Division,Second,012345,SO,Delivery,District,State,999,77\n")
	d, e := Open(ctx, c)
	if e != nil {
		t.Fatal(e)
	}
	rows, e := d.Offices(ctx, "012345")
	if e != nil || len(rows) != 2 || d.Codes() != 1 || d.Rows != 2 || d.InvalidCoordinates != 1 {
		t.Fatal(d, e)
	}
	var first, second map[string]any
	json.Unmarshal(rows[0], &first)
	json.Unmarshal(rows[1], &second)
	if first["status"] != "unknown" || second["coordinates"] != nil || !strings.Contains(string(rows[0]), "77.000000000000001") {
		t.Fatal("source facts invented or rounded")
	}
	rows[0][0] = 'x'
	again, _ := d.Offices(ctx, "012345")
	if again[0][0] != '{' {
		t.Fatal("mutable result poisoned store")
	}
	unknown, _ := d.Offices(ctx, "12345")
	if len(unknown) != 0 {
		t.Fatal("numeric PIN coercion")
	}
	os.WriteFile(c.Path, []byte("changed"), 0600)
	if _, e = d.Offices(ctx, "012345"); e == nil {
		t.Fatal("changed directory served")
	}
}
func TestDirectoryRejectsBadSourceLayoutHashAndCancellation(t *testing.T) {
	ctx := context.Background()
	for _, raw := range []string{strings.Replace(header, "officename", "name", 1), header + "a,b,c,Office,12345,BO,Delivery,D,S,12,77\n"} {
		if _, e := Open(ctx, fixture(t, raw)); e == nil {
			t.Fatal("bad source admitted")
		}
	}
	c := fixture(t, header+"a,b,c,Office,012345,BO,Delivery,D,S,12,77\n")
	c.SHA = strings.Repeat("0", 64)
	if _, e := Open(ctx, c); e == nil {
		t.Fatal("wrong hash admitted")
	}
	cancelled, cancel := context.WithCancel(ctx)
	cancel()
	if _, e := Open(cancelled, c); e == nil {
		t.Fatal("cancel ignored")
	}
}
