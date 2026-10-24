#!/usr/bin/env python3
"""Record the English-only W04 slice and stop instruction; preserve proof history."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):
    temp=p.with_name(p.name+'.english-tmp');temp.write_text(json.dumps(d,indent=2)+'\n');os.replace(temp,p)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ['native','frozen','validation','baseline']: ap.add_argument('--'+name,required=True)
    args=ap.parse_args()
    reports={k:ROOT/getattr(args,k) for k in ['native','frozen','validation']}
    native,frozen,validation=[json.loads(reports[k].read_text()) for k in ['native','frozen','validation']]
    if native['status']!='passed' or len(native['cases_passed'])!=15 or not native['inputs_unchanged'] or not native['native_log_privacy_passed']: raise ValueError('native inventory/context/privacy incomplete')
    if not any(c['name']=='cleanup' and c['exit_code']==0 for c in native['commands']): raise ValueError('owned native fixture cleanup incomplete')
    if native['english_quality']['quality_status']!='passed' or native['english_quality']['full_acceptance']['status']!='blocked': raise ValueError('fixture targets or honest full acceptance gate differ')
    if frozen['status']!='passed' or not frozen['current_discovery_database_inputs_match'] or not frozen['shared_dependencies_preserved']: raise ValueError('shared-boundary regressions incomplete')
    if validation['status']!='passed': raise ValueError('English schema/evaluator checks failed')
    for k,v in frozen['reports'].items(): reports[k]=ROOT/v
    inputs=dict(native['inputs_sha256'])
    for p in [*sorted((ROOT/'scripts/searchquality').glob('*')),ROOT/'tests/testing/test_searchquality.py',ROOT/'scripts/discovery/frozen_regressions.py',ROOT/'docs/development/SEARCH-QUALITY.md']:
        if p.is_file(): inputs[str(p.relative_to(ROOT))]=sha(p)
    for n,h in inputs.items():
        if sha(ROOT/n)!=h: raise ValueError('source changed '+n)
    for n,h in frozen['frozen_source_sha256'].items():
        if n.startswith(('internal/discovery/','internal/searchindex/','internal/postal/','internal/ingestion/','internal/platform/database/','internal/platform/httpapi/')) and sha(ROOT/n)!=h: raise ValueError('current shared source differs '+n)
    stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');now=dt.datetime.now(dt.timezone.utc).isoformat()
    run=ROOT/'evidence/P11/quality-acceptance'/stamp;run.mkdir(parents=True)
    artifacts={}
    for k,p in reports.items():
        r=json.loads(p.read_text());artifacts[str(p.relative_to(ROOT))]=sha(p)
        if k=='ci' and not r['passed']: raise ValueError('CI failed')
        if k in ['lifecycle','hygiene'] and r['status']!='passed': raise ValueError(k+' failed')
        for n,h in r.get('inputs_sha256',{}).items():
            if sha(ROOT/n)!=h:
                # The native driver hashes the later recorder as ancillary
                # tooling but never executes it. Its pre-run bytes survive in
                # the exact CI source copy; current recorder bytes are separately
                # checked by the latest validation and this invocation.
                prior_tool=ROOT/frozen['source_directory']/n
                if k=='native' and n=='scripts/searchquality/record.py' and prior_tool.is_file() and sha(prior_tool)==h:
                    artifacts[str(prior_tool.relative_to(ROOT))]=h
                    continue
                raise ValueError('report input changed '+n)
            artifacts[n]=h
        for n,h in r.get('artifacts_sha256',{}).items():
            if Path(n).name=='.DS_Store': continue
            q=(p.parent/n).resolve()
            if sha(q)!=h: raise ValueError('report artifact changed '+str(q))
            artifacts[str(q.relative_to(ROOT))]=h
        if rel:=r.get('source_relocation'):
            p=ROOT/rel['original_report'];artifacts[str(p.relative_to(ROOT))]=sha(p)
    for n,h in native['retained_files_sha256'].items():
        p=ROOT/native['runtime_directory']/n
        if sha(p)!=h: raise ValueError('retained native file changed')
        artifacts[str(p.relative_to(ROOT))]=h
    # Retain the actual English source independently of later workspace edits.
    for n,h in inputs.items():
        src=ROOT/n;dest=run/'source'/n
        if dest.suffix=='.go': dest=dest.with_name(dest.name+'.snapshot')
        dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest)
        if sha(dest)!=h: raise ValueError('source copy differs')
        artifacts[str(dest.relative_to(ROOT))]=h
    failures=[]
    for p in sorted((ROOT/'evidence/P11/quality-runs').glob('*/report.json')):
        d=json.loads(p.read_text())
        if d['status']!='failed': continue
        failures.append(str(p.relative_to(ROOT)));artifacts[str(p.relative_to(ROOT))]=sha(p)
        for n,h in d['artifacts_sha256'].items():
            if Path(n).name=='.DS_Store':continue
            q=(p.parent/n).resolve()
            if sha(q)!=h:raise ValueError('first failure artifact changed')
            artifacts[str(q.relative_to(ROOT))]=h
    shared={n:(ROOT/n).read_bytes() for n in ['execution/STATE.json','execution/CHECKPOINT.json','docs/implementation-plan/PLAN-TRACKER.json']}
    state,cp,tracker=[json.loads(shared[n]) for n in shared]
    for n,raw in shared.items():
        p=run/'before'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);artifacts[str(p.relative_to(ROOT))]=sha(p)
    note='The English-only W04 run re-executes all twelve W02/W03 native/API inventories on an expanded owned fixture and adds three English inventories, native-versus-tuned HTTPS measurements, schema validation and independent metric-oracle regressions. English ranking is explicitly opt-in; nil retains native behavior. Current shared discovery/database inputs match the private-copy CI/lifecycle/packaging. Concurrent area/routing code remains certified only at that frozen composition; no current whole-workspace/browser or actual-source acceptance is asserted. Earlier canonical manifests, sources, passing artifacts and failures remain retained.'
    refresh={}
    for wid in ['P11-W02','P11-W03']:
        p=ROOT/'evidence/P11'/wid/'manifest.json';old=json.loads(p.read_text());backup=run/(wid+'-previous.json');shutil.copyfile(p,backup);artifacts[str(backup.relative_to(ROOT))]=sha(backup)
        drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in old['inputs_sha256'].items() if sha(ROOT/n)!=h}
        if set(drift)-set(native['inputs_sha256']): raise ValueError('unverified predecessor source drift '+str(set(drift)-set(native['inputs_sha256'])))
        for item in old['artifacts']:
            if sha(ROOT/item['path'])!=item['sha256']:raise ValueError('historical artifact changed '+item['path'])
        context=run/(wid+'-refresh.json');write(context,dict(changed_inputs=drift,reports={k:str(v.relative_to(ROOT)) for k,v in reports.items()},scope=note));artifacts[str(context.relative_to(ROOT))]=sha(context)
        old.update(finished_at_utc=now,inputs_sha256={**old['inputs_sha256'],**inputs},artifacts=old['artifacts']+[dict(path=str(q.relative_to(ROOT)),sha256=sha(q)) for q in [backup,context,*reports.values()]],limitations=old['limitations']+[note])
        if errors:=evidence_errors(ROOT,old,old['inputs_sha256']): raise ValueError('predecessor proof invalid '+str(errors))
        refresh[wid]=(p,old)
    scope='Verified inactive English P11-W04 engineering slice: frozen source-bound name/state/exact-address and bounded one-edit name ranking, 38 self-authored queries in two synthetic geographies, independent per-stratum metrics and native-versus-tuned real HTTPS observations. Non-English work is parked. Full reviewed >=1000-query actual-data quality/source/product/rendered acceptance remains open. Stop after this work item by direct user instruction.'
    proof=dict(schema_version=1,id='P11-W04',status='passed',scope=scope,command=[sys.executable,*sys.argv],started_at_utc=native['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=[note,'Fixture targets support engineering only. All judgments are agent-authored; zero independently judged acceptance queries are supplied. English ASCII source names are bounded to this tiny index; no production scale, actual India coverage, reviewed source rights, private search, rendered route selection, physical device or autocomplete acceptance. Further language work is parked. No immediate human action or source follow-up is requested. First failures: '+', '.join(failures)])
    if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError('W04 proof invalid '+str(errors))
    target=ROOT/'evidence/P11/P11-W04/manifest.json'
    if target.exists():raise ValueError('canonical W04 already exists; retain before explicit refresh')
    for n,raw in shared.items():
        if (ROOT/n).read_bytes()!=raw:raise ValueError('concurrent shared state changed before recording')
    for wid,(p,d) in refresh.items():write(p,d);state['work_packages'][wid]['input_sha256']=d['inputs_sha256']
    target.parent.mkdir(parents=True,exist_ok=True);write(target,proof)
    record=dict(status='verified',scope=scope,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
    state['work_packages']['P11-W04']=dict(id='P11-W04',status='in_progress',evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,maps_implementation=record,scope=scope)
    state['search_quality_evidence']={k:str(p.relative_to(ROOT)) for k,p in reports.items()};state['updated_at_utc']=now
    parked=dict(scope='English only; further non-English work parked',authority='Direct user instruction, 21 October 2026',stop_after_this_chat_work=True,full_acceptance='open: independent actual-source corpus and review')
    state['english_search_scope']=parked
    path='phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/HumanResponsibility/human-responsibility.md'
    if not any(h.get('path')==path for h in state['human_responsibilities']):state['human_responsibilities'].append(dict(unit_id='OG15',status='parked',path=path,checklist_path=str(Path(path).with_name('checklist.md')),resources_directory=str(Path(path).parent/'resources'),note='Future independent English corpus; no immediate human action requested.'))
    w=next(w for w in tracker['work_packages'] if w['id']=='P11-W04');w.update(status='in_progress',execution_note=scope,maps_implementation=record,scope_amendment=parked,last_validated_at_utc=now)
    tracker['confirmed_user_decisions']['english_search_scope']=parked
    cp.setdefault('parallel_maps_work',{})['P11-W04']=dict(unit_id='OG15',status='english_maps_slice_verified',evidence_path=str(target.relative_to(ROOT)),next_safe_action='Stop this chat after verified English W04; further language and subsequent implementation work need a new user request.',scope_amendment=parked)
    if cp.get('current_task_id')=='P11-W04':cp['next_safe_action']='Stop after English P11-W04 as requested. The inactive English maps slice is verified; full actual-data/review/source acceptance remains open. No next work package is automatically started by this chat.'
    cp['updated_at_utc']=now
    for n,d in zip(shared,[state,cp,tracker]):
        if (ROOT/n).read_bytes()!=shared[n]:raise ValueError('concurrent shared mutation; inspect partial recording')
        write(ROOT/n,d)
    write(run/'receipt.json',dict(status='passed',scope=scope,failures=failures,reports={k:str(p.relative_to(ROOT)) for k,p in reports.items()},full_work_package_status='in_progress',new_original_scenarios_passed=0))
    print(json.dumps(dict(status='passed',evidence=str(target.relative_to(ROOT)),receipt=str((run/'receipt.json').relative_to(ROOT))),indent=2))


if __name__=='__main__':main()
