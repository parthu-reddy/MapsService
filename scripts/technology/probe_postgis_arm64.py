#!/usr/bin/env python3
"""Isolated ARM64 PostGIS candidate and unchanged metadata/SQL comparison; no pin promotion."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,re,secrets,shutil,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation
sys.path.insert(0,str(ROOT/'scripts/implementation'))
from fixture_diagnostics import stage_event
sys.path.insert(0,str(ROOT/'scripts/technology'))
from run_postgis_probe import parse_probe_output
BASE='docker.io/postgres:18.6-trixie@sha256:a8be76d23699a6c366437e9f80ead007975f24c35e01c9ee0533c6930ab57ac1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--binary-report',type=Path,required=True);a=ap.parse_args()
 rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P02/postgis-arm64-comparison'/rid;out.mkdir(parents=True);runtime=ROOT/'.tools/P02/postgis-arm64'/rid;runtime.mkdir(parents=True,mode=0o700);source=out/'upstream';source.mkdir()
 prior=json.loads(a.binary_report.read_text());binary_dir=ROOT/'.tools/P10/contracts'/prior['run_id'];pins=json.loads((ROOT/'config/toolchain/stack-images.json').read_text());original=pins['postgis'];client_image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
 files=[Path(__file__),ROOT/'scripts/implementation/fixture_diagnostics.py',ROOT/'scripts/dev/owned_process.py',ROOT/'scripts/technology/run_postgis_probe.py',ROOT/'experiments/P02/postgis-probe.sql',ROOT/'config/toolchain/stack-images.json',ROOT/'config/technology/P02-candidates.json']
 inputs={str(p.relative_to(ROOT)):sha(p) for p in files};d=dict(status='running',run_id=rid,started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),scope='Isolated diagnostic native ARM64 candidate from official PostgreSQL base and same pinned PostGIS package/init scripts. Reuses unchanged compiled metadata tests and original tiny SQL oracles; no default/production image promotion, real-source/India acceptance or general performance claim.',commands=[],errors=[],engines={},inputs_sha256=inputs,build_only_reuse=dict(report=str(a.binary_report),parent_outcome=prior.get('outcome'),native_parent_reused_as_pass=False),base_image=BASE,original_image=original)
 owned=[];networks=[];volumes=[];passwords=[];label='mapsservice.p02.architecture.run';builder='maps-p02-arm-build-'+secrets.token_hex(5)
 def write():d['artifacts_sha256']={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p.name!='report.json'};(out/'report.json').write_text(json.dumps(d,indent=2)+'\n')
 def call(name,argv,data=None,required=True,timeout=120):
  at=time.monotonic();stage_event(out,rid,name,'started')
  try:p=owned_run(argv,cwd=ROOT,timeout=timeout,grace=15);stdout,stderr,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired:stdout,stderr,code='','bounded diagnostic command timeout',124
  for password in passwords:stdout=stdout.replace(password,'[REDACTED]');stderr=stderr.replace(password,'[REDACTED]')
  (out/(name+'.stdout')).write_text(stdout);(out/(name+'.stderr')).write_text(stderr);d['commands'].append(dict(name=name,argv=argv,exit_code=code,elapsed_seconds=time.monotonic()-at));stage_event(out,rid,name,'completed',exit_code=code,elapsed_seconds=time.monotonic()-at);write()
  if required and code:raise RuntimeError(name+' failed; retained output')
  return stdout,code
 def cleanup_container(name):
  owner,code=call('owner-'+name,['docker','inspect','--format','{{index .Config.Labels "'+label+'"}}',name],required=False)
  if not code and owner.strip()==rid:call('remove-'+name,['docker','rm','--force','--volumes',name])
  else:d['errors'].append('Unverified owned container; retained '+name)
 install_cancellation();write()
 try:
  d['free_bytes_before']=shutil.disk_usage(ROOT).free
  if d['free_bytes_before']<3*(1<<30):raise RuntimeError('Diagnostic image build requires 3 GiB free')
  endpoint,_=call('local-endpoint',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
  if not endpoint.strip().startswith('unix://') or os.environ.get('DOCKER_HOST') or os.environ.get('DOCKER_CONTEXT'):raise RuntimeError('Local Unix Docker only')
  for n,h in prior['inputs_sha256'].items():
   if sha(ROOT/n)!=h:raise RuntimeError('Binary build source drift '+n)
   inputs[n]=h
  d['binary_sha256']={}
  for n in ['metadata.test','maps-db']:
   p=binary_dir/n;h=prior['binary_sha256'][n]
   if sha(p)!=h:raise RuntimeError('Reused binary drift '+n)
   d['binary_sha256'][str(p.relative_to(ROOT))]=h
  for path,name in [('/docker-entrypoint-initdb.d/10_postgis.sh','initdb-postgis.sh'),('/usr/local/bin/update-postgis.sh','update-postgis.sh')]:
   raw,_=call('extract-'+name,['docker','run','--rm','--network','none','--platform','linux/amd64','--memory','64m','--cpus','1','--entrypoint','/bin/cat',original,path]);(source/name).write_text(raw)
   mode,_=call('mode-'+name,['docker','run','--rm','--network','none','--platform','linux/amd64','--memory','64m','--cpus','1','--entrypoint','/usr/bin/stat',original,'-c','%a',path]);(source/name).chmod(int(mode.strip(),8))
  version,_=call('postgis-package-version',['docker','run','--rm','--network','none','--platform','linux/amd64','--memory','64m','--cpus','1','--entrypoint','/bin/sh',original,'-c','printf %s "$POSTGIS_VERSION"'])
  if not re.fullmatch(r'[0-9A-Za-z.+~:-]+',version):raise RuntimeError('Unexpected package version')
  d['postgis_package_version']=version
  call('pull-native-base',['docker','pull','--platform','linux/arm64',BASE],timeout=300)
  arch,_=call('native-base-architecture',['docker','image','inspect','--format','{{.Architecture}}',BASE])
  if arch.strip()!='arm64':raise RuntimeError('Base is not ARM64')
  install='set -eu\napt-get update\napt-get install -y --no-install-recommends ca-certificates postgresql-18-postgis-3='+version+' postgresql-18-postgis-3-scripts='+version+'\nrm -rf /var/lib/apt/lists/*\ncp -p /maps-source/initdb-postgis.sh /docker-entrypoint-initdb.d/10_postgis.sh\ncp -p /maps-source/update-postgis.sh /usr/local/bin/update-postgis.sh\npostgres --version\ndpkg-query -W\n'
  (out/'install.sh').write_text(install);owned.append(builder)
  call('build-native-packages',['docker','run','--name',builder,'--label',label+'='+rid,'--platform','linux/arm64','--memory','768m','--memory-swap','768m','--cpus','2','--pids-limit','256','--security-opt','no-new-privileges:true','--mount','type=bind,src='+str(source)+',dst=/maps-source,readonly','--entrypoint','/bin/sh',BASE,'-ceu',install],timeout=300)
  tag='mapsservice/postgis-arm64-diagnostic:'+rid.lower();image,_=call('commit-native-candidate',['docker','commit','--change','ENTRYPOINT ["docker-entrypoint.sh"]','--change','CMD ["postgres"]','--change','ENV POSTGIS_MAJOR=3','--change','ENV POSTGIS_VERSION='+version,builder,tag]);image=image.strip();d['candidate_image']=image;d['candidate_tag']=tag
  cleanup_container(builder);owned.remove(builder)
  arch,_=call('candidate-architecture',['docker','image','inspect','--format','{{.Architecture}}',image])
  if arch.strip()!='arm64':raise RuntimeError('Candidate is not ARM64')
  (out/'candidate.json').write_text(json.dumps(dict(status='built_not_admitted',image=image,platform='linux/arm64',base_image=BASE,postgis_package_version=version,source_image=original),indent=2)+'\n')
  for name,db_image,platform in [('arm64',image,'linux/arm64'),('amd64',original,'linux/amd64')]:
   network='maps-p02-'+name+'-'+secrets.token_hex(5);database=network+'-db';volume=network+'-data';private=runtime/name;private.mkdir(mode=0o700);secret={k:secrets.token_hex(32) for k in ['operator','spatial','routing','martin']};passwords.extend(secret.values())
   (private/'database_password').write_text(secret['operator']);(private/'database_password').chmod(0o444)
   for k,v in secret.items():
    user='maps_bootstrap' if k=='operator' else 'fixture_'+k;p=private/(k+'_dsn');p.write_text('postgres://'+user+':'+v+'@database:5432/maps?sslmode=disable\n');p.chmod(0o400)
   call(name+'-network',['docker','network','create','--internal','--label',label+'='+rid,network]);networks.append(network)
   call(name+'-volume',['docker','volume','create','--label',label+'='+rid,volume]);volumes.append(volume);owned.append(database)
   call(name+'-start',['docker','run','--detach','--name',database,'--label',label+'='+rid,'--network',network,'--network-alias','database','--platform',platform,'--memory','768m','--cpus','1','--pids-limit','256','--security-opt','no-new-privileges:true','--env','POSTGRES_USER=maps_bootstrap','--env','POSTGRES_DB=maps','--env','POSTGRES_PASSWORD_FILE=/run/secrets/database_password','--mount','type=bind,src='+str(private/'database_password')+',dst=/run/secrets/database_password,readonly','--mount','type=volume,src='+volume+',dst=/var/lib/postgresql','--mount','type=bind,src='+str(ROOT/'experiments/P02/postgis-probe.sql')+',dst=/maps-sql-probe.sql,readonly',db_image])
   def ready(suffix):
    until=time.monotonic()+70
    while time.monotonic()<until:
     _,code=call(name+'-ready-'+suffix,['docker','exec',database,'pg_isready','-h','127.0.0.1','-U','maps_bootstrap','-d','maps'],required=False)
     if code==0:return
     time.sleep(.5)
    raise RuntimeError(name+' readiness deadline')
   ready('initial');client=network+'-client';owned.append(client)
   args=['docker','run','--name',client,'--label',label+'='+rid,'--network',network,'--platform','linux/arm64','--memory','256m','--cpus','1','--pids-limit','96','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--env','MAPS_DATABASE_FIXTURE=owned-disposable','--mount','type=bind,src='+str(binary_dir/'metadata.test')+',dst=/metadata.test,readonly','--mount','type=bind,src='+str(binary_dir/'maps-db')+',dst=/maps-db,readonly','--mount','type=bind,src='+str(private)+',dst=/secrets,readonly','--mount','type=bind,src='+str(ROOT/'tests/fixtures/areas')+',dst=/fixtures,readonly',client_image,'/metadata.test']
   stdout,code=call(name+'-native',args+['-test.v','-test.run','^TestNativeMetadata$','-test.timeout','125s'],required=False,timeout=385);cleanup_container(client);owned.remove(client);result=dict(native_exit_code=code,platform=platform,image=db_image,cases_passed=[line.split('TestNativeMetadata/')[1].split(' (')[0] for line in stdout.splitlines() if line.startswith('    --- PASS: TestNativeMetadata/')]);d['engines'][name]=result
   if not code:
    call(name+'-stop',['docker','stop',database]);call(name+'-restart',['docker','start',database]);ready('restart');client=network+'-recovery';owned.append(client);argv=list(args);argv[argv.index(network+'-client')]=client
    _,rc=call(name+'-recovery',argv+['-test.v','-test.run','^TestNativeMetadataRecovery$','-test.timeout','25s'],required=False,timeout=35);result['restart_exit_code']=rc;cleanup_container(client);owned.remove(client)
   raw,rc=call(name+'-sql-oracles',['docker','exec','-i',database,'psql','-X','-At','-v','ON_ERROR_STOP=1','-U','maps_bootstrap','-d','maps','-f','/maps-sql-probe.sql'],required=False)
   if not rc:result['sql_oracles']=parse_probe_output(raw)
   result['sql_oracle_exit_code']=rc;call(name+'-logs',['docker','logs','--tail','150',database],required=False);cleanup_container(database);owned.remove(database);call(name+'-remove-network',['docker','network','rm',network]);networks.remove(network);call(name+'-remove-volume',['docker','volume','rm',volume]);volumes.remove(volume);write()
  d['status']='completed_diagnostic_not_admitted'
 except Exception as error:d['status']='failed';d['errors'].append(type(error).__name__+': '+str(error))
 finally:
  for name in list(reversed(owned)):
   try:cleanup_container(name)
   except Exception as error:d['errors'].append('Owned cleanup failed '+name)
  for kind,names in [('network',networks),('volume',volumes)]:
   for name in names:
    try:
     owner,code=call('owner-'+name,['docker',kind,'inspect','--format','{{index .Labels "'+label+'"}}',name],required=False)
     if not code and owner.strip()==rid:call('remove-'+name,['docker',kind,'rm',name])
    except Exception:d['errors'].append('Owned resource retained '+name)
  if any(sha(ROOT/n)!=h for n,h in inputs.items()):d['errors'].append('Diagnostic input drift')
  d['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat();write()
 print(json.dumps(dict(status=d['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=d['errors'],engines={k:{n:v for n,v in r.items() if n!='sql_oracles'} for k,r in d['engines'].items()}),indent=2));return bool(d['errors'])
if __name__=='__main__':sys.exit(main())
