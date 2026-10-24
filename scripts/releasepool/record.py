#!/usr/bin/env python3
"""Compose W03 bounded proof; preserve older bytes and full original scenario states."""
from pathlib import Path
import argparse,datetime as dt,difflib,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def success(d):return not d.get('errors') and (d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_'))
NOTE='Verified P13-W03 unmounted engineering coordinator and standalone public client: complete warmed graph/tile/search adapter sets, immutable bounded request chains, explicit old-client window and drain/retirement, current admitted-set/review-generation checks, bounded public response projection, release-aware conditionals and explicit reload/upgrade errors. Actual pinned G1/G2 native engines pass across a switch; 20 rendered five-project root/subpath checks use synthetic style/GeoJSON/search/route adapters. Durable registry/restart and current required regressions pass. Full native tile/search/source adapter integration, product mounting/identity, distributed retention/restart reconstruction, original scenarios, real source/India/operator/physical-device and production acceptance remain open.'
NEXT='Continue P13-W04 / OG07 section/path rebinding and graph-upgrade review queues using exact P13-W01/P10-W06/P10-W07 maps prerequisites. Read owner contracts, common pitfalls and prerequisite observations first. P13-W02 remains blocked by P04-W06/source admission. Keep identity/session and further language/source/corpus follow-up deferred. Actual native cross-service integration, source/operator/device/full original/production gates remain open. No next package is started.'

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for n in ['baseline','registry','native','root','subpath','regressions','visual','guard']:ap.add_argument('--'+n,type=Path,required=True)
 ap.add_argument('--retained-incomplete-ci',action='append',type=Path,default=[])
 a=ap.parse_args();base=a.baseline.resolve();now=dt.datetime.now(dt.timezone.utc).isoformat();out=ROOT/'evidence/P13/pool-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
 inputs={};artifacts={};reports={}
 def accept(p):
  p=p.resolve();rel=str(p.relative_to(ROOT))
  if rel in reports:return reports[rel]
  d=json.loads(p.read_text())
  if not success(d):raise ValueError('Unpassed report '+rel)
  reports[rel]=d;artifacts[rel]=sha(p)
  for n,h in d.get('inputs_sha256',{}).items():
   if sha(ROOT/n)!=h:raise ValueError('Input drift '+rel+' '+n)
   if n in inputs and inputs[n]!=h:raise ValueError('Input skew '+n)
   inputs[n]=h
  for n,h in d.get('artifacts_sha256',{}).items():
   q=(p.parent/n).resolve();q.relative_to(ROOT)
   if sha(q)!=h:raise ValueError('Artifact drift '+str(q))
   artifacts[str(q.relative_to(ROOT))]=h
  for rel in d.get('reports',{}).values():accept(ROOT/rel)
  return d
 registry=accept(a.registry);native=accept(a.native);root=accept(a.root);sub=accept(a.subpath);reg=accept(a.regressions);visual=accept(a.visual);guard=accept(a.guard)
 if len(registry.get('integration_cases_passed',[]))!=16 or not registry.get('lookup_native_passed') or not registry.get('restart_recovery_passed'):raise ValueError('Incomplete registry/restart inventory')
 if not native.get('native_graph_chains_passed') or not native.get('preexisting_containers_preserved'):raise ValueError('Native graph chains/preservation missing')
 for d,basepath in [(root,'/'),(sub,'/maps-service/')]:
  if d['selection']['kind']!='full_pool_inventory' or d['selection']['base']!=basepath or d['stats']['expected']!=10 or any(d['stats'].get(k) for k in ['unexpected','skipped','flaky']) or d['raw_ingress_credential_check']['public_credentials']!=0:raise ValueError('Browser inventory incomplete')
 for x in visual['images']:
  if sha(ROOT/x['path'])!=x['sha256']:raise ValueError('Visual drift')
  artifacts[x['path']]=x['sha256']
 required={'database','jobs','metadata','catalogue','permissions','controls','foundation','lifecycle','ci','packaging'}
 if set(reg['reports'])!=required:raise ValueError('Incomplete regression inventory')
 foundation=reports[reg['reports']['foundation']]
 if foundation['stats']['expected']!=70 or any(foundation['stats'].get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('Incomplete foundation browser gate')
 # Report-specific native binaries and retained real graph bytes remain hash-bound.
 for report in [registry,native]:
  runtime=ROOT/report['runtime_directory'];binaries=report['binary_sha256']
  if isinstance(binaries,str):binaries={'pools.test':binaries}
  for n,h in binaries.items():
   if sha(runtime/n)!=h:raise ValueError('Binary drift '+n)
   artifacts[str((runtime/n).relative_to(ROOT))]=h
 graphs=ROOT/native['graph_runtime_directory']
 for n,h in native['native_graph_files_sha256'].items():
  if sha(graphs/n)!=h:raise ValueError('Retained native graph drift')
  artifacts[str((graphs/n).relative_to(ROOT))]=h
 baseline=json.loads((base/'report.json').read_text());old=json.loads((base/'inputs/execution/STATE.json').read_text());oldcp=json.loads((base/'inputs/execution/CHECKPOINT.json').read_text())
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
 if state['scenarios']!=old['scenarios'] or cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('Original scenario/resource changed')
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/n)!=baseline['inputs_sha256'][n]:raise ValueError('Original source changed')
  inputs[n]=sha(ROOT/n)
 # Complete compilation closure: the baseline already binds unchanged Go source
 # used by older graph/access dependencies. Current CI independently binds all
 # current internal source, including the new coordinator and native test helpers.
 # The report snapshots bind changed/new package bytes at their actual execution.
 compile_inputs={n:h for n,h in inputs.items() if n.startswith(('internal/','cmd/')) and n.endswith(('.go','.sql'))}
 closure={}
 actual_snapshot_inputs={**native['inputs_sha256'],**root['inputs_sha256'],**sub['inputs_sha256'],**registry['inputs_sha256']}
 for n,h in compile_inputs.items():
  if n in actual_snapshot_inputs:
   if actual_snapshot_inputs[n]!=h:raise ValueError('Snapshot skew '+n)
   continue
  if baseline['inputs_sha256'].get(n)!=h:raise ValueError('Missing unchanged baseline compilation dependency '+n)
  closure[n]=h
 receipt=out/'compile-closure.json';write(receipt,dict(status='passed',scope='Unchanged prerequisite compilation dependencies match the pre-edit baseline and current CI; changed/new package bytes match actual per-run source snapshots. Supplements manual runner input lists without claiming a new native invocation.',baseline=str(base.relative_to(ROOT)),unchanged_source_sha256=closure,reports=[str(p.resolve().relative_to(ROOT)) for p in [a.registry,a.native,a.root,a.subpath]],current_ci=reg['reports']['ci']));artifacts[str(receipt.relative_to(ROOT))]=sha(receipt)
 # No main web source changed. Earlier 850 feature checks retain historical scope;
 # current foundation checks and standalone 20 checks are separate fresh evidence.
 prior=json.loads((ROOT/'evidence/P12/P12-W05/manifest.json').read_text())
 shared_guard={'scripts/dev/repository_guard.py','tests/foundation/test_repository_guard.py'}
 if any(sha(ROOT/n)!=h for n,h in prior['inputs_sha256'].items() if n not in shared_guard):raise ValueError('Historical product/browser input changed')
 receipt=out/'product-browser-preservation.json';write(receipt,dict(status='passed',inputs_sha256={n:h for n,h in prior['inputs_sha256'].items() if n not in shared_guard},scope='P12-W05 product/browser input closure unchanged. Shared guard scheduling and dynamic-import test registration have independent current parity, nested CI and packaging verification, with exact historical diffs preserved. Its 850 non-foundation checks retain historical scope; 70 foundation and 20 standalone pool-client checks are current and separately counted.',production_ready=False));artifacts[str(receipt.relative_to(ROOT))]=sha(receipt)
 changed={'internal/releases/native_integration_test.go','scripts/dev/repository_guard.py','tests/foundation/test_repository_guard.py'}
 def previous(n):return base/'inputs'/(n+'.snapshot' if n.endswith('.go') else n)
 for n in changed:
  if sha(previous(n))!=baseline['inputs_sha256'][n]:raise ValueError('Wrong baseline '+n)
  diff=out/(Path(n).name+'.diff');diff.write_text(''.join(difflib.unified_diff(previous(n).read_text().splitlines(True),(ROOT/n).read_text().splitlines(True),fromfile=n+' previous',tofile=n+' current')));artifacts[str(diff.relative_to(ROOT))]=sha(diff)
 context='P13-W03 adds only an unmounted public pool coordinator/standalone client and admitted-set lookup. The existing release-native inventory adds a final seeded lookup subtest; two new lookup source files join its current input closure. The source guard moves the same four bounded workers from threads to POSIX processes, retaining its serial scanner, complete candidate set, signatures, path/size rules and deterministic finding order; dynamic test-module registration supports fork workers. Independent parity and complete nested CI deadlines are verified. Existing release behavior, SQL, product routes/UI, source/scenario/resource state remain preserved. Current actual database/restart, native graph chains, CI, 20 standalone/70 foundation browser checks and required regressions verify this continuation. Full original/native cross-service/source/India/identity/operator/device/production acceptance remains open.'
 pending=[]
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not row.get('evidence_path') or not(row.get('status') in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified'):continue
   path=ROOT/row['evidence_path'];m=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h}
   if set(drift)-changed:raise ValueError('Unverified predecessor drift '+wid+' '+str(set(drift)-changed))
   if not drift:continue
   added={n:sha(ROOT/n) for n in ['internal/releases/lookup.go','internal/releases/lookup_native_integration_test.go']} if 'internal/releases/native_integration_test.go' in m['inputs_sha256'] else {}
   kept=[]
   for artifact in m['artifacts']:
    n=artifact['path']
    if sha(ROOT/n)!=artifact['sha256']:
     if n not in changed or sha(previous(n))!=artifact['sha256']:raise ValueError('Historical bytes drift '+wid+' '+n)
     artifact=dict(path=str(previous(n).relative_to(ROOT)),sha256=artifact['sha256'])
    kept.append(artifact)
   backup=out/'previous-proofs'/group/wid/'manifest.json';backup.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,backup)
   receipt=out/(wid+'-continuation.json');write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),changed_inputs=drift,added_lookup_closure=added,scope=context,reports=list(reports)))
   m={**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**added},'artifacts':[*kept,*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in [backup,receipt]]],'limitations':[*m['limitations'],context]};pending.append((row,path,m))
 for folder in ['scripts/releasepool','internal/releasepool','examples/release-pinned-client','tests/e2e/releasepool']:
  for p in (ROOT/folder).rglob('*'):
   if p.is_file() and '__pycache__' not in p.parts:inputs[str(p.relative_to(ROOT))]=sha(p)
 for n in ['docs/development/RELEASE-POOLS.md','tests/e2e/releasepool.config.ts']:inputs[n]=sha(ROOT/n)
 for n,h in inputs.items():
  if n.startswith(('internal/releasepool/','internal/releases/','examples/release-pinned-client/','scripts/releasepool/','tests/e2e/releasepool')):
   p=out/'source'/(n+'.snapshot');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/n).read_bytes());artifacts[str(p.relative_to(ROOT))]=h
 for p in base.rglob('*'):
  if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
 # Preserve failed child and nested CI/lifecycle diagnostics without treating
 # historical input hashes as current proof. Resolve only existing evidence paths.
 history_seen=set()
 def history(path,depth=0):
  path=path.resolve()
  if path in history_seen or depth>4:return
  path.relative_to(ROOT/'evidence');history_seen.add(path)
  if path.is_dir():folder=path
  else:folder=path.parent
  for q in folder.rglob('*'):
   if q.is_file() and q.name!='.DS_Store':artifacts[str(q.relative_to(ROOT))]=sha(q)
  report=folder/'report.json'
  if report.exists():
   d=json.loads(report.read_text())
   for n in d.get('reports',{}).values():
    q=ROOT/n
    if q.exists() and not success(json.loads(q.read_text())):history(q,depth+1)
  for q in folder.glob('*.stdout'):
   try:d=json.loads(q.read_text())
   except (ValueError,UnicodeError):continue
   if isinstance(d,dict) and isinstance(d.get('evidence'),str):
    p=ROOT/d['evidence'];p=p if p.is_dir() else p.parent
    if p.is_dir() and not success(d):history(p,depth+1)
 for p in a.retained_incomplete_ci:
  p=p.resolve();p.relative_to(ROOT/'evidence/P03/ci-runs')
  if (p/'report.json').exists():raise ValueError('Expected incomplete retained CI directory')
  history(p)
 # Preserve every attempt as historical bytes, without refreshing its old inputs.
 for folder in ['pool-unit','pool-registry-native','pool-native','pool-browser','pool-regressions','pool-guard-diagnostic','pool-guard-optimization']:
  for p in (ROOT/'evidence/P13'/folder).glob('*/report.json'):
   d=json.loads(p.read_text());artifacts[str(p.relative_to(ROOT))]=sha(p)
   if not success(d):history(p)
   for n,h in d.get('artifacts_sha256',{}).items():
    q=(p.parent/n).resolve();q.relative_to(ROOT)
    if sha(q)!=h:raise ValueError('Retained artifact drift '+str(q))
    artifacts[str(q.relative_to(ROOT))]=h
   for q in p.parent.rglob('*'):
    if q.is_file() and q.name!='.DS_Store':artifacts[str(q.relative_to(ROOT))]=sha(q)
 limits=[context,'Native G1/G2 fixtures are tiny self-authored OSM. Registry descriptors and tile/search adapters in coordinator tests are synthetic. Complete native tile/asset/Nominatim adapters, semantic artifact admission, real source rights and India coverage are not established.','Coordinator retention is process-local; distributed reference tracking, restart reconstruction, full retention/GC, durable pool supervision/deployment and rated capacity remain open. Trusted host adapters must honor cancellation, preserve immutable component identity, release set-owned resource leases and perform their own input budgets.','The public coordinator and standalone client remain unmounted by default services. Product identity/publisher sessions, main map-client integration and private current-authority projection/cache acceptance remain deferred. Pins never confer private authority.','All original OG07 scenarios remain open. Browser controls use a synthetic publisher/clock fixture; mobile projects are emulated. No national build, paid provisioning, actual serving release switch, physical-device or production acceptance is claimed. Sources, uploads, prior proof, scenario outcomes and active resources/releases remain preserved. No whole-unit lessons is due.']
 manifest=dict(schema_version=1,id='P13-W03',status='passed',scope=NOTE,command=[sys.executable,'scripts/releasepool/record.py',*sys.argv[1:]],started_at_utc=min(registry['started_at_utc'],native['started_at_utc']),finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limits)
 if issues:=evidence_errors(ROOT,manifest,inputs):raise ValueError(str(issues))
 for row,path,m in pending:write(path,m);row['input_sha256']=m['inputs_sha256']
 target=ROOT/'evidence/P13/P13-W03/manifest.json';write(target,manifest);maps=dict(status='verified',scope=NOTE,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P13-W03']=dict(id='P13-W03',status='in_progress',scope=NOTE,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,maps_implementation=maps)
 next(x for x in tracker['work_packages'] if x['id']=='P13-W03').update(status='in_progress',execution_note=NOTE,maps_implementation=maps,last_validated_at_utc=now)
 paths=dict(manifest=str(target.relative_to(ROOT)),registry=str(a.registry.resolve().relative_to(ROOT)),native=str(a.native.resolve().relative_to(ROOT)),root=str(a.root.resolve().relative_to(ROOT)),subpath=str(a.subpath.resolve().relative_to(ROOT)),regressions=str(a.regressions.resolve().relative_to(ROOT)),visual=str(a.visual.resolve().relative_to(ROOT)))
 state.update(active_unit_id='OG07',current_work_package_id='P13-W03',updated_at_utc=now,release_pool_evidence=paths);cp.update(current_task_id='P13-W03',updated_at_utc=now,next_safe_action=NEXT,release_pool_evidence=paths)
 write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker)
 write(out/'receipt.json',dict(status='passed',manifest=str(target.relative_to(ROOT)),refreshed_predecessor_proofs=len(pending),reports=list(reports),scope=NOTE));print(json.dumps(dict(status='passed',receipt=str((out/'receipt.json').relative_to(ROOT)),refreshed=len(pending)),indent=2))
if __name__=='__main__':
 try:main()
 except Exception as e:
  out=ROOT/'evidence/P13/pool-record-preflight'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');write(out/'report.json',dict(status='failed',error=type(e).__name__+': '+str(e),command=[sys.executable,*sys.argv]));raise
