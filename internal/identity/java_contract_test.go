package identity

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/digest"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"testing"
)

// Invoked by the existing Java TLS fixture. The ordinary variant mocks storage;
// its explicit native variant uses actual PostgreSQL/Redis and the durable relay.
func TestJavaProducerContract(t *testing.T) {
	path := os.Getenv("MAPS_JAVA_CONTRACT_FIXTURE")
	if path == "" {
		t.Skip("requires owned live Java TLS fixture")
	}
	raw, err := os.ReadFile(path)
	if err != nil {
		t.Fatal("owned fixture unavailable")
	}
	var fixture struct {
		Client      JavaClientConfig `json:"client"`
		Credential  string           `json:"credential"`
		Subject     string           `json:"subject"`
		Session     string           `json:"session"`
		Active      bool             `json:"active"`
		RelayDSN    string           `json:"relay_dsn_file"`
		OTPDelivery string           `json:"otp_delivery_file"`
	}
	if json.Unmarshal(raw, &fixture) != nil {
		t.Fatal("owned fixture invalid")
	}
	client, err := NewJavaClient(fixture.Client)
	if err != nil {
		t.Fatal("client configuration refused")
	}
	defer client.Close()
	decision, err := client.validate(context.Background(), fixture.Credential)
	if !fixture.Active {
		if !errors.Is(err, access.ErrUnauthenticated) {
			t.Fatal("Java inactivity was not refused")
		}
		return
	}
	if err != nil || decision.subject != fixture.Subject || decision.sessionID != fixture.Session {
		t.Fatal("Java producer/Go consumer contract mismatch")
	}
	if fixture.RelayDSN != "" && fixture.OTPDelivery != "" {
		t.Run("RealJavaOtpAndDurableBrowserRelay", func(t *testing.T) {
			runNativeJavaRelayLifecycle(t, fixture.Client, fixture.RelayDSN, fixture.OTPDelivery)
		})
	}
}

// The request peer is the existing trusted in-process fixture boundary. Java mTLS
// and both stores are real; this does not pretend to run a Gateway or a browser.
func runNativeJavaRelayLifecycle(t *testing.T, client JavaClientConfig, dsn, delivery string) {
	t.Helper()
	peer, _ := javaTLS(t)
	config := JavaAdapterConfig{Identity: client, PublicOrigin: "https://maps.test", BasePath: "/", GatewayPeerURI: "spiffe://gateway/maps", RelayDSNFile: dsn, RelayKeyFile: fixtureRelayKey(t, t.TempDir(), "relay"), Capacity: 32}
	adapter, err := NewJavaAdapter(context.Background(), config)
	if err != nil {
		t.Fatal("real relay configuration")
	}
	defer adapter.Close()
	cookies := map[string]*http.Cookie{}
	call := func(adapter *JavaAdapter, method, path, body, csrf string, want int) *httptest.ResponseRecorder {
		t.Helper()
		r := peerRequest(peer, adapter, method, "/api/v1/maps-session/"+path, "")
		if body != "" {
			r.Body = io.NopCloser(strings.NewReader(body))
			r.ContentLength = int64(len(body))
			r.Header.Set("Content-Type", "application/json")
		}
		for _, cookie := range cookies {
			r.AddCookie(cookie)
		}
		if method == "POST" {
			r.Header.Set("Origin", config.PublicOrigin)
			if csrf != "" {
				r.Header.Set("X-CSRF-Token", csrf)
			}
		}
		w := httptest.NewRecorder()
		adapter.ServeHTTP(w, r)
		if w.Code != want {
			t.Fatalf("real relay stage %s returned %d, want %d", path, w.Code, want)
		}
		for _, cookie := range w.Result().Cookies() {
			if cookie.MaxAge < 0 {
				delete(cookies, cookie.Name)
			} else {
				cookies[cookie.Name] = cookie
			}
		}
		if strings.Contains(w.Body.String(), "credential") || strings.Contains(w.Body.String(), "eyJ") {
			t.Fatal("Java credential reached browser projection")
		}
		return w
	}
	var view SessionView
	w := call(adapter, "GET", "session", "", "", 200)
	if json.Unmarshal(w.Body.Bytes(), &view) != nil || view.Authenticated || view.CSRF == "" {
		t.Fatal("anonymous projection")
	}
	call(adapter, "POST", "otp", `{"phone_number":"9000000002"}`, view.CSRF, 200)
	otp, err := os.ReadFile(delivery)
	if err != nil || len(otp) != 6 {
		t.Fatal("owned notification capture")
	}
	login, _ := json.Marshal(map[string]string{"phone_number": "9000000002", "otp": string(otp)})
	call(adapter, "POST", "login", string(login), view.CSRF, 200)
	cookie := cookies[adapter.cookieName]
	if cookie == nil || !cookie.HttpOnly || !cookie.Secure {
		t.Fatal("opaque session cookie")
	}
	original, ok, err := adapter.store.Load(context.Background(), digest.Hex(cookie.Value))
	if err != nil || !ok {
		t.Fatal("persisted relay")
	}
	w = call(adapter, "GET", "session", "", "", 200)
	if json.Unmarshal(w.Body.Bytes(), &view) != nil || !view.Authenticated || view.Subject != original.Subject || view.CSRF == "" {
		t.Fatal("actual Java current session projection")
	}
	after, ok, err := adapter.store.Load(context.Background(), digest.Hex(cookie.Value))
	if err != nil || !ok || !after.LastActivity.Equal(original.LastActivity) || after.Generation != original.Generation {
		t.Fatal("passive relay activity changed")
	}
	// A second independently configured adapter reads the same encrypted relay.
	replica, err := NewJavaAdapter(context.Background(), config)
	if err != nil {
		t.Fatal("replica configuration")
	}
	defer replica.Close()
	call(replica, "GET", "session", "", "", 200)
	call(replica, "POST", "refresh", "", view.CSRF, 200)
	refreshed, ok, err := replica.store.Load(context.Background(), digest.Hex(cookie.Value))
	if err != nil || !ok || refreshed.Subject != original.Subject || refreshed.SessionID != original.SessionID || !refreshed.Expires.Equal(original.Expires) {
		t.Fatal("refresh changed actor/session/absolute lifetime")
	}
	call(adapter, "POST", "logout", "", view.CSRF, 200)
	receipt, ok, err := replica.store.Load(context.Background(), digest.Hex(cookie.Value))
	if err != nil || !ok || !receipt.PendingLogout || !receipt.UpstreamRevoked || receipt.Credential != "" {
		t.Fatal("persistent upstream logout receipt")
	}
	if _, err = clientValidateFixture(client, refreshed.Credential); !errors.Is(err, access.ErrUnauthenticated) {
		t.Fatal("real Java session not revoked")
	}
	w = call(replica, "GET", "session", "", "", 200)
	if json.Unmarshal(w.Body.Bytes(), &view) != nil || view.Authenticated {
		t.Fatal("replica reopened logout")
	}
	// Ciphertext contains no issued bearer bytes.
	var sealed []byte
	if adapter.pool.QueryRow(context.Background(), `SELECT sealed FROM platform.browser_identity_relays WHERE lookup_hash=$1`, digest.Hex(cookie.Value)).Scan(&sealed) != nil || bytes.Contains(sealed, []byte(refreshed.Credential)) {
		t.Fatal("opaque encrypted persistence")
	}
}
func clientValidateFixture(config JavaClientConfig, credential string) (bool, error) {
	client, err := NewJavaClient(config)
	if err != nil {
		return false, err
	}
	defer client.Close()
	_, err = client.validate(context.Background(), credential)
	return err == nil, err
}
