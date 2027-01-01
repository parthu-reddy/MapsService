//go:build integration

package businessplaces

import (
	"context"
	"fmt"
	"os"
	"reflect"
	"sync"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

// The SQL of the copy against a real PostgreSQL, under the role that the edge has. It needs only the migration of these two
// tables, so any PostgreSQL will do; scripts/businessplaces/probe.py starts a disposable one.

func realTable(t *testing.T) (context.Context, *pgx.Conn, Postgres) {
	t.Helper()
	ctx, cancel := context.WithTimeout(context.Background(), time.Minute)
	t.Cleanup(cancel)
	dsn := os.Getenv("MAPS_BUSINESS_PLACES_FIXTURE")
	admin, err := pgx.Connect(ctx, dsn)
	if err != nil {
		t.Fatal("use scripts/businessplaces/probe.py")
	}
	t.Cleanup(func() { _ = admin.Close(context.Background()) })
	migration, err := os.ReadFile("../platform/database/sql/migrations/0037_business_places.sql")
	if err != nil {
		t.Fatal(err)
	}
	for _, sql := range []string{`DROP SCHEMA IF EXISTS spatial CASCADE`, `DROP ROLE IF EXISTS maps_spatial`, `CREATE ROLE maps_spatial NOLOGIN`, `CREATE SCHEMA spatial`, `GRANT USAGE ON SCHEMA spatial TO maps_spatial`, string(migration)} {
		if _, err = admin.Exec(ctx, sql); err != nil {
			t.Fatal(err)
		}
	}
	config, err := pgxpool.ParseConfig(dsn)
	if err != nil {
		t.Fatal(err)
	}
	config.MaxConns = 2 // as the pool of the edge
	config.ConnConfig.RuntimeParams["role"], config.ConnConfig.RuntimeParams["statement_timeout"] = "maps_spatial", "750"
	pool, err := pgxpool.NewWithConfig(ctx, config)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(pool.Close)
	return ctx, admin, Postgres{pool}
}

func sample(n int) Place {
	return Place{number(n), "SERVICE", fmt.Sprintf("Place's %d ✓", n), []string{"PLUMBER", "ELECTRICIAN"}, [2]float64{77.5, 12.9}, "Asia/Kolkata", []Hours{{1, "09:00", "18:00"}, {2, "22:00", "02:00"}}, ""}
}

func TestTheRealTableKeepsWhatItIsTold(t *testing.T) {
	ctx, _, store := realTable(t)
	now := time.Now().UTC().Truncate(time.Microsecond)
	check := func(err error) {
		t.Helper()
		if err != nil {
			t.Fatal(err)
		}
	}
	state, mine, err := store.Claim(ctx, now, time.Minute)
	if check(err); !mine || state.Whole.Unix() != 0 || state.Heard.Unix() != 0 || state.Refused != nil {
		t.Fatal("a new copy", state, mine)
	}
	if _, mine, err = store.Claim(ctx, now.Add(time.Second), time.Minute); err != nil || mine {
		t.Fatal("claimed twice", err)
	}
	if _, mine, err = store.Claim(ctx, now.Add(time.Minute), time.Minute); err != nil || !mine {
		t.Fatal("not claimed after the wait", err)
	}
	linked, bare := sample(1), sample(2)
	linked.OpenPlaceID, bare.Hours, bare.Categories = "osm:node:7", []Hours{}, []string{}
	taken, err := store.Replace(ctx, []Place{linked, bare}, 10, now, func(old int) bool { return old == 0 })
	if check(err); !taken {
		t.Fatal("not taken")
	}
	places, state, err := store.All(ctx)
	if check(err); !reflect.DeepEqual(places, []Place{linked, bare}) || state.Number != 10 || state.Revision != 1 || !state.Heard.Equal(now) || !state.Whole.Equal(now) {
		t.Fatal(places, state)
	}
	changed := sample(1)
	changed.Name = "Another name"
	check(store.Change(ctx, 10, []Place{changed, sample(3)}, []string{number(2)}, 12, now.Add(time.Hour)))
	check(store.Change(ctx, 10, nil, []string{number(1)}, 99, now)) // from a number that is over
	places, state, err = store.All(ctx)
	if check(err); !reflect.DeepEqual(places, []Place{changed, sample(3)}) || state.Number != 12 || state.Revision != 2 || !state.Heard.Equal(now.Add(time.Hour)) || !state.Whole.Equal(now) {
		t.Fatal(places, state)
	}
	check(store.Change(ctx, 12, nil, nil, 12, now.Add(2*time.Hour)))
	if state, err = store.State(ctx); err != nil || state.Revision != 2 || !state.Heard.Equal(now.Add(2*time.Hour)) {
		t.Fatal("no news is news, but not another copy", state, err)
	}
	taken, err = store.Replace(ctx, nil, 0, now, func(old int) bool { return old != 2 })
	if check(err); taken {
		t.Fatal("taken against the rule")
	}
	if places, state, err = store.All(ctx); err != nil || len(places) != 2 || state.Refused == nil || state.Number != 12 {
		t.Fatal("a refused list changed the copy", places, state, err)
	}
	refusedAt := state.Heard
	check(store.Change(ctx, 12, nil, nil, 13, now.Add(5*time.Hour)))
	if state, err = store.State(ctx); err != nil || state.Number != 13 || !state.Heard.Equal(refusedAt) {
		t.Fatal("a copy whose list is refused does not get younger by changes", state, err)
	}
	bad := sample(5)
	bad.Point[1] = 91
	if _, err = store.Replace(ctx, []Place{sample(4), bad}, 50, now, func(int) bool { return true }); err == nil {
		t.Fatal("the table takes a place that is nowhere")
	}
	if places, state, err = store.All(ctx); err != nil || len(places) != 2 || state.Number != 13 {
		t.Fatal("half a list came in", places, state, err)
	}
}

func TestOnlyOneOfTwoEdgesIsFirst(t *testing.T) {
	ctx, _, store := realTable(t)
	now, first := time.Now(), 0
	var guard sync.Mutex
	var all sync.WaitGroup
	for range 8 {
		all.Go(func() {
			if _, mine, err := store.Claim(ctx, now, time.Minute); err != nil {
				t.Error(err)
			} else if mine {
				guard.Lock()
				first++
				guard.Unlock()
			}
		})
	}
	if all.Wait(); first != 1 {
		t.Fatal("asked by", first)
	}
}

func TestALargeListFitsIntoItsTime(t *testing.T) {
	ctx, _, store := realTable(t)
	places := make([]Place, mostPages*500)
	for i := range places {
		places[i] = sample(i)
	}
	for _, step := range []string{"first", "again"} {
		started := time.Now()
		if taken, err := store.Replace(ctx, places, 1, time.Now(), func(int) bool { return true }); err != nil || !taken {
			t.Fatal(step, err)
		}
		written := time.Since(started)
		started = time.Now()
		got, _, err := store.All(ctx)
		if err != nil || len(got) != len(places) {
			t.Fatal(step, len(got), err)
		}
		t.Log(step, "written in", written, "read in", time.Since(started))
	}
}
