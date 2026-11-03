#!/usr/bin/env python3
"""Verify typed controls and actual native protobuf effects before pathfinding."""
from pathlib import Path
import datetime,hashlib,json,os,secrets,subprocess
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P02/routing-controls'/rid;run.mkdir(parents=True);runtime=ROOT/'.tools/P02'/rid;runtime.mkdir(parents=True);module=ROOT/'experiments/P02/routing';source=ROOT/'evidence/P02/routing-adapter/20261019T112739.643893Z/report.json';reference=json.loads(source.read_text());graphdir=ROOT/reference['runtime_directory'];image=reference['image'];prefix='maps-controls-'+secrets.token_hex(5);network=prefix+'-net';label='mapsservice.p02.run='+rid;commands=[];errors=[];resources=[];env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOCACHE=str(ROOT/'.tools/go-cache'),GOPATH=str(ROOT/'.tools/go-path'));go=str(ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go')
 report={'run_id':rid,'started_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'commands':commands,'errors':errors,'scope':'Typed Go native vehicle, polygon and directed fractional cost controls; current revision/approval/authority/time/graph gates. No application RBAC, actual source coverage or production acceptance.','production_ready':False,'graph_release':reference['graph_release'],'reference_report':str(source.relative_to(ROOT))}
 inputs=[Path(__file__),source,source.parent/'native/adapter-results.json',ROOT/'config/contracts/metadata.v1.json',ROOT/'config/contracts/limits.v1.json']+[p for p in module.rglob('*') if p.is_file()]
 input_snapshot={str(p.relative_to(ROOT)):sha(p) for p in inputs}
 def call(name,args,cwd=ROOT,command_env=None,required=True,timeout=90):
  try:p=subprocess.run(args,cwd=cwd,env=command_env or env,capture_output=True,text=True,timeout=timeout);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired as exc:out=exc.stdout.decode() if isinstance(exc.stdout,bytes) else exc.stdout or '';err='Timed out';code=124
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);commands.append({'name':name,'argv':args,'exit_code':code,'cwd':str(cwd)})
  if code and required:raise RuntimeError(name+' failed; retained logs')
  return out,code
 try:
  endpoint,_=call('local-docker',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
  if not endpoint.strip().startswith('unix://'):raise ValueError('Local Unix Docker required')
  for name,value in reference['graph_files_sha256'].items():
   if sha(graphdir/name)!=value:raise ValueError('Accepted graph artifact changed')
  call('unit-race',[go,'test','-race','-count=1','-timeout=30s','-json','./...'],cwd=module,timeout=60);call('vet',[go,'vet','./...'],cwd=module);formatted,_=call('gofmt',[str(Path(go).parent/'gofmt'),'-l','client.go','client_test.go','metadata.go','metadata_test.go','cmd'],cwd=module)
  if formatted.strip():raise ValueError('Go formatting drift')
  call('build-client',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'control-probe'),'./cmd/control-probe'],cwd=module,command_env=dict(env,GOOS='linux',GOARCH='arm64',CGO_ENABLED='0'))
  call('network',['docker','network','create','--internal','--label',label,network]);resources.append(('network',network));engine=prefix+'-engine';call('engine',['docker','run','--detach','--name',engine,'--label',label,'--network',network,'--platform','linux/arm64','--memory','512m','--cpus','1','--pids-limit','128','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--tmpfs','/tmp:rw,size=16777216','--mount','type=bind,src='+str(graphdir)+',dst=/data,readonly',image,'valhalla_service','/data/valhalla.json','1']);resources.append(('container',engine))
  wait="import urllib.request,sys,time;\nfor i in range(40):\n try:urllib.request.urlopen(sys.argv[1]+'/status',timeout=1).close();break\n except OSError:time.sleep(.2)\nelse:raise RuntimeError('Engine not ready')";call('wait',['docker','run','--rm','--network',network,'--platform','linux/arm64','--memory','128m',image,'python3','-c',wait,'http://'+engine+':8002'])
  proofdir=run/'native';proofdir.mkdir();args=['docker','run','--rm','--label',label,'--network',network,'--platform','linux/arm64','--memory','128m','--cpus','.5','--read-only','--cap-drop','ALL','--env','MAPS_PROBE_OUTPUT=/proof','--env','MAPS_REFERENCE_RESULTS=/reference.json','--env','MAPS_ENGINE_URL=http://'+engine+':8002','--env','MAPS_GRAPH_RELEASE='+reference['graph_release'],'--mount','type=bind,src='+str(runtime/'control-probe')+',dst=/probe,readonly','--mount','type=bind,src='+str(proofdir)+',dst=/proof','--mount','type=bind,src='+str(source.parent/'native/adapter-results.json')+',dst=/reference.json,readonly',image,'/probe'];raw,_=call('native-controls',args,timeout=90);report['actual']=json.loads(raw)
  if not report['actual']['passed'] or not all(c['passed'] for c in report['actual']['checks']):raise ValueError('Native control assertions failed')
  report['outcome']='passed_typed_native_controls_with_legality_and_current_state_guards'
 except Exception as exc:errors.append(type(exc).__name__+': '+str(exc));report['outcome']='failed'
 finally:
  for kind,name in reversed(resources):
   fmt='{{index .Config.Labels "mapsservice.p02.run"}}' if kind=='container' else '{{index .Labels "mapsservice.p02.run"}}';actual,_=call('owner-'+name,['docker',kind,'inspect','--format',fmt,name],required=False)
   if actual.strip()!=rid:errors.append('Cleanup owner mismatch '+name);continue
   _,code=call('cleanup-'+name,['docker','rm','--force','--volumes',name] if kind=='container' else ['docker','network','rm',name],required=False)
   if code:errors.append('Owned fixture cleanup failed')
  current_inputs=[Path(__file__),source,source.parent/'native/adapter-results.json',ROOT/'config/contracts/metadata.v1.json',ROOT/'config/contracts/limits.v1.json']+[p for p in module.rglob('*') if p.is_file()]
  if {str(p.relative_to(ROOT)):sha(p) for p in current_inputs}!=input_snapshot:errors.append('Input changed during run; proof rejected');report['outcome']='failed_changed_inputs'
  report['finished_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();report['inputs_sha256']=input_snapshot;report['artifacts_sha256']={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'evidence':str(run.relative_to(ROOT)),'outcome':report['outcome'],'errors':errors},indent=2));return bool(errors)
if __name__=='__main__':raise SystemExit(main())
