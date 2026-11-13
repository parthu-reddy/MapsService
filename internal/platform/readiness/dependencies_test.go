package readiness

import (
	"context"
	"crypto/tls"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

func TestServiceReadinessRequiresExactCurrentContract(t *testing.T) {
	var visits atomic.Int32
	target := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { visits.Add(1) }))
	defer target.Close()
	for _, test := range []struct {
		name, body, media string
		status            int
		want              bool
	}{
		{"ready", `{"service":"spatial","status":"ready"}`, "application/json", 200, true},
		{"live", `{"service":"spatial","status":"live"}`, "application/json", 200, false},
		{"wrong domain", `{"service":"routing","status":"ready"}`, "application/json", 200, false},
		{"unavailable", `{"service":"spatial","status":"ready"}`, "application/json", 503, false},
		{"duplicate", `{"service":"spatial","status":"live","status":"ready"}`, "application/json", 200, false},
		{"trailing", `{"service":"spatial","status":"ready"}{}`, "application/json", 200, false},
		{"empty", `{}`, "application/json", 200, false},
		{"html", `<html>ready</html>`, "text/html", 200, false},
		{"oversize", strings.Repeat(" ", 4097) + `{"service":"spatial","status":"ready"}`, "application/json", 200, false},
		{"redirect", ``, "application/json", 302, false},
	} {
		t.Run(test.name, func(t *testing.T) {
			srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
				w.Header().Set("Content-Type", test.media)
				w.Header().Set("Location", target.URL)
				w.WriteHeader(test.status)
				_, _ = w.Write([]byte(test.body))
			}))
			defer srv.Close()
			probe, err := Service(srv.URL, "spatial", true)
			if err != nil {
				t.Fatal(err)
			}
			ctx, cancel := context.WithTimeout(context.Background(), time.Second)
			defer cancel()
			if (probe(ctx) == nil) != test.want {
				t.Fatal("unexpected readiness result")
			}
		})
	}
	if visits.Load() != 0 {
		t.Fatal("redirect followed")
	}
}

func TestServiceTimeoutTLSAndUnsafeConfiguration(t *testing.T) {
	for _, endpoint := range []string{"", "file:///tmp/private", "http://service/readyz", "https://user:secret@service/readyz", "https://service/readyz?token=canary", "https://service/readyz#private"} {
		if _, err := Service(endpoint, "spatial", false); err == nil {
			t.Fatal("unsafe endpoint accepted")
		}
	}
	tlsServer := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {}))
	defer tlsServer.Close()
	probe, err := Service(tlsServer.URL, "spatial", false)
	if err != nil {
		t.Fatal(err)
	}
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()
	if probe(ctx) == nil {
		t.Fatal("untrusted TLS accepted")
	}
	slow := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { <-r.Context().Done() }))
	defer slow.Close()
	probe, _ = Service(slow.URL, "spatial", true)
	deadline, stop := context.WithTimeout(context.Background(), 20*time.Millisecond)
	defer stop()
	started := time.Now()
	if probe(deadline) == nil || time.Since(started) > time.Second {
		t.Fatal("deadline not enforced")
	}
}

func TestSecretsAndTransportFailClosed(t *testing.T) {
	for _, dsn := range []string{"", "postgres://user:canary@localhost/maps?sslmode=disable", "postgres://user:canary@localhost/maps?sslmode=prefer", "postgres://user:canary@localhost/maps?sslmode=require"} {
		if _, _, err := Database(dsn, false); err == nil {
			t.Fatal("unverified database TLS accepted")
		}
	}
	for _, config := range []*tls.Config{nil, {InsecureSkipVerify: true}, {}} {
		if _, err := Cache("localhost:6379", "", "canary", config, false); err == nil {
			t.Fatal("unverified cache TLS accepted")
		}
	}
	path := filepath.Join(t.TempDir(), "secret")
	for _, body := range []string{"", strings.Repeat("x", 8193)} {
		if err := os.WriteFile(path, []byte(body), 0600); err != nil {
			t.Fatal(err)
		}
		if _, err := secretFile(path); err == nil {
			t.Fatal("invalid secret accepted")
		}
	}
	if _, err := secretFile(filepath.Dir(path)); err == nil {
		t.Fatal("directory accepted as secret")
	}
}

func TestConfiguredNeverAdmitsMissingReleaseOrIdentity(t *testing.T) {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		service := strings.TrimPrefix(r.URL.Path, "/")
		_, _ = w.Write([]byte(`{"service":"` + service + `","status":"ready"}`))
	}))
	defer srv.Close()
	t.Setenv("MAPS_LOCAL_INSECURE_DEPENDENCIES", "true")
	t.Setenv("MAPS_SPATIAL_READINESS_URL", srv.URL+"/spatial")
	t.Setenv("MAPS_ROUTING_READINESS_URL", srv.URL+"/routing")
	t.Setenv("MAPS_DATABASE_DSN_FILE", "")
	t.Setenv("MAPS_CACHE_PASSWORD_FILE", "")
	for _, kind := range []string{"edge", "spatial", "routing"} {
		m, cleanup := Configured(kind)
		defer cleanup()
		start(t, m)
		await(t, func() bool { m.mu.RLock(); defer m.mu.RUnlock(); return !m.checked.IsZero() })
		states, ready := m.Snapshot()
		if ready || states[0].Name != "domain_release" || states[0].Available {
			t.Fatal("missing domain release admitted")
		}
		if kind == "edge" && (states[1].Available || !states[2].Available || !states[3].Available) {
			t.Fatal("wrong dependency or identity state")
		}
	}
}

func TestConfiguredEdgeWiresIdentityReleaseAndDatabase(t *testing.T) {
	identitySrv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(http.StatusOK)
		_, _ = w.Write([]byte(`{"service":"identity","status":"ready"}`))
	}))
	defer identitySrv.Close()

	spatialSrv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"service":"spatial","status":"ready"}`))
	}))
	defer spatialSrv.Close()

	routingSrv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_, _ = w.Write([]byte(`{"service":"routing","status":"ready"}`))
	}))
	defer routingSrv.Close()

	t.Setenv("MAPS_LOCAL_INSECURE_DEPENDENCIES", "true")
	t.Setenv("MAPS_DOMAIN_RELEASE", "00000000-0000-4000-8000-000000000001")
	t.Setenv("MAPS_IDENTITY_READINESS_URL", identitySrv.URL)
	t.Setenv("MAPS_SPATIAL_READINESS_URL", spatialSrv.URL)
	t.Setenv("MAPS_ROUTING_READINESS_URL", routingSrv.URL)

	m, cleanup := Configured("edge")
	defer cleanup()
	start(t, m)
	await(t, func() bool { m.mu.RLock(); defer m.mu.RUnlock(); return !m.checked.IsZero() })
	states, ready := m.Snapshot()
	if !ready {
		t.Fatalf("expected edge to be ready with configured dependencies, got ready=false: %+v", states)
	}
	for _, state := range states {
		if !state.Available {
			t.Fatalf("expected state %s to be available, got unavailable", state.Name)
		}
	}
}

