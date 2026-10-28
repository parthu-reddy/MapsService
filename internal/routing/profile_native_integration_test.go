//go:build integration

package routing

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"sync/atomic"
	"testing"
	"time"

	"mapsservice.local/maps/internal/routinggraph"
)

func TestNativeProfileLegality(t *testing.T) {
	if os.Getenv("MAPS_PROFILE_FIXTURE") != "owned-disposable" {
		t.Skip("owned native fixture only")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 80*time.Second)
	defer cancel()
	root, e := os.OpenRoot("/fixtures/g4")
	if e != nil {
		t.Fatal(e)
	}
	defer root.Close()
	var sequence atomic.Int32
	if e = os.MkdirAll("/results/engine", 0700); e != nil {
		t.Fatal(e)
	}
	proxy := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		n := sequence.Add(1)
		body, _ := io.ReadAll(r.Body)
		req, _ := http.NewRequestWithContext(r.Context(), r.Method, "http://"+os.Getenv("MAPS_ROUTE_PREFIX")+"-g4:8002"+r.URL.Path, bytes.NewReader(body))
		req.Header.Set("Content-Type", r.Header.Get("Content-Type"))
		resp, err := http.DefaultClient.Do(req)
		if err != nil {
			w.WriteHeader(503)
			return
		}
		defer resp.Body.Close()
		raw, _ := io.ReadAll(resp.Body)
		suffix := "json"
		if r.Header.Get("Content-Type") == "application/x-protobuf" {
			suffix = "pbf"
		}
		_ = os.WriteFile(fmt.Sprintf("/results/engine/%04d-%s.request.%s", n, r.URL.Path[1:], suffix), body, 0600)
		_ = os.WriteFile(fmt.Sprintf("/results/engine/%04d-%s.response.json", n, r.URL.Path[1:]), raw, 0600)
		w.WriteHeader(resp.StatusCode)
		_, _ = w.Write(raw)
	}))
	defer proxy.Close()
	pool, e := routinggraph.New(ctx, root, proxy.URL)
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	lease, e := pool.Pin("")
	if e != nil {
		t.Fatal(e)
	}
	raw, e := os.ReadFile("/fixtures/corpus.json")
	if e != nil {
		t.Fatal(e)
	}
	gate, observations, e := lease.ValidateProfileCorpus(ctx, raw)
	proof := map[string]any{"graph_release": lease.GraphRelease, "observations": observations, "passed": e == nil, "profile_gate": ""}
	if gate != nil {
		proof["profile_gate"] = gate.Release()
	}
	data, _ := json.MarshalIndent(proof, "", "  ")
	if err := os.WriteFile("/results/legality.json", data, 0600); err != nil {
		t.Fatal(err)
	}
	for _, o := range observations {
		t.Run(o.Case, func(t *testing.T) {
			if !o.Passed {
				t.Errorf("%s %s", o.Category, o.Reason)
			}
		})
	}
	if e != nil {
		t.Fatal(e)
	}
	profileHTTP(t, ctx, pool, gate, raw, lease, sequence.Load)
}
