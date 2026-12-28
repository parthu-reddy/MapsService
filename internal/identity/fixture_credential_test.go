package identity

import (
	"bytes"
	"context"
	"crypto"
	"crypto/hmac"
	"crypto/rand"
	"crypto/rsa"
	"crypto/sha256"
	"crypto/x509"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"encoding/pem"
	"io"
	"mapsservice.local/maps/internal/platform/digest"
	"os"
	"regexp"
	"sort"
	"strconv"
	"strings"
	"testing"
	"time"
)

// TestOwnedFixtureCredentialSubstitution is a fault injector for the owned
// review composition only (P05-T005..T009). It never runs in ordinary suites.
// It replaces the server-held Java credential behind one live browser relay
// with a credential built from that relay's own claims, so a forged issuer,
// audience, time, key or algorithm reaches the real Java verifier through the
// real Caddy -> Gateway -> edge path. It prints only a safe summary: claim
// names, issuer/audience/key identifiers, times and truncated fingerprints.
func TestOwnedFixtureCredentialSubstitution(t *testing.T) {
	if os.Getenv("MAPS_OWNED_FIXTURE_CREDENTIAL") != "1" {
		t.Skip("owned review fixture tool only")
	}
	var request struct {
		Cookie  string `json:"cookie"`
		Variant string `json:"variant"`
	}
	raw, err := io.ReadAll(io.LimitReader(os.Stdin, 4096))
	if err != nil || json.Unmarshal(raw, &request) != nil || !regexp.MustCompile(`^[A-Za-z0-9_-]{20,128}$`).MatchString(request.Cookie) {
		t.Fatal("fixture request refused")
	}
	config, err := LoadJavaConfig(os.Getenv("MAPS_FIXTURE_ADAPTER_CONFIG"))
	localOwnedOrigin := regexp.MustCompile(`^https://localhost:[0-9]+$`).MatchString(config.PublicOrigin)
	if err != nil || !strings.HasPrefix(config.PublicOrigin, "https://maps-review.test") && !localOwnedOrigin {
		t.Fatal("owned review adapter configuration required")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	adapter, err := NewJavaAdapter(ctx, config)
	if err != nil {
		t.Fatal("relay store unavailable")
	}
	defer adapter.Close()
	id := digest.Hex(request.Cookie)
	current, ok, err := adapter.store.Load(ctx, id)
	if err != nil || !ok || current.PendingLogout {
		t.Fatal("live relay required")
	}
	summary := map[string]any{"variant": request.Variant, "before": describe(current)}
	if request.Variant != "report" {
		forged, expires, err := forge(current.Credential, request.Variant, os.Getenv("MAPS_FIXTURE_SIGNING_KEY"))
		if err != nil {
			t.Fatal("variant unavailable")
		}
		next := current
		next.Credential, next.CredentialExpires = forged, expires
		if next.Generation, err = wireRandom(); err != nil {
			t.Fatal("generation unavailable")
		}
		if replaced, err := adapter.store.Replace(ctx, id, current.Generation, next); err != nil || !replaced {
			t.Fatal("relay replacement refused")
		}
		after, ok, err := adapter.store.Load(ctx, id)
		if err != nil || !ok || after.Credential != forged {
			t.Fatal("relay replacement not observed")
		}
		summary["after"] = describe(after)
	}
	line, _ := json.Marshal(summary)
	_, _ = os.Stdout.Write(append(append([]byte("MAPS_FIXTURE_CREDENTIAL "), line...), '\n'))
}

func fingerprint(value string) string {
	sum := sha256.Sum256([]byte(value))
	return hex.EncodeToString(sum[:6])
}

func describe(state RelayState) map[string]any {
	view := map[string]any{"generation_fp": fingerprint(state.Generation), "credential_fp": fingerprint(state.Credential),
		"credential_expires": state.CredentialExpires.UTC().Format(time.RFC3339), "created": state.Created.UTC().Format(time.RFC3339Nano),
		"expires": state.Expires.UTC().Format(time.RFC3339Nano), "last_activity": state.LastActivity.UTC().Format(time.RFC3339Nano)}
	parts := strings.Split(state.Credential, ".")
	if len(parts) != 3 {
		return view
	}
	var header, body map[string]any
	if decoded, err := base64.RawURLEncoding.DecodeString(parts[0]); err == nil && json.Unmarshal(decoded, &header) == nil {
		view["header_fields"] = keys(header)
		for _, k := range []string{"alg", "kid", "typ"} {
			view[k] = header[k]
		}
	}
	if decoded, err := base64.RawURLEncoding.DecodeString(parts[1]); err == nil && decoder(decoded, &body) == nil {
		view["claim_fields"] = keys(body)
		for _, k := range []string{"iss", "aud", "iat", "exp"} {
			view[k] = body[k]
		}
		view["subject_matches_relay"] = body["sub"] == state.Subject
		view["session_matches_relay"] = body["session_id"] == state.SessionID
	}
	return view
}

func keys(m map[string]any) []string {
	out := make([]string, 0, len(m))
	for k := range m {
		out = append(out, k)
	}
	sort.Strings(out)
	return out
}

func decoder(data []byte, out any) error {
	d := json.NewDecoder(bytes.NewReader(data))
	d.UseNumber()
	return d.Decode(out)
}

// forge rebuilds the relay's own credential with exactly one targeted change.
func forge(credential, variant, keyFile string) (string, time.Time, error) {
	parts := strings.Split(credential, ".")
	if len(parts) != 3 {
		return "", time.Time{}, fixtureError(1)
	}
	var header map[string]any
	var body map[string]any
	decodedHeader, err := base64.RawURLEncoding.DecodeString(parts[0])
	if err != nil || json.Unmarshal(decodedHeader, &header) != nil {
		return "", time.Time{}, fixtureError(2)
	}
	decodedBody, err := base64.RawURLEncoding.DecodeString(parts[1])
	if err != nil || decoder(decodedBody, &body) != nil {
		return "", time.Time{}, fixtureError(3)
	}
	data, err := os.ReadFile(keyFile)
	block, _ := pem.Decode(data)
	if err != nil || block == nil || block.Type != "PRIVATE KEY" {
		return "", time.Time{}, fixtureError(4)
	}
	parsed, err := x509.ParsePKCS8PrivateKey(block.Bytes)
	trusted, ok := parsed.(*rsa.PrivateKey)
	if err != nil || !ok {
		return "", time.Time{}, fixtureError(5)
	}
	now := time.Now().Unix()
	signer, algorithm := trusted, "RS256"
	switch variant {
	case "valid":
		// The relay's own claims re-signed by the trusted key: the positive control.
	case "issuer":
		body["iss"] = "https://untrusted-issuer.maps-review.test/maps"
	case "audience":
		body["aud"] = "food-delivery"
	case "expired":
		body["exp"] = json.Number(itoa(now - 1))
	case "premature":
		body["iat"] = json.Number(itoa(now + 30))
		body["exp"] = json.Number(itoa(now + 90))
	case "unknown_kid":
		header["kid"] = "maps-unknown-signing-key"
		if signer, err = rsa.GenerateKey(rand.Reader, 2048); err != nil {
			return "", time.Time{}, fixtureError(6)
		}
	case "untrusted_key":
		if signer, err = rsa.GenerateKey(rand.Reader, 2048); err != nil {
			return "", time.Time{}, fixtureError(7)
		}
	case "alg_none":
		header["alg"], algorithm = "none", "none"
	case "alg_hs256":
		header["alg"], algorithm = "HS256", "HS256"
	case "jku", "x5u":
		header[variant] = "http://keys-canary.maps-review.test:8080/" + variant + ".json"
	case "jwk":
		header["jwk"] = map[string]any{"kty": "RSA", "kid": "attacker", "n": "AQAB", "e": "AQAB"}
	default:
		return "", time.Time{}, fixtureError(8)
	}
	headerJSON, _ := json.Marshal(header)
	bodyJSON, _ := json.Marshal(body)
	prefix := base64.RawURLEncoding.EncodeToString(headerJSON) + "." + base64.RawURLEncoding.EncodeToString(bodyJSON)
	var signature []byte
	switch algorithm {
	case "RS256":
		sum := sha256.Sum256([]byte(prefix))
		if signature, err = rsa.SignPKCS1v15(rand.Reader, signer, crypto.SHA256, sum[:]); err != nil {
			return "", time.Time{}, fixtureError(9)
		}
	case "HS256":
		// Classic confusion: HMAC keyed by the trusted public key's encoded bytes.
		public, _ := x509.MarshalPKIXPublicKey(&trusted.PublicKey)
		mac := hmac.New(sha256.New, public)
		mac.Write([]byte(prefix))
		signature = mac.Sum(nil)
	case "none":
		signature = []byte{0}
	}
	exp, err := body["exp"].(json.Number).Int64()
	if err != nil {
		return "", time.Time{}, fixtureError(10)
	}
	return prefix + "." + base64.RawURLEncoding.EncodeToString(signature), time.Unix(exp, 0).UTC(), nil
}

type fixtureError int

func (fixtureError) Error() string { return "fixture credential unavailable" }

func itoa(v int64) string { return strconv.FormatInt(v, 10) }
