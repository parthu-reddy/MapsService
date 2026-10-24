//go:build integration

package routinggraph

import (
	"context"
	"encoding/json"
	"io"
	"net/http"
	"os"
	"testing"
	"time"
)

func TestNativeGraphCandidates(t *testing.T) {
	if os.Getenv("MAPS_GRAPH_FIXTURE") != "owned-disposable" {
		t.Skip("owned native fixture only")
	}
	ctx := context.Background()
	pools := map[string]*Pool{}
	manifests := map[string]Manifest{}
	for _, name := range []string{"g1", "g1r", "g1p", "g2"} {
		r, e := os.OpenRoot("/fixtures/" + name)
		if e != nil {
			t.Fatal(e)
		}
		defer r.Close()
		m, e := Verify(ctx, r)
		if e != nil {
			t.Fatal(name, e)
		}
		manifests[name] = m
		if name == "g1r" || name == "g1p" {
			continue
		}
		p, e := New(ctx, r, "http://"+os.Getenv("MAPS_GRAPH_PREFIX")+"-"+name+":8002")
		if e != nil {
			t.Fatal(e)
		}
		defer p.Close()
		pools[name] = p
	}
	proofs := map[string]any{}
	t.Run("FrozenSourceConfigEngineProfileAndNativeGraphInventories", func(t *testing.T) {
		for name, m := range manifests {
			if m.Bytes <= 0 || m.Bytes > ByteLimit || len(m.Files) > FileLimit || m.ProductionAdmitted || m.Engine != EngineImage {
				t.Fatal(name, m)
			}
			proofs[name] = m
		}
		if manifests["g1"].SourceSHA != manifests["g1r"].SourceSHA || manifests["g1"].ConfigSHA != manifests["g1r"].ConfigSHA || manifests["g1"].ProfileSHA != manifests["g1r"].ProfileSHA {
			t.Fatal("repeat changed inputs")
		}
		if manifests["g1"].Release == manifests["g2"].Release || manifests["g1"].SourceSHA == manifests["g2"].SourceSHA {
			t.Fatal("changed source reused release")
		}
		if manifests["g1"].SourceSHA != manifests["g1p"].SourceSHA || manifests["g1"].ConfigSHA != manifests["g1p"].ConfigSHA || manifests["g1"].ProfileSHA == manifests["g1p"].ProfileSHA || manifests["g1"].Release == manifests["g1p"].Release {
			t.Fatal("one changed profile input failed release isolation")
		}
	})
	t.Run("ActualStatusAndKnownRouteOnBothCandidatePools", func(t *testing.T) {
		for name, p := range pools {
			l, e := p.Pin("")
			if e != nil {
				t.Fatal(e)
			}
			proof, e := l.Check(ctx)
			if e != nil {
				t.Fatal(name, e)
			}
			proofs[name+"-ready"] = proof
		}
	})
	t.Run("PinnedOldPoolSurvivesNewSelectionAndMismatchIsStale", func(t *testing.T) {
		a, _ := pools["g1"].Pin("")
		b, _ := pools["g2"].Pin("")
		if _, e := pools["g2"].Pin(a.GraphRelease); e != ErrStale {
			t.Fatal(e)
		}
		for _, l := range []Lease{a, b, a} {
			proof, e := l.Check(ctx)
			if e != nil || proof.GraphRelease != l.GraphRelease {
				t.Fatal(proof, e)
			}
		}
	})
	t.Run("RealEngineMismatchFailsWithoutChangingGoodPool", func(t *testing.T) {
		r, e := os.OpenRoot("/fixtures/g1")
		if e != nil {
			t.Fatal(e)
		}
		defer r.Close()
		p, e := New(ctx, r, "http://"+os.Getenv("MAPS_GRAPH_PREFIX")+"-g2:8002")
		if e != nil {
			t.Fatal(e)
		}
		defer p.Close()
		l, _ := p.Pin("")
		if _, e = l.Check(ctx); e == nil {
			t.Fatal("wrong native graph accepted")
		}
		good, _ := pools["g1"].Pin("")
		if _, e = good.Check(ctx); e != nil {
			t.Fatal(e)
		}
	})
	t.Run("SupervisorLivenessAndReadinessNameActualCandidate", func(t *testing.T) {
		client := &http.Client{Timeout: 3 * time.Second}
		for name, p := range pools {
			for _, endpoint := range []string{"healthz", "readyz"} {
				r, e := client.Get("http://" + os.Getenv("MAPS_GRAPH_PREFIX") + "-" + name + ":8792/" + endpoint)
				if e != nil {
					t.Fatal(e)
				}
				raw, e := io.ReadAll(io.LimitReader(r.Body, MetadataLimit))
				r.Body.Close()
				if e != nil || r.StatusCode != 200 {
					t.Fatalf("%s %s: %d %s %v", name, endpoint, r.StatusCode, raw, e)
				}
				if endpoint == "readyz" {
					var proof Proof
					if json.Unmarshal(raw, &proof) != nil || proof.GraphRelease != p.manifest.Release || proof.ProductionAdmitted {
						t.Fatal(string(raw))
					}
				}
			}
		}
	})
	if !t.Failed() {
		raw, e := json.MarshalIndent(proofs, "", "  ")
		if e != nil {
			t.Fatal(e)
		}
		if e = os.WriteFile("/results/native.json", raw, 0600); e != nil {
			t.Fatal(e)
		}
	}
}
