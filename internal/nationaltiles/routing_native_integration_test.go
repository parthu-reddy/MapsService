//go:build integration

package nationaltiles

import (
	"context"
	"encoding/json"
	"mapsservice.local/maps/internal/platform/digest"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func TestNativeRoutingRecipeAndSharedOwnedCleanup(t *testing.T) {
	base := os.Getenv("MAPS_NATIONAL_NATIVE_OUTPUT")
	if base == "" {
		t.Skip("explicit isolated native output required")
	}
	base, e := filepath.EvalSymlinks(base)
	if e != nil {
		t.Fatal(e)
	}
	for _, variant := range []string{"success", "quota", "cancel", "split_success"} {
		t.Run(variant, func(t *testing.T) {
			p, raw := routingPolicy(t)
			source := filepath.Join(base, "routing-"+variant+".osm.pbf")
			osm := nativePBF(t, false, false)
			if e := os.WriteFile(source, osm, 0600); e != nil {
				t.Fatal(e)
			}
			p.SourceSHA, p.SourceBytes = digest.Hex(osm), int64(len(osm))
			p.MemoryBytes, p.DiskBytes, p.TimeoutSeconds = 1<<30, 1<<30, 90
			p.CPUs = 1
			p.IsolateStages = variant == "split_success"
			var recipe map[string]any
			json.Unmarshal(raw, &recipe)
			m := recipe["mjolnir"].(map[string]any)
			m["concurrency"] = 1
			m["id_table_size"] = 1000000
			raw = document(recipe)
			p.RecipeSHA = digest.Hex(raw)
			profile := filepath.Join(base, "routing-"+variant+".json")
			os.WriteFile(profile, raw, 0600)
			if variant == "quota" {
				p.MaxFiles = 1
			}
			c := Config{Source: source, Profile: profile, Output: filepath.Join(base, "routing-"+variant), Policy: document(p)}
			c.PolicySHA = digest.Hex(c.Policy)
			a := approval(p.limits(), c.PolicySHA, time.Now().UTC())
			a.SourceUse = "inactive_local_routing_development"
			c.Approval = document(a)
			if e := os.WriteFile(filepath.Join(base, "routing-"+variant+".policy.json"), c.Policy, 0600); e != nil {
				t.Fatal(e)
			}
			if e := os.WriteFile(filepath.Join(base, "routing-"+variant+".approval.json"), c.Approval, 0600); e != nil {
				t.Fatal(e)
			}
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			started := make(chan bool, 1)
			if variant == "cancel" {
				go func() {
					for deadline := time.Now().Add(60 * time.Second); time.Now().Before(deadline); {
						b, _ := os.ReadFile(filepath.Join(c.Output, "native.log"))
						if strings.Contains(string(b), "Running valhalla_build_tiles") || strings.Contains(string(b), "Start stage") || strings.Contains(string(b), "initialize") {
							started <- true
							cancel()
							return
						}
						time.Sleep(20 * time.Millisecond)
					}
					started <- false
					cancel()
				}()
			}
			result, e := RunRouting(ctx, c)
			if variant == "success" || variant == "split_success" {
				if e != nil || result == nil || len(result.Files) == 0 || result.GraphBytes < 16 || result.GraphSHA == "" || result.MemoryPeakBytes <= 0 || result.MemoryPeakBytes > p.MemoryBytes+memoryOvershoot || result.Activated || result.Production || result.PolicySHA != c.PolicySHA {
					t.Fatal("native graph", result, e)
				}
				var recorded RoutingResult
				b, _ := os.ReadFile(filepath.Join(c.Output, "build.json"))
				json.Unmarshal(b, &recorded)
				if recorded.GraphSHA != result.GraphSHA || recorded.PolicySHA != result.PolicySHA {
					t.Fatal("returned/retained graph proof mismatch")
				}
				for _, f := range result.Files {
					b, e := os.ReadFile(filepath.Join(c.Output, f.Path))
					if e != nil || digest.Hex(b) != f.SHA || int64(len(b)) != f.Bytes {
						t.Fatal("actual native graph bytes changed")
					}
				}
			} else {
				if e == nil || result != nil {
					t.Fatal("fault became completed graph")
				}
				if variant == "quota" && SafeCode(e) != "JOB_DISK_QUOTA" {
					t.Fatal("quota cause", e)
				}
				if variant == "cancel" && !<-started {
					t.Fatal("native start barrier not observed")
				}
				if _, e := os.Stat(filepath.Join(c.Output, "failure.json")); e != nil {
					t.Fatal("failure evidence missing")
				}
			}
			if variant == "success" || variant == "split_success" {
				verifyTinyNativeRouting(t, c.Output)
				before, _ := os.ReadFile(filepath.Join(c.Output, "build.json"))
				if _, e := RunRouting(context.Background(), c); SafeCode(e) != "OUTPUT_CONFLICT" {
					t.Fatal("completed graph overwritten", e)
				}
				after, _ := os.ReadFile(filepath.Join(c.Output, "build.json"))
				if string(before) != string(after) {
					t.Fatal("refusal mutated completed receipt")
				}
			}
			b, e := inspect(context.Background(), "ps", "-a", "--filter", "label=mapsservice.national.job", "--format", "{{.Names}}")
			if e != nil || strings.Contains(string(b), "maps-national-") {
				t.Fatal("owned routing fixture leaked", string(b), e)
			}
		})
	}
}

// Reuse the existing engine-job proof pattern: native service and HTTP client
// share one isolated container, with no published port or external network.
func verifyTinyNativeRouting(t *testing.T, output string) {
	t.Helper()
	name := "maps-routing-proof-" + filepath.Base(filepath.Dir(output))
	defer func() {
		ctx, done := context.WithTimeout(context.Background(), 15*time.Second)
		defer done()
		label, e := inspect(ctx, "inspect", "--format", `{{index .Config.Labels "mapsservice.national.job"}}`, name)
		if e == nil && strings.TrimSpace(string(label)) == name {
			inspect(ctx, "stop", "--time", "2", name)
			inspect(ctx, "rm", "-f", name)
		}
	}()
	code := `import subprocess,urllib.request,json,time
p=subprocess.Popen(['valhalla_service','/output/valhalla.json','1'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
 for i in range(100):
  try: urllib.request.urlopen('http://127.0.0.1:8002/status',timeout=1).close();break
  except OSError:time.sleep(.1)
 else:raise RuntimeError('readiness')
 results=[]
 for profile in ['auto','truck','bicycle','pedestrian']:
  q={'locations':[{'lon':77.6002,'lat':12.9701,'minimum_reachability':0},{'lon':77.6018,'lat':12.9709,'minimum_reachability':0}],'costing':profile}
  request=urllib.request.Request('http://127.0.0.1:8002/route',data=json.dumps(q).encode(),headers={'Content-Type':'application/json'})
  body=json.load(urllib.request.urlopen(request,timeout=3));metres=body['trip']['summary']['length']*1000
  assert 190<=metres<=201,(profile,metres)
  results.append({'profile':profile,'metres':metres})
 print(json.dumps({'status':'passed','independent_min_metres':190,'independent_max_metres':201,'routes':results}))
finally:
 p.terminate()
 try:p.wait(timeout=1)
 except subprocess.TimeoutExpired:p.kill();p.wait(timeout=3)
`
	ctx, cancel := context.WithTimeout(context.Background(), 40*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, "docker", "run", "--name", name, "--label", "mapsservice.national.job="+name, "--pull", "never", "--platform", "linux/arm64", "--network", "none", "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true", "--memory", "512m", "--memory-swap", "512m", "--cpus", "1", "--pids-limit", "128", "--tmpfs", "/tmp:rw,size=16777216", "--mount", "type=bind,src="+output+",dst=/output,readonly", "--entrypoint", "python3", ValhallaImage, "-c", code)
	raw, e := cmd.CombinedOutput()
	os.WriteFile(filepath.Join(output, "tiny-native-route-proof.json"), raw, 0600)
	if e != nil {
		t.Fatal("native route proof", e, string(raw))
	}
	var proof struct {
		Status string `json:"status"`
		Routes []struct {
			Profile string  `json:"profile"`
			Metres  float64 `json:"metres"`
		} `json:"routes"`
	}
	if json.Unmarshal(raw, &proof) != nil || proof.Status != "passed" || len(proof.Routes) != 4 {
		t.Fatal("missing four native routes", string(raw))
	}
}
