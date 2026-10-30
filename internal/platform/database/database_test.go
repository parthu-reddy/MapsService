package database

import (
	"testing"
	"testing/fstest"
)

func TestMigrationCatalogue(t *testing.T) {
	for _, names := range [][]string{{"0002_gap.sql"}, {"0001_one.sql", "0001_duplicate.sql"}, {"notes.txt"}, {"0000_zero.sql"}, {}} {
		source := fstest.MapFS{}
		for _, name := range names {
			source["sql/migrations/"+name] = &fstest.MapFile{Data: []byte("SELECT 1;")}
		}
		if _, err := load(source); err == nil {
			t.Fatalf("invalid catalogue accepted: %v", names)
		}
	}
	migrations, err := load(files)
	if err != nil || len(migrations) != 31 || migrations[0].version != 1 || len(migrations[0].checksum) != 64 {
		t.Fatal("embedded catalogue invalid")
	}
}
