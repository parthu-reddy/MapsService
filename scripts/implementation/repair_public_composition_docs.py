#!/usr/bin/env python3
"""Relocate the source review without changing runtime proof or acceptance scope."""
from pathlib import Path
import argparse,copy,datetime as dt,difflib,json,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/testing'))
from audit_prerequisites import ObservedFiles
sys.path.insert(0,str(ROOT/'scripts/implementation'))
from review_maps_core import audit_manifest,record_errors,supported
from fixture_diagnostics import stage_event
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run

UNIT='phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/'
OLD=UNIT+'source-admission-research-2026-10-26.md'
NEW=UNIT+'HumanResponsibility/source-admission-research-2026-10-26.md'
NAMES=[OLD,UNIT+'implementation.md',UNIT+'HumanResponsibility/checklist.md',UNIT+'HumanResponsibility/human-responsibility.md','docs/development/COMMON-PITFALLS.md']
SCOPE='Documentation-only source-review relocation into the existing HumanResponsibility folder. Preserve original source/manifest bytes and all native/browser outcomes; no new runtime, source admission, national/India or production acceptance. Hash every unique file in the complete proof closure and recheck observed versions after audit.'

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--baseline',type=Path,required=True)
    ap.add_argument('--record',type=Path,required=True)
    a=ap.parse_args();initial=json.loads((a.baseline/'baseline.json').read_text());record=json.loads(a.record.read_text())
    stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out=ROOT/'evidence/P13/public-composition-doc-repair'/stamp;out.mkdir(parents=True)
    files=ObservedFiles(ROOT);clock=time.monotonic();errors=[];commands=[];proofs={};review={};originals={};mutations={}
    state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text())
    original_state=copy.deepcopy(state);original_cp=copy.deepcopy(cp)
    tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
    def rel(p):return str(p.resolve().relative_to(ROOT))
    def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
    def emit(stage,event,**kw):
        if stage_event(out,stamp,stage,event,operation='public_composition_doc_repair',**kw):raise ValueError('diagnostic_sink_failed')
    def save_original(p,folder):
        raw=p.read_bytes();snap=out/folder/(rel(p)+'.snapshot');snap.parent.mkdir(parents=True,exist_ok=True);snap.write_bytes(raw);return snap
    def mutate(p,raw):
        originals.setdefault(p,p.read_bytes() if p.exists() else None)
        if raw is None:p.unlink()
        else:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
        mutations[p]=raw
    def call(stage,argv):
        emit(stage,'started');at=time.monotonic();p=owned_run(argv,cwd=ROOT,timeout=240,grace=30)
        (out/(stage+'.stdout')).write_text(p.stdout);(out/(stage+'.stderr')).write_text(p.stderr)
        commands.append(dict(stage=stage,argv=argv,exit_code=p.returncode,elapsed_seconds=time.monotonic()-at));emit(stage,'completed',exit_code=p.returncode)
        if p.returncode:errors.append(stage+'_failed')
    try:
        if record['status']!='passed' or not(ROOT/OLD).is_file() or (ROOT/NEW).exists():raise ValueError('relocation_precondition')
        saved={name:save_original(ROOT/name,'sources') for name in NAMES}
        old_proofs={}
        for group in ['work_packages','scenarios']:
            for row in state[group].values():
                if supported(row):old_proofs[row['evidence_path']]=save_original(ROOT/row['evidence_path'],'proofs')
        for name in ['execution/STATE.json','execution/CHECKPOINT.json']:save_original(ROOT/name,'sources')
        (out/'repair.py.snapshot').write_bytes(Path(__file__).read_bytes())
        raw=(ROOT/OLD).read_text().replace('](../../../evidence/','](../../../../evidence/')
        mutate(ROOT/NEW,raw.encode());mutate(ROOT/OLD,None)
        for name in NAMES[1:]:
            text=(ROOT/name).read_text()
            if name==UNIT+'implementation.md':text=text.replace('See source-admission-research-2026-10-26.md','See HumanResponsibility/source-admission-research-2026-10-26.md')
            if '/HumanResponsibility/' in name:text=text.replace('../source-admission-research-2026-10-26.md','source-admission-research-2026-10-26.md')
            if name=='docs/development/COMMON-PITFALLS.md':
                marker='## CP-007: Refresh tracking and coverage in order\n'
                note='\n**Public-composition documentation recurrence, 26 October 2026:** all 150 canonical closures and execution/contracts/doctor passed, but the plan guard refused an extra source-research Markdown file in OG02\'s reserved unit root. Retain `evidence/P13/public-composition-final/20261026T005056.681405Z/report.json`. Move the note into the existing HumanResponsibility folder, update literal references and preserve the exact old document/manifest bytes before metadata-only repair. The guard is unchanged; runtime/browser/pilot results are reused at their unchanged scope.\n'
                if marker not in text:raise ValueError('pitfall_owner_heading_missing')
                text=text.replace(marker,marker+note)
            mutate(ROOT/name,text.encode())
        for name,snapshot in saved.items():
            target=NEW if name==OLD else name
            before=files.sha(rel(snapshot));after=files.sha(target)
            diff=out/'diffs'/(name+'.diff');diff.parent.mkdir(parents=True,exist_ok=True)
            diff.write_text(''.join(difflib.unified_diff(snapshot.read_text().splitlines(True),(ROOT/target).read_text().splitlines(True),fromfile=name,tofile=target)))
            review[name]=dict(before=before,after=after,target=target,snapshot=rel(snapshot),diff=rel(diff))
        pending=[]
        for group in ['work_packages','scenarios']:
            for wid,row in state[group].items():
                if not supported(row):continue
                m=json.loads((ROOT/row['evidence_path']).read_text());delta={}
                for name,want in list(m['inputs_sha256'].items()):
                    if name in review:
                        change=review[name]
                        if want!=change['before']:raise ValueError('unexpected_previous_source '+name)
                        if name!=change['target']:del m['inputs_sha256'][name]
                        m['inputs_sha256'][change['target']]=change['after'];delta[name]=change
                moved=[]
                for entry in m['artifacts']:
                    name,want=entry['path'],entry['sha256']
                    if name in review and want==review[name]['before']:entry['path']=review[name]['snapshot'];moved.append(name)
                    elif name in old_proofs:
                        candidate=old_proofs[name]
                        if files.sha(rel(candidate))!=want:
                            candidate=a.baseline/'proofs'/(name+'.snapshot')
                        if files.sha(rel(candidate))!=want:raise ValueError('old_child_bytes_missing')
                        entry['path']=rel(candidate);moved.append(name)
                if delta or moved:
                    receipt=out/(wid+'.json');write(receipt,dict(scope=SCOPE,source_changes=delta,previous_manifest=rel(old_proofs[row['evidence_path']]),artifact_relocations=moved,historical_commands_reexecuted=False))
                    m['inputs_sha256'][rel(Path(__file__))]=files.sha(rel(Path(__file__)))
                    m['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat();m['limitations'].append(SCOPE)
                    for p in [receipt,old_proofs[row['evidence_path']],*[ROOT/x['snapshot'] for x in delta.values()]]:m['artifacts'].append(dict(path=rel(p),sha256=files.sha(rel(p))))
                    m['artifacts']=list({x['path']:x for x in m['artifacts']}.values());pending.append((row,ROOT/row['evidence_path'],m))
                proofs[wid]=(group,row,m)
        # Complete closure, one actual hash per unique path, followed by version
        # stability checks. No input/artifact or structural assertion is omitted.
        expected={}
        for group,row,m in proofs.values():
            for name,want in [*m['inputs_sha256'].items(),*[(x['path'],x['sha256']) for x in m['artifacts']]]:
                if name in expected and expected[name]!=want:raise ValueError('conflicting_file_versions '+name)
                expected[name]=want
        emit('complete_canonical_closure','started',proofs=len(proofs),unique_files=len(expected))
        actual={name:files.sha(name) for name in expected}
        class VerifiedView:
            def sha(self,name):return actual[name]
        for wid,(group,row,m) in proofs.items():
            if issues:=audit_manifest(VerifiedView(),m):raise ValueError(wid+': '+str(issues))
        if issues:=files.stable_errors():raise ValueError(str(issues))
        for row,path,m in pending:
            mutate(path,(json.dumps(m,indent=2)+'\n').encode())
            if 'input_sha256' in row:row['input_sha256']=m['inputs_sha256']
        state['public_postal_composition_doc_repair']=cp['public_postal_composition_doc_repair']=dict(status='verified',receipt=rel(out/'report.json'),scope=SCOPE)
        state['public_postal_composition_final_evidence']=cp['public_postal_composition_final_evidence']=rel(out/'report.json')
        for name,d in [('execution/STATE.json',state),('execution/CHECKPOINT.json',cp)]:mutate(ROOT/name,(json.dumps(d,indent=2)+'\n').encode())
        emit('complete_canonical_closure','completed',proofs=len(proofs),unique_files=len(expected))
        # Historical record source differences are limited to the reviewed move
        # and ownership notes; native/browser/tooling sources stay byte-identical.
        for name,want in record['inputs_sha256'].items():
            if name in review:
                if review[name]['before']!=want:raise ValueError('record_source_snapshot_mismatch')
            elif files.sha(name)!=want:raise ValueError('unrelated_runtime_drift '+name)
        for name,want in record['recorded_artifacts_sha256'].items():
            target=review[name]['snapshot'] if name in review and review[name]['before']==want else name
            if files.sha(target)!=want:raise ValueError('historical_artifact_drift '+name)
        for stage,argv in [('syntax',['python3','-m','py_compile',rel(Path(__file__))]),('coverage',['python3','phased-plan/tools/build_scenario_coverage.py']),('plan',['python3','phased-plan/tools/validate_plan.py','--write-report']),('contracts',['make','contracts-check']),('contract-tests',['make','contracts-test']),('execution',['python3','tools/validate_execution.py','--write-report']),('repository',['python3','scripts/dev/repository_guard.py']),('doctor',['make','doctor'])]:call(stage,argv)
        statuses=lambda s:{group:{k:v['status'] for k,v in s[group].items()} for group in ['work_packages','scenarios']}
        if statuses(state)!=statuses(original_state) or cp['active_resources']!=original_cp['active_resources'] or cp['active_release']!=original_cp['active_release']:raise ValueError('unrelated_state_change')
        if tracker!=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text()):raise ValueError('tracker_changed')
        for name,want in initial['proofs_sha256'].items():
            if files.sha(rel(a.baseline/'proofs'/(name+'.snapshot')))!=want:raise ValueError('original_proof_changed')
        for name in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
            if files.sha(name)!=initial['inputs_sha256'][name]:raise ValueError('original_document_changed')
    except Exception as error:
        errors.append(type(error).__name__+': '+str(error))
        # Source/manifest writes are reversible; do not retain a partial repair.
        for p in reversed(list(mutations)):
            now=p.read_bytes() if p.exists() else None
            if now==mutations[p]:
                if originals[p] is None:p.unlink()
                else:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(originals[p])
    result=dict(status='failed' if errors else 'passed',errors=errors,scope=SCOPE,source_review=review,canonical_proofs=len(proofs),commands=commands,original_record=rel(a.record),original_record_sha256=files.sha(rel(a.record)),elapsed_seconds=time.monotonic()-clock,production_ready=False,inputs_sha256={rel(Path(__file__)):files.sha(rel(Path(__file__)))},artifacts_sha256={str(p.relative_to(out)):files.sha(rel(p)) for p in out.rglob('*') if p.is_file() and p.name!='report.json'})
    write(out/'report.json',result);print(json.dumps(dict(status=result['status'],report=rel(out/'report.json'),canonical_proofs=len(proofs),errors=errors)),flush=True)
    return bool(errors)
if __name__=='__main__':raise SystemExit(main())
