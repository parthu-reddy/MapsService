#!/usr/bin/env python3
"""Accept the initial runtime compatibility matrix; never the final P02 stack lock."""
from pathlib import Path
import datetime,hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 start=datetime.datetime.now(datetime.timezone.utc);run=ROOT/'evidence/P02/dependency-matrix'/start.strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True);errors=[];artifacts=[];commands=[];used={}
 def check_report(name,pattern,platform=None):
  choices=[(p,json.loads(p.read_text())) for p in sorted(ROOT.glob(pattern))];choices=[x for x in choices if platform is None or x[1].get('platform')==platform]
  if not choices:raise ValueError('Missing runtime cell '+name)
  p,d=choices[-1]
  if d.get('errors') or not d.get('outcome','').startswith('passed'):raise ValueError(name+' failed')
  for key,base in [('inputs_sha256',ROOT),('artifacts_sha256',p.parent)]:
   for rel,value in d.get(key,{}).items():
    target=base/rel
    if not target.is_file() or sha(target)!=value:raise ValueError(name+' stale '+rel)
  used[name]={'path':str(p.relative_to(ROOT)),'sha256':sha(p),'outcome':d['outcome']};return p,d
 def command(name,argv):
  p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=60);(run/(name+'.stdout')).write_text(p.stdout);(run/(name+'.stderr')).write_text(p.stderr);commands.append({'name':name,'argv':argv,'exit_code':p.returncode})
  if p.returncode:raise ValueError(name+' failed; logs retained')
  return p.stdout
 try:
  candidates=ROOT/'config/technology/P02-candidates.json';pins=json.loads(candidates.read_text())
  pg,db=check_report('sql_mixed_local','evidence/P02/postgis-martin/*/report.json')
  pgamd,dbamd=check_report('sql_amd64_emulated','evidence/P02/postgis-martin-amd64/*/report.json')
  arm,armd=check_report('archive_routing_arm64','evidence/P02/fixture-probes/*/report.json','linux/arm64')
  amd,amdd=check_report('archive_routing_amd64_emulated','evidence/P02/fixture-probes/*/report.json','linux/amd64')
  _,go=check_report('go_runtime','evidence/P02/go-smoke/*/report.json')
  for key,dep in [('postgis_tile',pg),('postgis_amd64_tile',pgamd)]:command(key,['node','experiments/P02/decode-tile.mjs',str(dep.parent/'tile.mvt')])
  for key,dep in [('archive_arm64',arm),('archive_amd64',amd)]:command(key,['node','experiments/P02/decode-archive-tile.mjs',str(dep.parent/'tile.mvt')])
  command('browser_types',['npm','--prefix','experiments/P02','run','typecheck'])
  actual=json.loads(command('npm_installed',['npm','--prefix','experiments/P02','ls','--depth=0','--json']))
  for name,info in pins['npm'].items():
   if actual['dependencies'][name]['version']!=info['version']:raise ValueError('Installed dependency mismatch '+name)
  for d in (db,dbamd):
   if len(d['database_results']['topology'])!=8:raise ValueError('SQL topology count differs')
   if not all(x['actual']==x['expected'] for x in d['database_results']['topology']):raise ValueError('SQL independent topology mismatch')
  for d in (armd,amdd):
   if not d['archive']['tile_count'] or not d['graph_files_sha256']:raise ValueError('Graph/archive absent')
   if any(d['actual']['engine'][k]['http_status']!=200 for k in ['route','trace_attributes','sources_to_targets']):raise ValueError('Engine endpoint failed')
  if {(x['os'],x['arch'],x['outcome']) for x in go['cells']}!={('darwin','arm64','passed'),('linux','arm64','passed'),('linux','amd64','passed')}:raise ValueError('Go runtime cells incomplete')
  engine=json.loads(command('docker_server',['docker','version','--format','{{json .Server}}']))
  if engine['Os']!='linux' or engine['Arch']!='arm64':raise ValueError('Recorded native/emulation labels require the local arm64 engine')
  matrix={'scope':'Initial dependency resolution and local file/client interoperability, not final engine/editor capability lock, native amd64 capacity or production acceptance','images':pins['images'],'browser_dependencies':pins['npm'],'go':pins['go']['version'],'cells':[{'component':'PostGIS 18-3.6 + Martin SQL tiles','local':'PostGIS amd64 emulated, Martin arm64 native','linux_amd64':'both emulated; decoded SQL MVT passed','native_linux_amd64':'not_executed'},{'component':'Planetiler + Martin archive + Valhalla','local':'arm64 native graph/archive/build/endpoints and independent decoded layers passed','linux_amd64':'all amd64 emulated graph/archive/build/endpoints and decoded layers passed','native_linux_amd64':'not_executed'},{'component':'Go 1.27.2','local':'darwin/arm64 runtime and lossless JSON','linux_arm64':'native runtime and lossless JSON','linux_amd64':'emulated runtime and lossless JSON'},{'component':'MapLibre + Terra Draw + adapter','local':'pinned declarations compile together; vendor browser compatibility recorded separately','native_mobile':'not_executed','complete_editing_capability':'not_accepted_by_W01'}],'unsupported_or_deferred':['Native arm64 PostGIS image not in selected upstream matrix; local amd64 emulation used explicitly','Native production amd64 host and all performance/capacity acceptance remain later','OIDC, cache, search engine and deployment proxy choices must be pinned/tested before their owning implementation, not inferred from these engines','Holes/multipart composition, physical touch, routing identity and routing controls remain P02-W03/W04/W05/W08 gates'],'selected_runtime_reports':used,'commands':commands,'passed':True,'production_ready':False}
  (run/'dependency-matrix.json').write_text(json.dumps(matrix,indent=2)+'\n')
  inputs=[Path(__file__),candidates,ROOT/'scripts/implementation/run_amd64_sql_probe.py',ROOT/'experiments/P02/package.json',ROOT/'experiments/P02/package-lock.json',ROOT/'experiments/P02/editor-pair.ts',ROOT/'experiments/P02/tsconfig.json',ROOT/'experiments/P02/decode-tile.mjs',ROOT/'experiments/P02/decode-archive-tile.mjs']
  for record in used.values():inputs.append(ROOT/record['path'])
  for name in ('P02-T001','P02-W01'):
   target=ROOT/('evidence/P02/scenarios/'+name if name.startswith('P02-T') else 'evidence/P02/'+name);target.mkdir(parents=True,exist_ok=True)
   if (target/'manifest.json').exists():raise ValueError('Canonical evidence exists; preserve/version before refresh')
   payload={'schema_version':1,'id':name,'status':'passed','scope':'Initial dependency matrix locally verified with native arm64 and explicitly emulated amd64 interoperability; production-native and full capability gates remain open','command':['python3','scripts/implementation/verify_dependency_matrix.py'],'started_at_utc':start.isoformat(),'finished_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'inputs_sha256':{str(p.relative_to(ROOT)):sha(p) for p in inputs},'artifacts':[{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in run.iterdir() if p.is_file()],'limitations':matrix['unsupported_or_deferred']}
   issues=evidence_errors(ROOT,payload,payload['inputs_sha256'])
   if issues:raise ValueError(str(issues))
   (target/'manifest.json').write_text(json.dumps(payload,indent=2)+'\n')
   if name=='P02-T001':(target/'dependency-matrix.json').write_bytes((run/'dependency-matrix.json').read_bytes())
  outcome='passed_initial_dependency_compatibility'
 except Exception as exc:errors.append(type(exc).__name__+': '+str(exc));outcome='failed'
 report={'outcome':outcome,'errors':errors,'commands':commands,'selected_reports':used,'production_ready':False,'artifacts_sha256':{p.name:sha(p) for p in run.iterdir() if p.is_file()}};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'evidence':str(run.relative_to(ROOT)), 'outcome':outcome,'errors':errors},indent=2));return bool(errors)
if __name__=='__main__':raise SystemExit(main())
