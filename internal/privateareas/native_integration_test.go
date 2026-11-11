//go:build integration

package privateareas

import (
	"bytes"
	"context"
	"crypto/tls"
	"crypto/x509"
	"github.com/jackc/pgx/v5/pgxpool"
	"io"
	"mapsservice.local/maps/internal/areas"
	"net/http"
	"os"
	"os/exec"
	"strings"
	"syscall"
	"testing"
	"time"
)

type nativeAreaPrincipal struct{}

func (nativeAreaPrincipal) Authority() (string, string, bool, time.Time) {
	return "urn:owned-private-area-runtime", "11111111-1111-4111-8111-111111111111", false, time.Now().Add(time.Minute)
}
func nativeConfiguration(t *testing.T) Config {
	t.Helper()
	path := os.Getenv("MAPS_PRIVATE_AREA_CONTRACT_FILE")
	if path == "" {
		t.Skip("use the owned private-area native contract fixture")
	}
	c, err := Load(path)
	if err != nil {
		t.Fatal("native configuration unavailable")
	}
	return c
}
func TestNativePrivateAreaDependenciesUseVerifiedSpatialPool(t *testing.T) {
	c := nativeConfiguration(t)
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	repo, close, err := Open(ctx, c)
	defer close()
	if err != nil || repo == nil {
		t.Fatal("verified spatial dependencies unavailable")
	}
	d, err := areas.Decode(strings.NewReader(`{"name":"Native runtime contract","attributes":{"decimal":0.12345678901234567890123456789},"geometry":{"type":"Polygon","coordinates":[[[77,12],[77.1,12],[77.1,12.1],[77,12.1],[77,12]]]}}`))
	if err != nil {
		t.Fatal("native document invalid")
	}
	receipt, err := repo.Create(ctx, nativeAreaPrincipal{}, "native-area-runtime-key-0001", d)
	if err != nil {
		t.Fatal("native domain mutation refused")
	}
	view, err := repo.GetSavedView(ctx, nativeAreaPrincipal{}, receipt.ResourceID)
	if err != nil || view.Revision != 1 || view.Summary == nil || !strings.Contains(view.DocumentJSON, "0.12345678901234567890123456789") {
		t.Fatal("native runtime lost canonical saved view")
	}
}
func TestNativePrivateAreaValidationHasIndependentConnections(t *testing.T) {
	c := nativeConfiguration(t)
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	repo, close, err := Open(ctx, c)
	defer close()
	if err != nil {
		t.Fatal("verified spatial dependencies unavailable")
	}
	pool := repo.Authority.DB.(*pgxpool.Pool)
	for i := int32(0); i < pool.Config().MaxConns; i++ {
		conn, err := pool.Acquire(ctx)
		if err != nil {
			t.Fatal("could not occupy the authority pool")
		}
		defer conn.Release()
	}
	d, err := areas.Decode(strings.NewReader(`{"name":"Native pool contract","attributes":{},"geometry":{"type":"Polygon","coordinates":[[[77,12],[77.1,12],[77.1,12.1],[77,12.1],[77,12]]]}}`))
	if err != nil {
		t.Fatal("native document invalid")
	}
	if _, err := repo.Validator.Validate(ctx, d); err != nil {
		t.Fatal("geometry validation waited on the occupied authority pool")
	}
}

func TestNativePrivateAreaDependenciesRejectPrivilegedLogin(t *testing.T) {
	c := nativeConfiguration(t)
	c.DatabaseFile = "/run/maps/areas-super-dsn"
	repo, close, err := Open(context.Background(), c)
	defer close()
	if err == nil || repo != nil {
		t.Fatal("privileged database login was admitted")
	}
}

func TestNativePrivateAreaConfiguredEdgeMountsOnlyThroughMutualTLSGuard(t *testing.T) {
	path := os.Getenv("MAPS_PRIVATE_AREA_EDGE_BIN")
	if path == "" {
		t.Skip("use the owned configured edge contract fixture")
	}
	ca, err := os.ReadFile("/run/maps/gateway-ca.pem")
	roots := x509.NewCertPool()
	if err != nil || !roots.AppendCertsFromPEM(ca) {
		t.Fatal("owned edge trust unavailable")
	}
	cert, err := tls.LoadX509KeyPair("/run/maps/probe-client.pem", "/run/maps/probe-client-key.pem")
	if err != nil {
		t.Fatal("owned gateway client certificate unavailable")
	}
	transport := &http.Transport{TLSClientConfig: &tls.Config{MinVersion: tls.VersionTLS12, ServerName: "edge", RootCAs: roots, Certificates: []tls.Certificate{cert}}}
	defer transport.CloseIdleConnections()
	client := &http.Client{Transport: transport, Timeout: 600 * time.Millisecond}
	ctx, cancel := context.WithTimeout(context.Background(), 12*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, path)
	cmd.Env = []string{"MAPS_LISTEN_ADDR=127.0.0.1:8780", "MAPS_JAVA_IDENTITY_CONFIG=/run/maps/java-adapter.json", "MAPS_PRIVATE_AREAS_CONFIG=/run/maps/areas-config.json"}
	cmd.Cancel = func() error { return cmd.Process.Signal(syscall.SIGTERM) }
	cmd.WaitDelay = 2 * time.Second
	var logs bytes.Buffer
	cmd.Stdout, cmd.Stderr = &logs, &logs
	if cmd.Start() != nil {
		t.Fatal("owned configured edge could not start")
	}
	done := make(chan struct{})
	go func() { _ = cmd.Wait(); close(done) }()
	defer func() {
		cancel()
		<-done
		if t.Failed() {
			for _, kind := range []string{"invalid Maps Java identity configuration", "invalid Maps gateway TLS configuration", "Maps Java identity dependencies unavailable", "stage=database_schema", "stage=coverage", "stage=configuration"} {
				if strings.Contains(logs.String(), kind) {
					t.Log("edge diagnostic class:", kind)
				}
			}
		}
	}()
	status := func(path string, spoof bool) int {
		r, e := http.NewRequestWithContext(ctx, "GET", "https://127.0.0.1:8780"+path, nil)
		if e != nil {
			return 0
		}
		if spoof {
			r.Header.Set("X-User-Id", "fixture-spoof")
		}
		response, e := client.Do(r)
		if e != nil {
			return 0
		}
		defer response.Body.Close()
		_, _ = io.Copy(io.Discard, response.Body)
		return response.StatusCode
	}
	for status("/api/v1/capabilities", false) != 200 {
		select {
		case <-done:
			t.Fatal("configured edge exited before readiness")
		case <-ctx.Done():
			t.Fatal("configured edge did not become ready")
		case <-time.After(50 * time.Millisecond):
		}
	}
	if got := status("/api/v1/areas", false); got != 401 {
		t.Fatal("configured private area mount did not require a current session", got)
	}
	if got := status("/api/v1/areas", true); got != 403 {
		t.Fatal("forged identity header reached the configured area handler", got)
	}
	if got := status("/api/v1/areas-neighbor", false); got != 404 {
		t.Fatal("configured area mount widened its path prefix", got)
	}
}
