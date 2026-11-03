#!/usr/bin/env python3
"""Audit complete P13-T011 nominal public-load resource-isolation acceptance.

Does not run a workload, alter data, waive failures or grant production rating.
"""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,math,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'scripts/testing'),str(ROOT/'scripts/implementation')]
from audit_prerequisites import ObservedFiles


def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--parent',type=Path,required=True);ap.add_argument('--policy',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();out=a.output.resolve();out.relative_to(ROOT/'evidence');out.mkdir(parents=True,exist_ok=False);start=time.monotonic();files=ObservedFiles(ROOT);inputs={};artifacts={};report=dict(status='failed',errors=[],operation='rated_public_isolation_review',stage='verify',run_id=out.name,started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),production_ready=False,capacity_rated=False)
 def name(p):return str(p.resolve().relative_to(ROOT))
 def input_file(p):n=name(p);inputs[n]=files.sha(n);return n
 def closure(p):
  p=p.resolve();n=input_file(p);d=json.loads(p.read_text());assert d['status']=='passed' and not d['errors'],('nonpassing_parent_or_child',n)
  for path,h in d['inputs_sha256'].items():assert files.sha(path)==h,('input_drift',path);inputs[path]=h
  for path,h in d['artifacts_sha256'].items():
   q=p.parent/path;n=name(q);assert files.sha(n)==h,('artifact_drift',n);artifacts[n]=h
  artifacts[name(p)]=files.sha(name(p));return d
 try:
  policy_path=a.policy.resolve();input_file(policy_path);policy=json.loads(policy_path.read_text());assert policy['logical_tile_rps']==200 and policy['route_rps']==5 and policy['baseline_seconds']==1800 and policy['serving_application_database_cpus']==4 and policy['max_p95_increase_fraction']==.2
  assert policy['serving_database_connections']==8
  assert policy['maximum_in_flight']==512 and policy['request_timeout_seconds']==2
  assert policy['serving_admission']=={'max_executing_release_leases':32,'max_release_waiters':32,'release_wait_ms':250,'max_executing_native_routes':1,'max_native_route_waiters':4,'native_route_wait_ms':500,'max_initial_transactions':2,'max_initial_pending':256,'initial_wait_ms':1000}
  assert policy['cpu_placement']=={'serving':'0,1,2,3','graph_and_tiles':'4','candidate':'5','generator':'6'} and policy['minimum_fixture_host_cpus']==7
  assert policy['absolute_p95_ms']=={'map':25,'route':300} and policy['absolute_p99_ms']=={'map':75,'route':800}
  parent_path=a.parent.resolve();parent=closure(parent_path);assert parent['serving_load_budget']['application_database_cpus']==4 and parent['serving_load_budget']['db_connections']==8;assert parent['selection']['browser_executions']==0 and parent['selection']['workload']=='adopted_nominal_public_load_isolation';child_path=ROOT/parent['candidate_build_isolation']['report'];child=closure(child_path);assert child['nominal_policy']==policy and child['capacity_scope']=='prescribed_adopted_public_load_isolation_only'
  assert child['active_release_unchanged'] and child['actual_scratch_exhaustion'] and child['candidate_never_activated'];assert child['preexisting_preserved'] and child['successful_owned_runtime_removed'];assert len(child['user_tables_before'])==55 and child['user_tables_before']==child['user_tables_after']
  ready=[json.loads(line) for line in (parent_path.parent/'native-composition.stdout').read_text().splitlines() if line.startswith('{') and '"msg":"public_startup_ready"' in line];assert len(ready)>=4 and all(row['database_pool_connections']==row['database_pool_minimum']==row['database_pool_maximum']==8 for row in ready)
  logged=parent['fixture_ingress_recording'];assert logged['error_kind']=='none';logged=logged['observations'];assert logged['received']==logged['accepted']==logged['written'] and logged['received']>=412050 and logged['write_failures']==0 and logged['capacity']==4096
  settings={row.split('|')[0]:row.split('|')[1:] for row in (child_path.parent/'after-baseline-serving-settings.stdout').read_text().splitlines()};assert settings['wal_buffers']==['2048','8kB'] and settings['shared_buffers']==['8192','8kB'];assert all(settings[k][0]=='on' for k in ['fsync','full_page_writes','synchronous_commit','track_io_timing','track_wal_io_timing'])
  storage=parent['native_graph_storage'];assert storage['kind']=='owned_linux_volume_readonly_consumers' and storage['full_live_verification_unchanged'] and storage['total_bytes']<=16<<20
  copied=storage['files_sha256'];assert copied and len(copied)<=256
  for relative,digest in copied.items():assert files.sha(storage['source']+'/'+relative)==digest
  assert (parent_path.parent/'seed-linux-graph.stdout').read_text().splitlines()==[relative+': OK' for relative in copied]
  assert parent['preexisting_containers_preserved'] and not parent['errors'];assert all(c.get('exit_code',0)==0 for c in parent['commands'])
  assert child['load_generator']==policy['load_generator'];assert child['load_generator']['binary_sha256']=='3a988781edde7f1c76751f771cf402e0866fb4a81fbcd0852a2ce2f5bd2ccd37' and child['load_generator']['measurement_origin']=='http://127.0.0.1:8781'
  assert len(child['load_generator_resources'])==5
  storage_io=child['generator_storage'];assert storage_io['status']=='verified_exported_removed' and len(storage_io['exports'])==5
  assert storage_io['seed_hashes']['/data/node']==child['load_generator']['binary_sha256']
  for tool in ['mixed-public-load.mjs','open-arrival.mjs']:assert storage_io['seed_hashes']['/data/runner/'+tool]==files.sha('scripts/performance/'+tool)
  assert {row['stage'] for row in storage_io['exports']}=={'readiness','baseline','healthy','exhausted','recovery'}
  for resource in child['load_generator_resources']:
   cfg=resource['host_config'];assert cfg['NanoCpus']==1_000_000_000 and cfg['CpusetCpus']=='6' and cfg['Memory']==cfg['MemorySwap']==256<<20 and cfg['PidsLimit']==64 and cfg['NetworkMode'] in ['container:'+child['serving_container_id'],'container:'+next(c['argv'][c['argv'].index('--name')+1] for c in parent['commands'] if c['name']=='start-search')]
   assert resource['state']['ExitCode']==0 and not resource['state']['OOMKilled']
   assert any(m['Type']=='volume' and m['Source']==storage_io['volume'] and m['Target']=='/data' for m in cfg['Mounts'])
   assert all(m.get('ReadOnly') for m in cfg['Mounts'] if m['Type']=='bind')
  stages={s['stage']:s for s in child['observations']};assert set(stages)=={'readiness','baseline','healthy','exhausted','recovery'}
  expected_seconds=dict(readiness=30,baseline=1800,healthy=60,exhausted=60,recovery=60);counts={};latencies={};actors={};tile_addresses={tuple(t['xyz']):t['sha256'] for t in child['logical_tile_corpus']};assert len(tile_addresses)==29
  def rank(a,p):return sorted(a)[math.ceil(len(a)*p)-1]
  for stage in stages:counts[stage]={'map':0,'route':0};latencies[stage]={'map':[],'route':[]};actors[stage]=set()
  combined=child_path.parent/'responses.jsonl'
  with combined.open('rb')as raw:
   for segment in storage_io['exports']:
    assert raw.tell()==segment['offset'];remaining=segment['bytes'];hasher=hashlib.sha256()
    while remaining:
     chunk=raw.read(min(1<<20,remaining));assert chunk;hasher.update(chunk);remaining-=len(chunk)
    assert hasher.hexdigest()==segment['sha256']
   assert raw.read(1)==b''
  with (child_path.parent/'responses.jsonl').open() as stream:
   for line in stream:
    row=json.loads(line);stage=row['stage'];kind=row['kind'];assert stage in stages and kind in ['map','route'];assert row['correct'] and row['error_kind']=='none' and row['status']==200 and row['release']==child['active_release'];assert row['request_id'] and 0<=row['logical_actor']<25 and row['dispatch_lag_ms']<=250
    assert row['offered_elapsed_ms']>=row['elapsed_ms']>=0
    if kind=='map':assert row['body_sha256']==tile_addresses[tuple(row['tile_xyz'])]
    counts[stage][kind]+=1;latencies[stage][kind].append(row['offered_elapsed_ms']);actors[stage].add(row['logical_actor'])
  summaries={}
  for stage,seconds in expected_seconds.items():
   summary=stages[stage];assert summary['elapsed_seconds']>=seconds and summary['max_in_flight']<=512 and summary['unsent']==0
   assert counts[stage]=={'map':seconds*200,'route':seconds*5};assert summary['offered']==summary['completed']==seconds*205 and len(actors[stage])==25
   p95={k:rank(v,.95) for k,v in latencies[stage].items()};p99={k:rank(v,.99) for k,v in latencies[stage].items()};assert p95==summary['p95_ms'] and p99==summary['p99_ms']
   assert all(p95[k]<=policy['absolute_p95_ms'][k] and p99[k]<=policy['absolute_p99_ms'][k] for k in p95)
   if stage in ['healthy','exhausted']:assert all(p95[k]<=stages['baseline']['p95_ms'][k]*1.2 for k in p95)
   summaries[stage]=dict(counts=counts[stage],p95_ms=p95,p99_ms=p99,offered=summary['offered'],completed=summary['completed'],unsent=0,logical_actors=25)
  for stage,resource in child['builder_resources'].items():
   cfg=resource['host_config'];assert cfg['CpusetCpus']=='5';assert cfg['Memory']==768<<20 and cfg['MemorySwap']==768<<20 and cfg['NanoCpus']==1_000_000_000 and cfg['PidsLimit']==128;assert resource['memory_peak_bytes']<=768<<20
  assert any(r['stage']=='after-baseline' and r['host_config']['NanoCpus']==4_000_000_000 and r['host_config']['Memory']==2<<30 and r['host_config']['CpusetCpus']=='0,1,2,3' for r in child['serving_resources'])
  serving=next(r for r in child['serving_resources'] if r['stage']=='after-baseline')['host_config']
  assert any(m['Type']=='volume' and m['Source']==storage['volume'] and m['Target']=='/graphs/g4' and m['ReadOnly'] for m in serving['Mounts'])
  assert parent['cpu_placement']['host_available_cpus']>=7 and parent['cpu_placement']['fixture']==policy['cpu_placement']
  for role in ['graph','martin']:
   command=next(c for c in parent['commands'] if c['name']=='start-'+role);name=command['argv'][command['argv'].index('--name')+1];cfg=json.loads((parent_path.parent/('resources-'+name+'.stdout')).read_text());assert cfg['CpusetCpus']=='4' and cfg['NanoCpus']==1_000_000_000
   if role=='graph':assert any(m['Type']=='volume' and m['Source']==storage['volume'] and m['Target']=='/data' and m['ReadOnly'] for m in cfg['Mounts'])
  assert child['exhausted_first']['status']==child['exhausted_retry']['status']=='rejected' and child['candidate_success']['result']['status']=='built'
  retry=[json.loads(l) for l in (child_path.parent/'native/exhausted-retry.log').read_text().splitlines()];assert not any(r.get('stage')=='native_execution' for r in retry);assert (child_path.parent/'native/exhausted-exits.txt').read_text().strip()=='1 1'
  assert any(len(l.split())>=4 and l.split()[3]=='0' for l in (child_path.parent/'native/exhausted-disk.txt').read_text().splitlines()[1:])
  input_file(Path(__file__));input_file(ROOT/'scripts/testing/audit_prerequisites.py');input_file(ROOT/'scripts/implementation/review_maps_core.py');assert not files.stable_errors()
  report.update(status='passed',original='P13-T011',parent=name(parent_path),child=name(child_path),summaries=summaries,total_requests=sum(s['offered'] for s in summaries.values()),original_assertions={'preconditions:0':'Actual heavy connected native candidate has1CPU/768MiB/128PID/256MiBscratch quotas; servingapp/database4CPU/2GiB and graph1CPU are distinct owned containers/pools.','steps:0':'1800second baseline at200actualMVT+5native routes/s plus healthy/exhaustion/recovery at same prescribed rate,25logicalactors,alloffered/completed responses retained; actual16MiBtmpfs reaches0freebytes.','expected:0':'Native successfulcandidate and visibly refusedscratch-exhaustedcandidate; activerelease unchanged and all55user-table hashes identical.','expected:1':'Both loadedwindows meet<=20percentrelativep95 and immutable25/75ms/route300/800ms absolutep95/p99; everyresponsecorrect,no dropped/late/unsentwork. Explicitretryexit1,no native restart or automaticretry; exact ownedcleanup retains allfirstfailures.'},scope='Complete original local P13-T011 prescribed public-load resource isolation only. Synthetic native fixtures are allowed by its original precondition; no actual source admission/full mixedJava workload/8hsoak/fundedHA/4CPUdeployment or global production capacity rating.')
 except Exception as e:report['errors'].append(str(e) if isinstance(e,(AssertionError,ValueError)) else type(e).__name__)
 report.update(finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),elapsed_seconds=time.monotonic()-start,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in artifacts.items()],error_kind='none' if report['status']=='passed' else 'original_isolation_unverified');(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],report=name(out/'report.json'),errors=report['errors'])),flush=True);return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())
