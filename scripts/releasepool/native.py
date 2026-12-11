#!/usr/bin/env python3
"""Actual retained native G1/G2 engines behind bounded whole-release leases."""
from pathlib import Path
import argparse
import datetime as dt,hashlib,json,os,secrets,subprocess,sys,shutil,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P13/pool-native'/rid;out.mkdir(parents=True);runtime=ROOT/'.tools/P13/pool-native'/rid;runtime.mkdir(parents=True)
 report=dict(status='running',commands=[],errors=[],started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),scope='Actual pinned Valhalla G1/G2 behind whole-set leases and live PostGIS grant checks in the same switch. Release authority and tile/search adapters are owned fixtures.',production_ready=False)
 env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOMAXPROCS='2',GOFLAGS='-mod=readonly -p=2',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'))
 files=[Path(__file__),ROOT/'scripts/dev/owned_process.py',ROOT/'go.mod',ROOT/'go.sum',ROOT/'config/technology/P02-candidates.json',ROOT/'config/toolchain/stack-images.json']+[p for folder in ['internal/releasepool','internal/releases','internal/routinggraph'] for p in (ROOT/folder).glob('*.go')]
 sys.path.insert(0,str(ROOT/'scripts/testing'))
 from go_closure import project_inputs
 files=sorted(set(files+project_inputs(ROOT,ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go',env,['./internal/releasepool'],report)))
 inputs={str(p.relative_to(ROOT)):sha(p) for p in files};report['inputs_sha256']=inputs
 for migration in (ROOT/'internal/platform/database/sql/migrations').glob('*.sql'):
  inputs[str(migration.relative_to(ROOT))]=sha(migration)
 for n in inputs:
  p=out/'inputs'/(n+'.snapshot');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/n).read_bytes())
 go=ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go';prefix='maps-release-pools-'+secrets.token_hex(5);label='mapsservice.p13.pools.run='+rid;network=prefix+'-net';owned=[];db_secret=runtime/'database-password'
 def call(name,argv,timeout=120,custom=None,required=True):
  p=owned_run([str(x) for x in argv],cwd=ROOT,env=custom or env,timeout=timeout);(out/(name+'.stdout')).write_text(p.stdout);(out/(name+'.stderr')).write_text(p.stderr);report['commands'].append(dict(name=name,argv=[str(x) for x in argv],exit_code=p.returncode))
  if p.returncode and required:raise ValueError(name+' failed')
  return p
 install_cancellation()
 try:
  p=call('local-docker',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
  if not p.stdout.strip().startswith('unix://') or os.environ.get('DOCKER_HOST') or os.environ.get('DOCKER_CONTEXT'):raise ValueError('Local Unix Docker context required')
  preexisting_ids=call('preexisting',['docker','ps','--all','--quiet','--no-trunc']).stdout.splitlines()
  proof=json.loads((ROOT/'evidence/P09/P09-W01/manifest.json').read_text())
  raw=json.loads((ROOT/'evidence/P09/graph-runs/20261020T124650.910042Z/report.json').read_text());graphs=ROOT/raw['runtime_directory'];image=raw['engine_image']
  for n,h in raw['candidate_files_sha256'].items():
   if sha(graphs/n)!=h:raise ValueError('Retained native graph drift '+n)
   inputs[str((graphs/n).relative_to(ROOT))]=h
   snapshot=out/'inputs'/(str((graphs/n).relative_to(ROOT))+'.snapshot');snapshot.parent.mkdir(parents=True,exist_ok=True);snapshot.write_bytes((graphs/n).read_bytes())
  corrupt=out/'fixtures';corrupt.mkdir();faults=[]
  for kind in ['graph','source']:
   copied=corrupt/('corrupt-'+kind);shutil.copytree(graphs/'g2',copied)
   target=next(copied.rglob('*.gph')) if kind=='graph' else copied/'source.osm'
   original_sha256=sha(target);data=bytearray(target.read_bytes());data[0]^=1;target.chmod(0o644);target.write_bytes(data);target.chmod(0o444)
   faults.append(dict(kind=kind,path=str(target.relative_to(out)),before_sha256=original_sha256,after_sha256=sha(target)))
  (out/'corruption.json').write_text(json.dumps(faults,indent=2)+'\n')
  report['native_graph_files_sha256']=raw['candidate_files_sha256'];report['graph_runtime_directory']=str(graphs.relative_to(ROOT));report['engine_image']=image
  call('unit-race',[go,'test','-race','-count=1','-timeout=45s','-v','./internal/releasepool','./internal/releases'])
  call('build-native',[go,'test','-tags','integration','-c','-o',runtime/'pools.test','./internal/releasepool'],custom=dict(env,CGO_ENABLED='0',GOOS='linux',GOARCH='arm64'))
  report['binary_sha256']=sha(runtime/'pools.test');report['runtime_directory']=str(runtime.relative_to(ROOT))
  call('network',['docker','network','create','--internal','--label',label,network]);owned.append(('network',network))
  for name in ['g1','g2']:
   container=prefix+'-'+name;owned.append(('container',container));call('start-'+name,['docker','run','--detach','--name',container,'--label',label,'--network',network,'--platform','linux/arm64','--pull','never','--memory','512m','--memory-swap','512m','--cpus','1','--pids-limit','128','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--tmpfs','/tmp:rw,size=32m','--mount','type=bind,src='+str(graphs/name)+',dst=/data,readonly',image,'valhalla_service','/data/valhalla.json','1'])
  database=json.loads((ROOT/'config/toolchain/stack-images.json').read_text())
  db_secret.write_text(secrets.token_hex(32));db_secret.chmod(0o444)
  db=prefix+'-db';owned.append(('container',db))
  report['database_image']=database['postgis']
  call('start-database',['docker','run','--detach','--name',db,'--label',label,'--network',network,
       '--platform',database['postgis_platform'],'--pull','never','--memory','768m','--memory-swap','768m','--cpus','1',
       '--pids-limit','128','--security-opt','no-new-privileges:true','--env','POSTGRES_USER=maps_bootstrap',
       '--env','POSTGRES_DB=maps','--env','POSTGRES_PASSWORD_FILE=/run/secrets/password',
       '--mount','type=bind,src='+str(db_secret)+',dst=/run/secrets/password,readonly',database['postgis']])
  deadline=time.monotonic()+35
  while True:
   ready=call('database-ready',['docker','exec',db,'pg_isready','-h','127.0.0.1','-U','maps_bootstrap','-d','maps'],timeout=5,required=False)
   if ready.returncode==0:break
   if time.monotonic()>=deadline:raise ValueError('Owned PostGIS readiness deadline')
   time.sleep(.25)
  name=prefix+'-client';owned.append(('container',name))
  call('native-chains',['docker','run','--name',name,'--label',label,'--network',network,'--platform','linux/arm64','--pull','never','--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','96','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--env','MAPS_POOL_FIXTURE=owned-disposable','--env','MAPS_GRAPH_PREFIX='+prefix,'--mount','type=bind,src='+str(db_secret)+',dst=/fixture-db/password,readonly','--mount','type=bind,src='+str(graphs)+',dst=/fixtures,readonly','--mount','type=bind,src='+str(corrupt)+',dst=/corruption,readonly','--mount','type=bind,src='+str(runtime/'pools.test')+',dst=/pools.test,readonly',image,'/pools.test','-test.v','-test.run','^TestNativePoolGraphChains$','-test.timeout','40s'],timeout=55)
  if '--- PASS: TestNativePoolGraphChains (' not in (out/'native-chains.stdout').read_text():raise ValueError('Native graph inventory missing')
  for _,name in owned[1:]:call('bounds-'+name,['docker','inspect','--format','{{json .State}} memory={{.HostConfig.Memory}} cpus={{.HostConfig.NanoCpus}} pids={{.HostConfig.PidsLimit}}',name])
  after=call('preexisting-after',['docker','ps','--all','--quiet','--no-trunc']).stdout.splitlines()
  if not set(preexisting_ids)<=set(after):raise ValueError('Preexisting container missing')
  report.update(status='passed',native_graph_chains_passed=True,preexisting_containers_preserved=True)
 except Exception as e:report['errors'].append(type(e).__name__+': '+str(e));report['status']='failed'
 finally:
  for kind,name in reversed(owned):
   fmt='{{index .Config.Labels "mapsservice.p13.pools.run"}}' if kind=='container' else '{{index .Labels "mapsservice.p13.pools.run"}}'
   try:
    p=call('owner-'+name,['docker',kind,'inspect','--format',fmt,name],required=False)
    if p.stdout.strip()!=rid:raise ValueError('Owner mismatch '+name)
    if kind=='container':call('logs-'+name,['docker','logs','--tail','50',name],required=False)
    call('cleanup-'+name,['docker',kind,'rm',*(['--force','--volumes'] if kind=='container' else []),name])
   except Exception as e:report['errors'].append(str(e))
  db_secret.unlink(missing_ok=True)
  if any(sha(ROOT/n)!=h for n,h in inputs.items()):report['errors'].append('Input drift')
  if report['errors']:report['status']='failed'
  report['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat();report['artifacts_sha256']={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file()};(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--reader-leases',action='store_true',help='only actual pinned foreground-engine reader inheritance/drain; no full graph-chain rerun')
 parser.add_argument('--managed-host',action='store_true',help='only explicit managed Linux Valhalla host lifecycle on the existing tiny graph')
 parser.add_argument('--managed-retained',action='store_true',help='only two independently pinned managed retained graph engines in one Linux namespace')
 args=parser.parse_args()
 if sum([args.reader_leases,args.managed_host,args.managed_retained]) > 1:parser.error('select one native scope')
 if args.reader_leases or args.managed_host or args.managed_retained:
  from native_readers import main as reader_main
  sys.exit(reader_main(managed_host=args.managed_host,managed_retained=args.managed_retained))
 sys.exit(main())
