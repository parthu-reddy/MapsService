//go:build integration

package postal

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/metadata"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/server"
)

type cacheActor struct {
	subject string
	expiry  time.Time
}

func (a cacheActor) Authority() (string, string, bool, time.Time) {
	return "urn:owned-cache-security", a.subject, true, a.expiry
}

// prepareCacheSecurity shares the real two-connection postal fixture with
// native area/metadata authority and HTTP projections. Private metadata has no
// response cache: the public Valkey cache must never become private authority.
func prepareCacheSecurity(t *testing.T, ctx context.Context, admin *pgx.Conn, pool *pgxpool.Pool, postal *httptest.Server, postalPath string) (func(), func()) {
	t.Helper()
	a, b := cacheActor{"A", time.Now().Add(time.Hour)}, cacheActor{"B", time.Now().Add(time.Hour)}
	for _, p := range []cacheActor{a, b} {
		if _, err := admin.Exec(ctx, `INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('urn:owned-cache-security',$1,'editor',true)`, p.subject); err != nil {
			t.Fatal(err)
		}
	}
	authority := access.Store{DB: pool}
	v, err := areas.NewCandidateValidator(ctx, pool, "00000000-0000-4000-8000-000000000701", "synthetic")
	if err != nil {
		t.Fatal(err)
	}
	doc, err := areas.Decode(strings.NewReader(`{"name":"Owned cache subject","attributes":{},"geometry":{"type":"Polygon","coordinates":[[[1,1],[1.01,1],[1.01,1.01],[1,1.01],[1,1]]]}}`))
	if err != nil {
		t.Fatal(err)
	}
	area, err := (areas.Repository{Authority: authority, Validator: v}).Create(ctx, a, "cache-security-area-key", doc)
	if err != nil {
		t.Fatal(err)
	}
	store := metadata.SpatialStore{Authority: authority}
	record, err := metadata.DecodeRecord(strings.NewReader(fmt.Sprintf(`{"schema_version":1,"subject_kind":"custom_area","subject_id":%q,"subject_revision":"1","attributes":{"canary":"PRIVATE_CACHE_OUTAGE_CANARY","false":false,"zero":0}}`, area.ResourceID)))
	if err != nil {
		t.Fatal(err)
	}
	created, err := store.CreateAreaRecord(ctx, a, "cache-security-record-key", record)
	if err != nil {
		t.Fatal(err)
	}
	for _, id := range []string{area.ResourceID, created.ResourceID} {
		if err = authority.Grant(ctx, a, id, 1, "urn:owned-cache-security", "B", []string{"read"}); err != nil {
			t.Fatal(err)
		}
	}
	host := func(p access.Identity) *httptest.Server {
		return httptest.NewTLSServer(server.HandlerWithTelemetry("spatial", metadata.Handler(store, func(*http.Request) access.Identity { return p }), nil, httpapi.NewTelemetry("spatial", io.Discard)))
	}
	owner, granted := host(a), host(b)
	t.Cleanup(owner.Close)
	t.Cleanup(granted.Close)
	read := func(h *httptest.Server) (int, []byte, error) {
		r, err := h.Client().Get(h.URL + "/api/v1/metadata/records/" + created.ResourceID)
		if err != nil {
			return 0, nil, err
		}
		defer r.Body.Close()
		raw, err := io.ReadAll(io.LimitReader(r.Body, metadata.RecordBytes+4096))
		if r.Header.Get("Cache-Control") != "private, no-store" {
			return 0, nil, fmt.Errorf("private metadata cache policy")
		}
		return r.StatusCode, raw, err
	}
	code, oracle, err := read(granted)
	if err != nil || code != 200 || !bytes.Contains(oracle, []byte("PRIVATE_CACHE_OUTAGE_CANARY")) {
		t.Fatal("warm metadata", code, err)
	}
	stop, done := make(chan struct{}), make(chan struct{})
	var arrivals atomic.Int32
	failures := make(chan error, 1)
	reportFailure := func(err error) {
		select {
		case failures <- err:
		default:
		}
	}
	go func() {
		defer close(done)
		for {
			select {
			case <-stop:
				return
			default:
			}
			r, err := postal.Client().Get(postal.URL + postalPath)
			if err != nil {
				reportFailure(err)
				return
			}
			raw, err := io.ReadAll(io.LimitReader(r.Body, OutputLimit+1))
			r.Body.Close()
			if err != nil || r.StatusCode != 200 || bytes.Contains(raw, []byte("PRIVATE_CACHE_OUTAGE_CANARY")) {
				reportFailure(fmt.Errorf("postal outage semantics %d", r.StatusCode))
				return
			}
			arrivals.Add(1)
			select {
			case <-stop:
				return
			case <-time.After(20 * time.Millisecond):
			}
		}
	}()
	var once sync.Once
	end := func() { once.Do(func() { close(stop); <-done }) }
	t.Cleanup(end)
	deadline := time.Now().Add(time.Second)
	for arrivals.Load() == 0 && time.Now().Before(deadline) {
		time.Sleep(time.Millisecond)
	}
	if arrivals.Load() == 0 {
		t.Fatal("live postal traffic did not start")
	}
	var revoked atomic.Bool
	denied := 0
	during := func() {
		var wg sync.WaitGroup
		for i := 0; i < 8; i++ {
			wg.Add(1)
			go func() {
				defer wg.Done()
				after := revoked.Load()
				status, raw, err := read(granted)
				if err != nil || (status != 200 && status != 404) || (after && status != 404) || (status == 404 && bytes.Contains(raw, []byte("PRIVATE_CACHE_OUTAGE_CANARY"))) {
					reportFailure(fmt.Errorf("concurrent authority boundary %d", status))
				}
			}()
		}
		if err := authority.Revoke(ctx, a, created.ResourceID, 1, "urn:owned-cache-security", "B"); err != nil {
			t.Fatal(err)
		}
		revoked.Store(true)
		wg.Wait()
		for i := 0; i < 24; i++ {
			status, raw, err := read(granted)
			if err != nil || status != 404 || bytes.Contains(raw, []byte("PRIVATE_CACHE_OUTAGE_CANARY")) {
				t.Fatal("revoked response during outage", status, err)
			}
			denied++
		}
		status, raw, err := read(owner)
		if err != nil || status != 200 || !bytes.Equal(raw, oracle) {
			t.Fatal("owner metadata changed during outage", status, err)
		}
	}
	finish := func() {
		for i := 0; i < 8; i++ {
			status, raw, err := read(granted)
			if err != nil || status != 404 || bytes.Contains(raw, []byte("PRIVATE_CACHE_OUTAGE_CANARY")) {
				t.Fatal("revived grant on refill", status, err)
			}
			denied++
		}
		end()
		select {
		case err := <-failures:
			t.Fatal(err)
		default:
		}
		var epoch int64
		if err := admin.QueryRow(ctx, `SELECT epoch FROM spatial.resource_authorities WHERE id=$1`, created.ResourceID).Scan(&epoch); err != nil || epoch < 3 {
			t.Fatal("authority epoch did not advance", epoch, err)
		}
		data := map[string]any{"postal_live_arrivals": arrivals.Load(), "post_revoke_denials": denied, "concurrent_private_readers": 8, "authority_epoch": epoch, "pool_max": pool.Config().MaxConns, "pool_total": pool.Stat().TotalConns(), "pool_acquired": pool.Stat().AcquiredConns(), "private_cache_policy": "private, no-store", "scope": "Actual Valkey stop/start, live postal HTTP and native metadata grant/revoke HTTP; fixed fixture principals, no Java login or production rating."}
		raw, err := json.MarshalIndent(data, "", "  ")
		if err != nil {
			t.Fatal(err)
		}
		if err = os.WriteFile("/results/cache-authority.json", raw, 0600); err != nil {
			t.Fatal(err)
		}
	}
	return during, finish
}
