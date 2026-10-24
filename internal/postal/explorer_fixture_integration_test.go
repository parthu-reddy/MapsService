//go:build integration

package postal

import (
	"context"
	"fmt"
	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/platform/server"
	"net/http"
	"testing"
	"time"
)

// This read-model fixture serves the actual handler/store for browser journeys.
// The exact graph builder has its separate P07-W02 proof; this is not admission.
func serveExplorerFixture(t *testing.T, ctx context.Context, admin *pgx.Conn, store *Store) {
	const release = "00000000-0000-4000-8000-000000000701"
	must := func(q string, args ...any) {
		t.Helper()
		if _, e := admin.Exec(ctx, q, args...); e != nil {
			t.Fatal(e)
		}
	}
	must(`INSERT INTO spatial.postal_graphs VALUES($1,$1,$1,'authored-explorer-read-v1')`, release)
	for i := 0; i < 17; i++ {
		code := fmt.Sprintf("230%03d", i)
		if i == 0 {
			code = "234567"
		}
		low, high := float64(i)*4/17, float64(i+1)*4/17
		must(`INSERT INTO spatial.postal_codes VALUES($1,$2,'active',true,true) ON CONFLICT DO NOTHING`, release, code)
		must(`DELETE FROM spatial.postal_boundaries WHERE release_id=$1 AND postal_code=$2`, release, code)
		must(`INSERT INTO spatial.postal_boundaries VALUES($1,$2,ARRAY['authored-browser-edge'],public.ST_Multi(public.ST_MakeEnvelope(4,$3,5,$4,4326)))`, release, code, low, high)
		must(`INSERT INTO spatial.postal_relationships SELECT $1,LEAST('123456',$2),GREATEST('123456',$2),'EDGE_NEIGHBOUR',public.ST_Length(public.ST_MakeLine(public.ST_SetSRID(public.ST_Point(4,$3),4326),public.ST_SetSRID(public.ST_Point(4,$4),4326))::public.geography)`, release, code, low, high)
	}
	must(`INSERT INTO spatial.postal_codes VALUES($1,'678901','active',true,true)`, release)
	must(`INSERT INTO spatial.postal_boundaries VALUES($1,'678901',ARRAY['authored-browser-corner'],public.ST_Multi(public.ST_MakeEnvelope(-1,4,0,5,4326)))`, release)
	must(`INSERT INTO spatial.postal_relationships VALUES($1,'123456','678901','POINT_CONTACT',0)`, release)
	h := server.Handler("spatial", Handler(store))
	srv := &http.Server{Addr: ":8080", Handler: h, ReadHeaderTimeout: 3 * time.Second, ReadTimeout: 5 * time.Second, WriteTimeout: 5 * time.Second, IdleTimeout: 10 * time.Second}
	go func() { <-ctx.Done(); _ = srv.Close() }()
	t.Log("Owned explorer read fixture ready; actual postal HTTP/PostGIS; no production release")
	if e := srv.ListenAndServe(); e != nil && ctx.Err() == nil {
		t.Fatal(e)
	}
}
