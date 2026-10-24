package routeinspection

import (
	"context"
	"testing"
	"time"

	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/savedroutes"
)

// Transport grammar refusal is a distinct adapter contract; no native engine or
// database may be touched for these invalid references.
func TestReaderReferencesRefusedBeforeDependencies(t *testing.T) {
	ctx := context.Background()
	for _, parts := range [][]string{{}, {"id"}, {"id", "00"}, {"id", "3"}, {"id", "-1"}, {"bad", "0"}, {"id", "0", "extra"}} {
		_, err := Native(nil, nil, nil, roads.Store{})(ctx, nil, parts, time.Now(), "")
		if err != metadata.ErrEnrichment {
			t.Fatal("native grammar", parts, err)
		}
	}
	for _, parts := range [][]string{{}, {"id"}, {"id", "0"}, {"id", "01"}, {"id", "-1"}, {"id", "9223372036854775808"}, {"id", "1", "extra"}} {
		_, err := Saved(savedroutes.Store{})(ctx, nil, parts, time.Now(), "")
		if err != metadata.ErrEnrichment {
			t.Fatal("saved grammar", parts, err)
		}
		_, err = SavedRoads(savedroutes.Store{}, nil, nil, roads.Store{})(ctx, nil, parts, time.Now(), "")
		if err != metadata.ErrEnrichment {
			t.Fatal("saved road grammar", parts, err)
		}
	}
}
