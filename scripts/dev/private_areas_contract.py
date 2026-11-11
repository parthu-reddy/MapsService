#!/usr/bin/env python3
"""Native private-area dependency contract on the owned local stack's PostgreSQL.

No browser, OTP or user journey runs here. Uses a separate database/login/volume,
actual verified TLS and the production UID. Never prints credentials or SQL.
"""
from pathlib import Path
import argparse,base64,datetime as dt,hashlib,importlib.util,json,os,re,secrets,shutil,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('owned_maps_stack',ROOT/'scripts/dev/local_identity_stack.py')
stack=importlib.util.module_from_spec(spec);spec.loader.exec_module(stack)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',required=True,type=Path);ap.add_argument('--mutate-role-guard',action='store_true');ap.add_argument('--mutate-installer',choices=['stale','partial']);ap.add_argument('--mutate-edge-mount',action='store_true');ap.add_argument('--installer-domain',choices=['areas','routing'],default='areas');a=ap.parse_args()
 a.output.mkdir(parents=True,exist_ok=False)
 rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S')+'-'+secrets.token_hex(4)
 private=stack.PRIVATE/('area-contract-'+rid);private.mkdir(mode=0o700)
 routing_login='maps_routing_runtime_'+secrets.token_hex(6);routing_password=secrets.token_hex(32)
 database='maps_area_contract_'+secrets.token_hex(6);login='maps_area_runtime_'+secrets.token_hex(6);password=secrets.token_hex(32)
 volume='maps-area-contract-'+rid;client=volume+'-client';init=volume+'-init';label='mapsservice.privateareas.run'
 source=ROOT/'internal/privateareas/config.go';role_source=ROOT/'internal/platform/database/spatial.go';original=role_source.read_text();mutant=False
 edge_source=ROOT/'internal/edge/areas.go';edge_original=edge_source.read_text();edge_mutant=False
 created_db=created_role=created_volume=False;stage='preflight';started=time.monotonic();commands=[];failure=None;raw='';native_code=None;binary_sha=None;edge_binary_sha=None;installer_checks={}
 state=json.loads(stack.STATE.read_text());compose=stack.compose_command();tool=None;dsn_remote=None
 def call(name,*argv,**kw):
  commands.append({'stage':name,'argv':[str(x) for x in argv],'stdin_supplied':'input' in kw});return stack.run(*argv,**kw)
 def sql(db,text):return call('owned-sql',*compose,'exec','--no-TTY','database','psql','-X','-v','ON_ERROR_STOP=1','-U','maps_bootstrap','-d',db,input=text)
 try:
  if a.mutate_role_guard:
   old='if err != nil || !allowed {';assert role_source.read_text().count(old)==1
   role_source.write_text(original.replace(old,'if err != nil {'));mutant=True
  if a.mutate_edge_mount:
   old='if repo == nil {';assert edge_original.count(old)==1;edge_source.write_text(edge_original.replace(old,'if true {'));edge_mutant=True
  stage='build-native-contract'
  go=Path(os.environ.get('GOROOT',ROOT/'.tools/go/go1.27.3-darwin-arm64/go'))/'bin/go'
  env={'GOTOOLCHAIN':'local','GOTELEMETRY':'off','GOPROXY':'off','GOFLAGS':'-mod=readonly -p=2','GOMAXPROCS':'2','CGO_ENABLED':'0','GOOS':'linux','GOARCH':'arm64','GOCACHE':str(ROOT/'.tools/go-cache'),'GOMODCACHE':os.environ.get('GOMODCACHE',str(ROOT/'.tools/go-path/pkg/mod'))}
  sys.path.insert(0,str(ROOT/'scripts/testing'))
  from go_closure import project_inputs
  packages=['./internal/privateareas','./cmd/maps-edge'];closure=project_inputs(ROOT,go,{**os.environ,**env},packages);commands.append({'stage':'input-closure','argv':[str(go),'list','-deps','-test','-tags','integration','-json',*packages]})
  paths=closure+[Path(__file__),ROOT/'scripts/dev/local_identity_stack.py',ROOT/'config/toolchain/stack-images.json',ROOT/'deploy/install-secrets.sh',ROOT/'go.mod',ROOT/'go.sum']
  inputs={str(p.relative_to(ROOT)):sha(p) for p in paths}
  (a.output/'config.go.snapshot').write_text(source.read_text())
  (a.output/'spatial.go.snapshot').write_text(role_source.read_text())
  binary=private/'privateareas.test';call(stage,go,'test','-tags','integration','-c','-o',binary,'./internal/privateareas',env=env);binary.chmod(0o755);binary_sha=sha(binary)
  edge_binary=private/'maps-edge-under-test';call('build-configured-edge',go,'build','-trimpath','-o',edge_binary,'./cmd/maps-edge',env=env);edge_binary.chmod(0o755);edge_binary_sha=sha(edge_binary)
  (a.output/'edge-areas.go.snapshot').write_text(edge_source.read_text())
  toolchain=call('toolchain',go,'version').strip()
  db_container=call('database-container',*compose,'ps','--quiet','database').strip()
  database_image_id=call('database-image','docker','inspect','--format','{{.Image}}',db_container).strip()
  native_image_id=call('native-image','docker','image','inspect','--format','{{.Id}}',stack.PROJECT+'-maps:current').strip()
  stage='database-bootstrap';sql('postgres','CREATE DATABASE '+database+';');created_db=True
  tool='/tmp/area-contract-tool-'+rid;dsn_remote='/tmp/area-contract-dsn-'+rid
  operator=private/'operator-dsn';operator.write_text(f'postgres://maps_bootstrap:{state["database_password"]}@127.0.0.1:5432/{database}?sslmode=disable');operator.chmod(0o600)
  db_binary=private/'maps-db';call('build-database-tool',go,'build','-trimpath','-o',db_binary,'./cmd/maps-db',env=env);db_binary.chmod(0o755)
  call('copy-tool',*compose,'cp',db_binary,'database:'+tool);call('copy-operator',*compose,'cp',operator,'database:'+dsn_remote)
  for action in ['bootstrap','migrate']:call(action,*compose,'exec','--no-TTY','database',tool,'--dsn-file',dsn_remote,'--local-insecure',action)
  sql(database,f"CREATE ROLE {login} LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD '{password}';");created_role=True
  sql(database,f"GRANT maps_spatial TO {login}; GRANT CONNECT ON DATABASE {database} TO {login}, relay_runtime;")
  sql(database,f"CREATE ROLE {routing_login} LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD '{routing_password}'; GRANT maps_routing TO {routing_login}; GRANT CONNECT ON DATABASE {database} TO {routing_login};")
  sql(database,"""INSERT INTO spatial.postal_releases VALUES('91000000-0000-4000-8000-000000000001','IN','synthetic','91000000-0000-4000-8000-000000000001','91000000-0000-4000-8000-000000000001','92000000-0000-4000-8000-000000000001',false,false);
INSERT INTO spatial.postal_sources VALUES('91000000-0000-4000-8000-000000000001','coverage','owned-private-area-runtime',repeat('b',64));
INSERT INTO spatial.postal_coverage VALUES('91000000-0000-4000-8000-000000000001','runtime','product_supported',public.ST_Multi(public.ST_MakeEnvelope(75,10,80,15,4326)));
INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('urn:owned-private-area-runtime','11111111-1111-4111-8111-111111111111','editor',true);""")
  files=['areas-config.json','areas-dsn','areas-super-dsn','database-ca.pem','routing-config.json','routing-dsn']
  (private/'areas-config.json').write_text(json.dumps({'version':1,'mode':'synthetic','database_file':'/run/maps/areas-dsn','coverage_release':'91000000-0000-4000-8000-000000000001'}))
  suffix=f'@database:5432/{database}?sslmode=verify-full&sslrootcert=/run/maps/database-ca.pem'
  (private/'areas-dsn').write_text(f'postgres://{login}:{password}'+suffix)
  (private/'routing-config.json').write_text(json.dumps({'version':1,'mode':'synthetic','database_file':'/run/maps/routing-dsn'}))
  (private/'routing-dsn').write_text(f'postgres://{routing_login}:{routing_password}'+suffix)
  (private/'areas-super-dsn').write_text(f'postgres://maps_bootstrap:{state["database_password"]}'+suffix)
  shutil.copyfile(stack.PRIVATE/'database-ca.pem',private/'database-ca.pem')
  for name in ['java-adapter.json','identity-ca.pem','edge-client.pem','edge-client-key.pem','edge-server.pem','edge-server-key.pem','gateway-ca.pem']:
   shutil.copyfile(stack.PRIVATE/name,private/name);(private/name).chmod(0o600)
  (private/'relay-dsn').write_text(f'postgres://relay_runtime:{state["relay_password"]}'+suffix);(private/'relay-dsn').chmod(0o600)
  relay_aes=base64.urlsafe_b64encode(secrets.token_bytes(32)).decode().rstrip('=');(private/'relay-aes-key').write_text(relay_aes);(private/'relay-aes-key').chmod(0o600)
  for name in ['client.pem','client-key.pem']:
   shutil.copyfile(stack.PRIVATE/('gateway-'+name),private/('probe-'+name));(private/('probe-'+name)).chmod(0o600)
  for name in files:(private/name).chmod(0o600)
  stage='private-volume';call(stage,'docker','volume','create','--label',label+'='+rid,volume);created_volume=True
  image=database_image_id
  installer=(ROOT/'deploy/install-secrets.sh').read_text()
  # The dependency contract needs only the real local database CA and its
  # disposable DSNs; all unrelated mandatory installer inputs are inert.
  for line in re.findall(r'place \d+ /(?:edge|gateway|database|identity) ([^\n]+)',installer.replace('\\\n',' ')):
   for name in line.split():
    if not re.fullmatch(r'[a-z0-9.-]+',name):raise ValueError('INVALID_INSTALL_FIXTURE_NAME')
    path=private/name
    if name=='routing-source-manifest.json':continue
    if not path.exists():path.write_text('owned-fixture');path.chmod(0o600)
  if a.mutate_installer=='stale':
   old=f'rm -f /edge/{a.installer_domain}-config.json /edge/{a.installer_domain}-dsn';assert installer.count(old)==1;installer=installer.replace(old,': # stale-file mutant')
  if a.mutate_installer=='partial':
   old=f'[ -e /source/{a.installer_domain}-config.json ] || [ -e /source/{a.installer_domain}-dsn ]';assert installer.count(old)==1;installer=installer.replace(old,old.replace('||','&&'))
  installed_script=private/'install-secrets.sh';installed_script.write_text(installer);installed_script.chmod(0o600)
  (a.output/'install-secrets.sh.snapshot').write_text(installer)
  install_base=['docker','run','--rm','--name',init,'--label',label+'='+rid,'--network','none','--read-only','--user','0','--cap-drop','ALL','--cap-add','CHOWN','--cap-add','DAC_OVERRIDE','--cap-add','FOWNER','--memory','64m','--pids-limit','32','--tmpfs','/gateway:rw,size=1m','--tmpfs','/database:rw,size=1m','--mount',f'type=bind,src={private},dst=/source,readonly','--mount',f'type=volume,src={volume},dst=/edge','--entrypoint','/bin/sh',image,'-c']
  def install_case(name,postcheck=':'):
   argv=install_base+['set -eu; /bin/sh /source/install-secrets.sh; '+postcheck];commands.append({'stage':name,'argv':argv});return subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=30)
  def check_install(name,ok):
   nonlocal failure
   installer_checks[name]=ok
   if not ok:failure='installer_assertion_failure';raise AssertionError(name)
  for domain in ['areas','routing']:
   names=[domain+'-config.json',domain+'-dsn'];prefix='PrivateArea' if domain=='areas' else 'PrivateRouting'
   r=install_case('install-'+domain+'-pair',"stat -c '%u:%g:%a' "+' '.join('/edge/'+name for name in names))
   if r.returncode in (125,126,127):raise ValueError('INSTALLER_SETUP_UNAVAILABLE')
   check_install(prefix+'PairHasExactOwnerAndMode',r.returncode==0 and r.stdout.strip().splitlines()==['65532:65532:400']*2)
   pair={name:(private/name).read_bytes() for name in names}
   for name in pair:(private/name).unlink()
   r=install_case('install-without-'+domain+'-pair','if [ -e /edge/'+names[0]+' ] || [ -e /edge/'+names[1]+' ]; then exit 42; fi')
   if r.returncode not in (0,42):raise ValueError('INSTALLER_ABSENCE_SETUP_FAILED')
   check_install(prefix+'AbsentPairRemovesStaleFiles',r.returncode==0)
   (private/names[0]).write_bytes(pair[names[0]]);(private/names[0]).chmod(0o600)
   r=install_case('install-partial-'+domain+'-pair')
   if r.returncode!=0 and not (r.returncode==1 and names[1] in r.stderr and 'No such file' in r.stderr):raise ValueError('INSTALLER_PARTIAL_SETUP_FAILED')
   check_install(prefix+'PartialPairRefuses',r.returncode!=0)
   (private/names[1]).write_bytes(pair[names[1]]);(private/names[1]).chmod(0o600)
  r=install_case('restore-pair-for-native','install -D -o 65532 -g 65532 -m 0400 /source/areas-super-dsn /edge/areas-super-dsn; install -D -o 65532 -g 65532 -m 0400 /source/probe-client.pem /edge/probe-client.pem; install -D -o 65532 -g 65532 -m 0400 /source/probe-client-key.pem /edge/probe-client-key.pem')
  if r.returncode:raise ValueError('INSTALLER_RESTORE_FAILED')
  stage='native-contract'
  argv=['docker','run','--rm','--name',client,'--label',label+'='+rid,'--network',stack.PROJECT+'_data','--read-only','--user','65532:65532','--cap-drop','ALL','--security-opt','no-new-privileges:true','--memory','128m','--cpus','1','--pids-limit','64','--mount',f'type=bind,src={binary},dst=/privateareas.test,readonly','--mount',f'type=bind,src={edge_binary},dst=/maps-edge-under-test,readonly','--mount',f'type=volume,src={volume},dst=/run/maps,readonly','--env','MAPS_PRIVATE_AREA_CONTRACT_FILE=/run/maps/areas-config.json','--env','MAPS_PRIVATE_AREA_EDGE_BIN=/maps-edge-under-test','--env','MAPS_PRIVATE_ROUTING_CONTRACT_FILE=/run/maps/routing-config.json','--entrypoint','/privateareas.test',native_image_id,'-test.v','-test.run','^TestNativePrivate(Area|Routing)','-test.timeout','30s']
  commands.append({'stage':stage,'argv':argv});r=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=45);native_code=r.returncode;raw=r.stdout+r.stderr
  if any(value in raw for value in [password,routing_password,relay_aes,*[v for v in state.values() if isinstance(v,str)]]) or 'PRIVATE KEY-----' in raw:raw='';raise ValueError('PRIVATE_VALUE_IN_NATIVE_OUTPUT')
  (a.output/'native.txt').write_text(raw)
  if native_code:failure='native_assertion_failure'
 except BaseException as err:
  failure=failure or 'setup_or_runtime_failure';commands.append({'failure_class':type(err).__name__})
 finally:
  stage_before_cleanup=stage;cleanup=[]
  for name in [client,init]:
   owner=subprocess.run(['docker','inspect','--format','{{index .Config.Labels "'+label+'"}}',name],capture_output=True,text=True)
   if owner.returncode==0 and owner.stdout.strip()==rid:
    try:call('cleanup-client','docker','rm','--force',name)
    except BaseException:cleanup.append('client-cleanup-failed')
  if tool:
   try:call('cleanup-operator',*compose,'exec','--no-TTY','database','rm','-f',tool,dsn_remote)
   except BaseException:cleanup.append('operator-cleanup-failed')
  if created_db:
   try:sql('postgres','DROP DATABASE '+database+';')
   except BaseException:cleanup.append('database-cleanup-failed')
  if created_role:
   try:sql('postgres','DROP ROLE '+login+', '+routing_login+';')
   except BaseException:cleanup.append('role-cleanup-failed')
  if created_volume:
   owner=subprocess.run(['docker','volume','inspect','--format','{{index .Labels "'+label+'"}}',volume],capture_output=True,text=True)
   if owner.returncode==0 and owner.stdout.strip()==rid:
    try:call('cleanup-volume','docker','volume','rm',volume)
    except BaseException:cleanup.append('volume-cleanup-failed')
   else:cleanup.append('volume-owner-mismatch')
  shutil.rmtree(private)
  stable=all((ROOT/n).is_file() and sha(ROOT/n)==digest for n,digest in locals().get('inputs',{}).items())
  result={'run_id':rid,'status':'passed' if not failure and not cleanup and stable else 'failed','failure_class':failure,'stage':stage_before_cleanup,'elapsed_seconds':round(time.monotonic()-started,2),'native_exit_code':native_code,'named_failures':[line.strip() for line in raw.splitlines() if '--- FAIL:' in line]+[name for name,ok in installer_checks.items() if not ok],'installer_checks':installer_checks,'installer_mutation':a.mutate_installer,'cleanup_errors':cleanup,'private_runtime_removed':not private.exists(),'inputs_unchanged':stable,'native_binary_sha256':binary_sha,'edge_binary_sha256':edge_binary_sha,'edge_mount_mutant':edge_mutant,'toolchain':locals().get('toolchain'),'database_image_id':locals().get('database_image_id'),'native_image_id':locals().get('native_image_id'),'artifacts_sha256':{p.name:sha(p) for p in a.output.iterdir() if p.is_file()},'inputs_sha256':locals().get('inputs',{}),'commands':commands,'mutant_role_guard':mutant,'scope':'native dependency contract, separate disposable database/login/volume, verified TLS, UID 65532; fixed domain principal, no Java/browser/operator acceptance'}
  (a.output/'report.json').write_text(json.dumps(result,indent=2)+'\n')
  if mutant:role_source.write_text(original)
  if edge_mutant:edge_source.write_text(edge_original)
 print(json.dumps({k:v for k,v in result.items() if k not in ['inputs_sha256','commands']}));return result['status']!='passed'
if __name__=='__main__':raise SystemExit(main())
