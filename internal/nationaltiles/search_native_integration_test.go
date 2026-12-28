//go:build integration

package nationaltiles

import (
	"context"
	"encoding/binary"
	"encoding/json"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"google.golang.org/protobuf/proto"
	OSMPBF "mapsservice.local/maps/internal/nativeosm/pb"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/searchindex"
)

// Add explicit authored object versions to the existing independent PBF fixture
// for osm2pgsql; do not change basemap/routing fixture bytes or their old proofs.
func nativeSearchPBF(t *testing.T) []byte {
	t.Helper()
	raw := nativePBF(t, false, false)
	var result []byte
	for len(raw) > 0 {
		n := int(binary.BigEndian.Uint32(raw[:4]))
		var header OSMPBF.BlobHeader
		if e := proto.Unmarshal(raw[4:4+n], &header); e != nil {
			t.Fatal(e)
		}
		size := int(header.GetDatasize())
		var blob OSMPBF.Blob
		if e := proto.Unmarshal(raw[4+n:4+n+size], &blob); e != nil {
			t.Fatal(e)
		}
		if header.GetType() == "OSMData" {
			var block OSMPBF.PrimitiveBlock
			if e := proto.Unmarshal(blob.GetRaw(), &block); e != nil {
				t.Fatal(e)
			}
			for _, group := range block.Primitivegroup {
				for _, node := range group.Nodes {
					node.Info = &OSMPBF.Info{Version: proto.Int32(1), Timestamp: proto.Int64(1767225600), Visible: proto.Bool(true)}
				}
				for _, way := range group.Ways {
					way.Info = &OSMPBF.Info{Version: proto.Int32(1), Timestamp: proto.Int64(1767225600), Visible: proto.Bool(true)}
				}
			}
			body, _ := proto.Marshal(&block)
			blob.Data = &OSMPBF.Blob_Raw{Raw: body}
		}
		body, _ := proto.Marshal(&blob)
		header.Datasize = proto.Int32(int32(len(body)))
		h, _ := proto.Marshal(&header)
		var prefix [4]byte
		binary.BigEndian.PutUint32(prefix[:], uint32(len(h)))
		result = append(result, prefix[:]...)
		result = append(result, h...)
		result = append(result, body...)
		raw = raw[4+n+size:]
	}
	return result
}

func TestNativeSearchRecipeAndSharedOwnedCleanup(t *testing.T) {
	base := os.Getenv("MAPS_NATIONAL_NATIVE_OUTPUT")
	if base == "" {
		t.Skip("explicit isolated native output required")
	}
	base, e := filepath.EvalSymlinks(base)
	if e != nil {
		t.Fatal(e)
	}
	for _, variant := range []string{"success", "quota", "cancel"} {
		t.Run(variant, func(t *testing.T) {
			p, r, _ := searchPolicy(t)
			r.Threads, r.CacheMiB, r.SharedMiB, r.MaintenanceMiB = 1, 16, 64, 64
			raw := document(r)
			p.CPUs, p.MemoryBytes, p.DiskBytes, p.TimeoutSeconds = 1, 2<<30, 1<<30, 180
			osm := nativeSearchPBF(t)
			p.SourceSHA, p.SourceBytes, p.RecipeSHA = digest.Hex(osm), int64(len(osm)), digest.Hex(raw)
			if variant == "quota" {
				p.MaxFiles = 1
			}
			source, recipe := filepath.Join(base, "search-"+variant+".osm.pbf"), filepath.Join(base, "search-"+variant+".json")
			if e := os.WriteFile(source, osm, 0600); e != nil {
				t.Fatal(e)
			}
			if e := os.WriteFile(recipe, raw, 0600); e != nil {
				t.Fatal(e)
			}
			c := Config{Source: source, Profile: recipe, Output: filepath.Join(base, "search-"+variant), Policy: document(p)}
			c.PolicySHA = digest.Hex(c.Policy)
			a := approval(p.limits(), c.PolicySHA, time.Now().UTC())
			a.SourceUse = "inactive_local_search_development"
			c.Approval = document(a)
			for name, data := range map[string][]byte{"policy": c.Policy, "approval": c.Approval} {
				if e := os.WriteFile(filepath.Join(base, "search-"+variant+"."+name+".json"), data, 0600); e != nil {
					t.Fatal(e)
				}
			}
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			barrier := make(chan bool, 1)
			if variant == "cancel" {
				go func() {
					for deadline := time.Now().Add(60 * time.Second); time.Now().Before(deadline); {
						data, _ := os.ReadFile(filepath.Join(c.Output, "native-stage"))
						log, _ := os.ReadFile(filepath.Join(c.Output, "native.log"))
						if string(data) == "index" || string(data) == "import" && (strings.Contains(string(log), "Creating database") || strings.Contains(string(log), "osm2pgsql version") || strings.Contains(string(log), "Setting up country")) {
							barrier <- true
							cancel()
							return
						}
						time.Sleep(20 * time.Millisecond)
					}
					barrier <- false
					cancel()
				}()
			}
			result, e := RunSearch(ctx, c)
			if variant == "success" {
				if e != nil || result == nil || result.Rows < 1 || result.SnapshotBytes < 5 || result.SnapshotSHA == "" || result.MemoryPeakBytes < 1 || result.MemoryPeakBytes > p.MemoryBytes+memoryOvershoot || result.Activated || result.Production {
					t.Fatal("native search", result, e)
				}
				var recorded SearchResult
				before, _ := os.ReadFile(filepath.Join(c.Output, "build.json"))
				json.Unmarshal(before, &recorded)
				if recorded.PolicySHA != c.PolicySHA || recorded.SnapshotSHA != result.SnapshotSHA {
					t.Fatal("native search retained/returned identity mismatch")
				}
				if _, e := os.Stat(filepath.Join(c.Output, "work/source.osm.pbf")); !os.IsNotExist(e) {
					t.Fatal("verified disposable source copy retained")
				}
				if _, e := RunSearch(context.Background(), c); SafeCode(e) != "OUTPUT_CONFLICT" {
					t.Fatal("completed search overwritten", e)
				}
				after, _ := os.ReadFile(filepath.Join(c.Output, "build.json"))
				if string(before) != string(after) {
					t.Fatal("rejected repeat mutated search receipt")
				}
				verifyTinyNativeSearch(t, c.Output, result.SystemID)
			} else {
				if e == nil || result != nil {
					t.Fatal("failed search became complete")
				}
				if variant == "quota" && SafeCode(e) != "JOB_DISK_QUOTA" {
					t.Fatal("quota cause", e)
				}
				if variant == "cancel" && !<-barrier {
					t.Fatal("native search did not reach cancellation barrier")
				}
				if _, e := os.Stat(filepath.Join(c.Output, "failure.json")); e != nil {
					t.Fatal("search failure proof missing")
				}
			}
			// Do not assert all country builders are absent: the approved routing
			// job can remain active in another unit. Inspect this fixture only.
			pins, _ := os.ReadFile(filepath.Join(c.Output, "pins.json"))
			var pin struct {
				Run string `json:"run_id"`
			}
			if json.Unmarshal(pins, &pin) == nil && pin.Run != "" {
				name := "maps-national-" + pin.Run
				found, e := inspect(context.Background(), "ps", "-a", "--filter", "name=^/"+name+"$", "--format", "{{.Names}}")
				if e != nil || strings.TrimSpace(string(found)) != "" {
					t.Fatal("owned search fixture leaked", e)
				}
			}
		})
	}
}

// Restore only a tiny native fixture. This hard limit is deliberately separate
// from any future country restore policy; it cannot launch a national import.
func verifyTinyNativeSearch(t *testing.T, output, originalSystem string) {
	t.Helper()
	info, e := os.Stat(filepath.Join(output, "index.dump"))
	buildRaw, readErr := os.ReadFile(filepath.Join(output, "build.json"))
	var build SearchResult
	if e != nil || readErr != nil || json.Unmarshal(buildRaw, &build) != nil || info.Size() > searchindex.SnapshotLimit || build.Rows > 4 || build.SourceSHA != digest.Hex(nativeSearchPBF(t)) {
		t.Fatal("tiny restore fixture required")
	}
	f, e := openFile(filepath.Join(output, "index.dump"), false)
	if e != nil {
		t.Fatal(e)
	}
	if e := verify(context.Background(), f, build.SnapshotBytes, build.SnapshotSHA); e != nil {
		f.Close()
		t.Fatal("retained native snapshot changed", e)
	}
	f.Close()
	evidence := os.Getenv("MAPS_NATIONAL_NATIVE_OUTPUT")
	if evidence == "" {
		t.Fatal("new isolated restore evidence output required")
	}
	name := "maps-search-restore-" + digest.Hex([]byte(output))[:16]
	defer func() {
		ctx, done := context.WithTimeout(context.Background(), 15*time.Second)
		defer done()
		label, e := inspect(ctx, "inspect", "--format", `{{index .Config.Labels "mapsservice.search.restore"}}`, name)
		if e == nil && strings.TrimSpace(string(label)) == name {
			inspect(ctx, "rm", "-f", name)
		}
	}()
	code := `import json,os,pathlib,subprocess,time,urllib.request
pg=['setpriv','--reuid=100','--regid=20','--clear-groups']
def call(args):return subprocess.run(pg+args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True,timeout=90)
def sql(text):
 p=subprocess.run(pg+['psql','-h','/var/run/postgresql','-d','nominatim','-At','-v','ON_ERROR_STOP=1','-c',text],text=True,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,check=True,timeout=5)
 return p.stdout.strip()
os.mkdir('/qa/work');os.chmod('/qa/work',0o770);os.chown('/qa/work',100,20)
os.chdir('/qa/work')
pathlib.Path('.env').write_text('NOMINATIM_TOKENIZER=icu\nNOMINATIM_DATABASE_DSN=pgsql:host=/var/run/postgresql;dbname=nominatim;user=postgres\nNOMINATIM_REPLICATION_URL=\n')
os.chmod('.env',0o640)
os.chown('.env',100,20)
call(['/usr/lib/postgresql/16/bin/initdb','-D','/qa/work/db','--allow-group-access','--auth=trust','--locale=C.UTF-8'])
server=subprocess.Popen(pg+['/usr/lib/postgresql/16/bin/postgres','-D','/qa/work/db','-k','/var/run/postgresql','-c','listen_addresses=','-c','shared_buffers=64MB','-c','max_connections=20'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
api=None
try:
 for attempt in range(100):
  if subprocess.run(pg+['pg_isready','-q','-h','/var/run/postgresql'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0:break
  time.sleep(.1)
 else:raise RuntimeError('POSTGRES_READINESS')
 call(['psql','-h','/var/run/postgresql','-d','postgres','-c','CREATE ROLE "www-data" LOGIN'])
 call(['createdb','-h','/var/run/postgresql','nominatim'])
 call(['pg_restore','--exit-on-error','--no-owner','--host=/var/run/postgresql','--dbname=nominatim','/output/index.dump'])
 call(['nominatim','refresh','--functions'])
 system=sql('SELECT system_identifier::text FROM pg_control_system()')
 marker=sql('SELECT source_sha256,recipe_sha256 FROM maps_country_search_release WHERE singleton')
 before=json.load(open('/output/build.json'))
 if system==before['database_system_id'] or marker!=before['source_sha256']+'|'+before['recipe_sha256']:raise RuntimeError('RESTORE_IDENTITY')
 api=subprocess.Popen(pg+['nominatim','serve','--server','127.0.0.1:8080','--threads','1'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
 def fetch(path):
  with opener.open('http://127.0.0.1:8080'+path,timeout=2) as response:raw=response.read(65537)
  if len(raw)>65536:raise RuntimeError('RESPONSE_LIMIT')
  return json.loads(raw)
 for attempt in range(100):
  try:
   status=fetch('/status?format=json')
   if status.get('status')==0 and status.get('software_version')=='5.3.2':break
  except OSError:pass
  time.sleep(.1)
 else:raise RuntimeError('API_READINESS')
 def match(r):return r['osm_type']=='node' and r['osm_id']==1 and r['name']=='Owned cafe' and float(r['lon'])==77.6 and float(r['lat'])==12.97
 def original_road(r):return r['osm_type']=='way' and r['osm_id']==9001 and r['name']=='Independent owned road' and float(r['lon'])==77.6 and float(r['lat'])==12.97
 forward=fetch('/search?format=jsonv2&limit=5&q=Owned%20cafe')
 reverse=fetch('/reverse?format=jsonv2&lat=12.97&lon=77.6')
 # Reverse is a source-backed nearby feature, not a promise to return the
 # forward POI or a verified address. Both exact original features touch this
 # authored coordinate; no arbitrary ID/name/position is accepted.
 if not any(match(row) for row in forward) or not (match(reverse) or original_road(reverse)):
  print(json.dumps({'status':'failed','cause':'SOURCE_CANARY','public_fixture_forward':forward,'public_fixture_reverse':reverse}),flush=True)
  raise RuntimeError('SOURCE_CANARY')
 role=['setpriv','--reuid=33','--regid=20','--clear-groups']
 denied=subprocess.run(role+['psql','-h','/var/run/postgresql','-U','www-data','-d','nominatim','-c','DELETE FROM maps_country_search_release'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 if denied.returncode==0:raise RuntimeError('QUERY_ROLE_WRITE')
 print(json.dumps({'status':'passed','restored_system_id':system,'original_system_id':before['database_system_id'],'forward_source_node':'1','reverse_source_ref':reverse['osm_type']+':'+str(reverse['osm_id']),'reverse_address_verified':False,'source_sha256':before['source_sha256'],'snapshot_sha256':before['snapshot_sha256'],'query_role_write_denied':True}))
finally:
 if api is not None:
  subprocess.run(pg+['kill','-TERM',str(api.pid)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  try:api.wait(timeout=2)
  except subprocess.TimeoutExpired:
   subprocess.run(pg+['kill','-KILL',str(api.pid)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);api.wait(timeout=2)
 subprocess.run(pg+['/usr/lib/postgresql/16/bin/pg_ctl','-D','/qa/work/db','-m','immediate','-w','stop'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10)
 server.wait(timeout=10)
`
	args := []string{"run", "--name", name, "--label", "mapsservice.search.restore=" + name, "--pull", "never", "--platform", "linux/arm64", "--network", "none", "--read-only", "--cap-drop", "ALL", "--cap-add", "CHOWN", "--cap-add", "SETUID", "--cap-add", "SETGID", "--security-opt", "no-new-privileges:true", "--memory", "2147483648", "--memory-swap", "2147483648", "--cpus", "1", "--pids-limit", "256", "--log-driver", "none", "--tmpfs", "/tmp:rw,exec,size=67108864", "--tmpfs", "/qa:rw,size=536870912", "--tmpfs", "/var/run/postgresql:rw,size=16777216,mode=0777", "--mount", "type=bind,src=" + output + ",dst=/output,readonly", "--entrypoint", "/usr/bin/setpriv", searchindex.EngineImage, "--regid=20", "--clear-groups", "python3", "-c", code}
	ctx, done := context.WithTimeout(context.Background(), 150*time.Second)
	defer done()
	command := exec.CommandContext(ctx, "docker", args...)
	command.Env = cleanEnv()
	stdout, e := command.Output()
	os.WriteFile(filepath.Join(evidence, "tiny-native-search-restore-proof.json"), stdout, 0600)
	if e != nil {
		if exit, ok := e.(*exec.ExitError); ok {
			os.WriteFile(filepath.Join(evidence, "tiny-native-search-restore.stderr"), exit.Stderr, 0600)
		}
		t.Fatal("actual tiny restore/forward/reverse proof", e)
	}
	var proof struct {
		Status string `json:"status"`
		System string `json:"restored_system_id"`
	}
	if json.Unmarshal(stdout, &proof) != nil || proof.Status != "passed" || proof.System == originalSystem {
		t.Fatal("native tiny restore proof incomplete")
	}
	f, e = openFile(filepath.Join(output, "index.dump"), false)
	if e != nil {
		t.Fatal(e)
	}
	defer f.Close()
	if e := verify(context.Background(), f, build.SnapshotBytes, build.SnapshotSHA); e != nil {
		t.Fatal("read-only native QA mutated original snapshot", e)
	}
}

func TestNativeSearchRestoreFromRetainedOutput(t *testing.T) {
	fixture := os.Getenv("MAPS_SEARCH_RESTORE_FIXTURE")
	if fixture == "" {
		t.Skip("explicit retained verified tiny output required")
	}
	resolved, e := filepath.EvalSymlinks(fixture)
	if e != nil || resolved != fixture || !filepath.IsAbs(fixture) {
		t.Fatal("unsafe retained fixture")
	}
	data, e := os.ReadFile(filepath.Join(fixture, "build.json"))
	var result SearchResult
	if e != nil || json.Unmarshal(data, &result) != nil || result.Activated || result.Production {
		t.Fatal("retained build receipt unavailable")
	}
	verifyTinyNativeSearch(t, fixture, result.SystemID)
}
