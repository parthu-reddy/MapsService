package countrysearch

import (
	"context"
	"errors"
	"strings"
	"testing"

	"github.com/jackc/pgx/v5"
)

type markerRow struct {
	marker Marker
	err    error
}

func (r markerRow) QueryRow(_ context.Context, sql string, args ...any) pgx.Row {
	if !strings.HasPrefix(sql, "SELECT ") || !strings.Contains(sql, "maps_country_search_release") || len(args) != 0 {
		return markerRow{err: errors.New("unexpected statement")}
	}
	return r
}
func (r markerRow) Scan(into ...any) error {
	if r.err != nil {
		return r.err
	}
	*into[0].(*string), *into[1].(*string), *into[2].(*string), *into[3].(*string) = r.marker.Source, r.marker.Recipe, r.marker.System, r.marker.User
	*into[4].(*bool), *into[5].(*bool) = r.marker.ReadOnly, r.marker.Superuser
	return nil
}

func TestReadMarkerRequiresTheReadOnlyRole(t *testing.T) {
	good := Marker{Source: strings.Repeat("a", 64), Recipe: strings.Repeat("b", 64), System: "1234567890123456789", User: "www-data", ReadOnly: true}
	if m, e := ReadMarker(context.Background(), markerRow{marker: good}); e != nil || m != good {
		t.Fatal("the serving role was refused", e)
	}
	for name, change := range map[string]func(*Marker){
		"writable session":   func(m *Marker) { m.ReadOnly = false },
		"superuser":          func(m *Marker) { m.Superuser = true },
		"another role":       func(m *Marker) { m.User = "postgres" },
		"no source":          func(m *Marker) { m.Source = "" },
		"no recipe":          func(m *Marker) { m.Recipe = "x" },
		"no database system": func(m *Marker) { m.System = "" },
	} {
		bad := good
		change(&bad)
		if m, e := ReadMarker(context.Background(), markerRow{marker: bad}); !errors.Is(e, ErrUnavailable) || m != (Marker{}) {
			t.Error("accepted", name)
		}
	}
	if _, e := ReadMarker(context.Background(), markerRow{err: errors.New("PRIVATE-canary")}); !errors.Is(e, ErrUnavailable) || strings.Contains(e.Error(), "PRIVATE") {
		t.Error("database error escaped", e)
	}
}
