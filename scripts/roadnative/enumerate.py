#!/usr/bin/env python3
"""Offline, bounded SDK inventory of an already sealed tiny native graph."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,secrets,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import install_cancellation,run

def sha(p):
 with p.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--graph',type=Path,required=True);ap.add_argument('--tool-receipt',type=Path,required=True);a=ap.parse_args();install_cancellation()
 rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P10/native-enumeration'/rid;out.mkdir(parents=True);started=time.monotonic();report=dict(status='running',run_id=rid,commands=[],errors=[],production_ready=False,scope='Offline complete bounded native SDK inventory on an exact sealed engineering graph. No source/national/legality/durable-road grouping/production admission.')
 name='maps-native-enumeration-'+secrets.token_hex(5);label='mapsservice.native_enumeration.run';owned=False
 def save(): (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 save()
 try:
  graph=a.graph.resolve();graph.relative_to(ROOT);receipt=a.tool_receipt.resolve();receipt.relative_to(ROOT);tool=json.loads(receipt.read_text());manifest=json.loads((graph/'manifest.json').read_text());binary=ROOT/tool['runtime_directory']/'native-road-inventory'
  if tool.get('status')!='passed' or tool.get('exit_code')!=0 or sha(binary)!=tool['outputs_sha256']['native-road-inventory'] or sha(ROOT/'tools/native-road-inventory/main.cc')!=tool['source_sha256']:raise ValueError('pinned_tool_receipt_mismatch')
  if manifest.get('production_admitted') is not False or manifest['engine_image']!=tool['engine_identity'] or manifest['bytes']>32*1024*1024 or len(manifest['files_sha256'])>64:raise ValueError('graph_policy_mismatch')
  inputs={str(receipt.relative_to(ROOT)):sha(receipt),str(binary.relative_to(ROOT)):sha(binary),str((graph/'manifest.json').relative_to(ROOT)):sha(graph/'manifest.json'),'tools/native-road-inventory/main.cc':sha(ROOT/'tools/native-road-inventory/main.cc'),str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))}
  for n,h in manifest['files_sha256'].items():
   p=(graph/n).resolve();p.relative_to(graph)
   if not p.is_file() or p.is_symlink() or sha(p)!=h:raise ValueError('sealed_graph_drift')
   inputs[str(p.relative_to(ROOT))]=h
  endpoint=subprocess.run(['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'],capture_output=True,text=True,timeout=10)
  if endpoint.returncode or not endpoint.stdout.strip().startswith('unix://') or os.environ.get('DOCKER_HOST') or os.environ.get('DOCKER_CONTEXT'):raise ValueError('local_docker_required')
  argv=['docker','run','--name',name,'--label',label+'='+rid,'--platform','linux/arm64','--pull','never','--network','none','--read-only','--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','32','--cap-drop','ALL','--security-opt','no-new-privileges:true','--mount','type=bind,src='+str(graph)+',dst=/data,readonly','--mount','type=bind,src='+str(binary)+',dst=/inventory,readonly','--entrypoint','/inventory',tool['image'],'/data/tiles'];owned=True
  print(json.dumps(dict(operation='native_road_inventory',stage='enumerate',run_id=rid,event='started')),flush=True)
  p=run(argv,cwd=ROOT,timeout=60,grace=5);(out/'inventory.json').write_text(p.stdout);(out/'native.stderr').write_text(p.stderr);report['commands'].append(dict(argv=argv,exit_code=p.returncode,elapsed_seconds=time.monotonic()-started))
  if p.returncode:raise ValueError('native_inventory_refused')
  doc=json.loads(p.stdout)
  if len(p.stdout.encode())>1048576 or doc['version']!=1 or doc['engine_version']!='3.9.1' or doc['edge_count']!=len(doc['edges']) or not 0<doc['edge_count']<=1024 or not 0<doc['tiles']<=64 or not 0<doc['vertices']<=8192:raise ValueError('native_inventory_contract')
  if any(sha(ROOT/n)!=h for n,h in inputs.items()):raise ValueError('input_drift')
  seal=dict(Graph=manifest['graph_release'],SourceSHA256=manifest['source_sha256'],ToolSHA256=sha(binary),OutputSHA256=sha(out/'inventory.json'),EngineImage=tool['engine_identity']);(out/'seal.json').write_text(json.dumps(seal,indent=2)+'\n')
  report.update(status='passed',inputs_sha256=inputs,graph_directory=str(graph.relative_to(ROOT)),inventory='inventory.json',seal='seal.json',edge_count=doc['edge_count'],vertices=doc['vertices'],tiles=doc['tiles'])
 except BaseException as error:report.update(status='failed');report['errors'].append(str(error) if isinstance(error,ValueError) else type(error).__name__)
 finally:
  if owned:
   q=subprocess.run(['docker','inspect','--format','{{index .Config.Labels "'+label+'"}}',name],capture_output=True,text=True,timeout=10)
   if q.returncode==0 and q.stdout.strip()==rid:
    cleanup=subprocess.run(['docker','rm','-f',name],capture_output=True,text=True,timeout=15);report['cleanup_exit_code']=cleanup.returncode
    if cleanup.returncode:report['status']='failed';report['errors'].append('owned_cleanup_failed')
  report.update(elapsed_seconds=time.monotonic()-started,artifacts_sha256={p.name:sha(p) for p in out.iterdir() if p.is_file() and p.name!='report.json'});save()
 print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=report['errors'])),flush=True);return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())
