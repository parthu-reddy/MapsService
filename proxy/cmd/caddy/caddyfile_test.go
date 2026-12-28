package main

import (
	"bytes"
	"context"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"os"
	"regexp"
	"strings"
	"testing"
	"time"

	"github.com/caddyserver/caddy/v2"
	"github.com/caddyserver/caddy/v2/caddyconfig"
)

// siteBlock is the deployed site's matchers and handlers without its TLS files, public host and Cloudflare options, which
// a unit test does not have: from "@gateway {" to the end of the "handle @gateway" block.
func siteBlock(t *testing.T, file string) string {
	t.Helper()
	raw, err := os.ReadFile("../../../deploy/" + file)
	if err != nil {
		t.Fatal(err)
	}
	found := regexp.MustCompile(`(?ms)^ @gateway \{\n.*?^ handle @gateway \{\n.*?^ \}\n`).Find(raw)
	if found == nil {
		t.Fatalf("%s: no gateway block", file)
	}
	return string(found)
}

type answer struct {
	status int
	body   string
}

func get(t *testing.T, address, path string) answer {
	t.Helper()
	client := http.Client{Timeout: 5 * time.Second}
	res, err := client.Get("http://" + address + path)
	if err != nil {
		t.Fatal(err)
	}
	defer res.Body.Close()
	body, _ := io.ReadAll(res.Body)
	return answer{res.StatusCode, string(body)}
}

// TestDeployedClassesKeepSessionTrafficApart runs the deployed gateway block in Caddy itself, with a gateway that holds every
// request, and fills one class at a time. Only Caddy's own matchers decide the class here.
func TestDeployedClassesKeepSessionTrafficApart(t *testing.T) {
	tile := "/public/" + strings.Repeat("a", 64) + "/tiles/1/2/3.mvt"
	classes := []struct {
		name, path, code string
		slots            int // active plus queued
	}{
		{"api", "/api/v1/routes/calculate", "PROXY_API_BUSY", 96},
		{"session", "/api/v1/maps-session/session", "PROXY_SESSION_BUSY", 32},
		{"tiles", tile, "PROXY_TILE_BUSY", 192},
	}
	for _, file := range []string{"Caddyfile.cloudflare", "Caddyfile.production.example"} {
		for _, full := range classes {
			t.Run(file+"/"+full.name, func(t *testing.T) {
				release := make(chan struct{})
				arrived := make(chan struct{}, 512)
				gateway := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
					if r.URL.Query().Has("hold") {
						arrived <- struct{}{}
						<-release
					}
					_, _ = w.Write([]byte("gateway"))
				}))
				defer gateway.Close()
				defer close(release)
				listener, err := net.Listen("tcp", "127.0.0.1:0")
				if err != nil {
					t.Fatal(err)
				}
				address := listener.Addr().String()
				listener.Close()
				// Queued requests wait longer than deployed, so the class stays full while the others are asked.
				site := strings.ReplaceAll(siteBlock(t, file), "wait 100ms", "wait 1s")
				site = strings.ReplaceAll(site, "gateway:8080", strings.TrimPrefix(gateway.URL, "http://"))
				text := fmt.Sprintf("{\n admin off\n persist_config off\n}\nhttp://%s {\n%s}\n", address, site)
				config, _, err := caddyconfig.GetAdapter("caddyfile").Adapt([]byte(text), map[string]any{"filename": file})
				if err != nil {
					t.Fatal(err)
				}
				if n := bytes.Count(config, []byte(`"maps_admission"`)); n != len(classes) {
					t.Fatalf("%d admission handlers, want %d", n, len(classes))
				}
				if err = caddy.Load(config, true); err != nil {
					t.Fatal(err)
				}
				defer func() { _ = caddy.Stop() }()

				ctx, cancel := context.WithCancel(context.Background())
				defer cancel()
				active := full.slots / 2
				hold := func() {
					req, _ := http.NewRequestWithContext(ctx, "GET", "http://"+address+full.path+"?hold", nil)
					if res, err := http.DefaultClient.Do(req); err == nil {
						res.Body.Close()
					}
				}
				for range active {
					go hold()
				}
				for i := range active {
					select {
					case <-arrived:
					case <-time.After(5 * time.Second):
						t.Fatalf("only %d of %d active requests reached the gateway", i, active)
					}
				}
				for _, other := range classes {
					got := get(t, address, other.path)
					if other.name == full.name {
						// It waited in the queue, found no slot and was refused by its own class's name.
						if got.status != 503 || !strings.Contains(got.body, full.code) {
							t.Errorf("full %s answered %d %q, want 503 %s", full.name, got.status, got.body, full.code)
						}
					} else if got.status != 200 || got.body != "gateway" {
						t.Errorf("a full %s class refused a %s request: %d %q", full.name, other.name, got.status, got.body)
					}
				}
				select {
				case <-arrived:
					t.Errorf("more than %d %s requests reached the gateway", active, full.name)
				default:
				}
			})
		}
	}
}

// TestPagePolicyIsSentWithThePageOnly runs the whole deployed site in Caddy itself. The page and its files carry the page's
// policy; public tiles, which other sites may use, and API answers do not.
func TestPagePolicyIsSentWithThePageOnly(t *testing.T) {
	gateway := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Set("Referrer-Policy", "no-referrer") // as the session API does
		_, _ = w.Write([]byte("gateway"))
	}))
	defer gateway.Close()
	root := t.TempDir()
	if err := os.WriteFile(root+"/index.html", []byte("<title>page</title>"), 0600); err != nil {
		t.Fatal(err)
	}
	for _, file := range []string{"Caddyfile.cloudflare", "Caddyfile.production.example"} {
		t.Run(file, func(t *testing.T) {
			raw, err := os.ReadFile("../../../deploy/" + file)
			if err != nil {
				t.Fatal(err)
			}
			site := regexp.MustCompile(`(?ms)^ header X-Content-Type-Options.*?^}\n`).FindString(string(raw))
			if site == "" {
				t.Fatal("no site block")
			}
			listener, err := net.Listen("tcp", "127.0.0.1:0")
			if err != nil {
				t.Fatal(err)
			}
			address := listener.Addr().String()
			listener.Close()
			site = strings.ReplaceAll(strings.ReplaceAll(site, "gateway:8080", strings.TrimPrefix(gateway.URL, "http://")), "/srv", root)
			config, _, err := caddyconfig.GetAdapter("caddyfile").Adapt([]byte("{\n admin off\n persist_config off\n}\nhttp://"+address+" {\n"+site), map[string]any{"filename": file})
			if err != nil {
				t.Fatal(err)
			}
			if err = caddy.Load(config, true); err != nil {
				t.Fatal(err)
			}
			defer func() { _ = caddy.Stop() }()
			for path, page := range map[string]bool{"/": true, "/some/view": true, "/api/v1/capabilities": false, "/public/" + strings.Repeat("a", 64) + "/tiles/1/2/3.mvt": false} {
				res, err := http.Get("http://" + address + path)
				if err != nil {
					t.Fatal(err)
				}
				res.Body.Close()
				if res.StatusCode != 200 || res.Header.Get("Strict-Transport-Security") == "" || len(res.Header.Values("Referrer-Policy")) != 1 || (res.Header.Get("Referrer-Policy") == "no-referrer") == page {
					t.Fatal(path, res.StatusCode, res.Header)
				}
				policy := res.Header.Get("Content-Security-Policy")
				if strings.Contains(policy, "frame-ancestors 'none'") != page || (res.Header.Get("Permissions-Policy") != "") != page {
					t.Fatal(path, "page policy", policy)
				}
			}
		})
	}
}
