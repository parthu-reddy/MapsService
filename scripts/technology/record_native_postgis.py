#!/usr/bin/env python3
"""Record local native PostGIS proof while preserving historical image evidence."""
from pathlib import Path
import argparse,datetime as dt,difflib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/implementation'))
sys.path.insert(0,str(ROOT/'scripts/savedselection'))
from review_maps_core import Files,audit_manifest,record_errors,supported
from regress import binary_paths,current
FILES=Files(ROOT)
NOTE=('Native ARM64 PostGIS is the immutable default for future local ARM64 development and owned fixtures. '
      'The tested image is preserved/restored by a SHA-256 locked local archive; Compose and direct authority '
      'runners select ARM64. Existing database/domain/authority/recovery, SQL/Martin, four selected Chromium '
      'editor journeys and lifecycle/packaging gates pass. Historical AMD64 matrices retain their original '
      'scope; source continuation does not rerun those historical journeys or establish the earlier timeout cause. '
      'Existing volumes/resources and original source/scenario statuses are preserved. Original AMD64 technology/production '
      'candidates remain separate; no whole-P02, physical-device/source/India/operator/production acceptance.')

def sha(path):return FILES.sha(str(path.resolve().relative_to(ROOT)))
def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value,ensure_ascii=True,**(dict(separators=(',',':')) if path.name=='manifest.json' else dict(indent=2)))+'\n')
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--baseline',required=True,type=Path);parser.add_argument('--verification',required=True,type=Path);args=parser.parse_args();base=args.baseline.resolve();before=json.loads((base/'baseline.json').read_text());rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P02/postgis-native-acceptance'/rid;out.mkdir(parents=True)
    inputs={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))};artifacts={};reports={};browsers={};writes=False
    def accept(path):
        path=path.resolve();name=str(path.relative_to(ROOT))
        if name in reports:return reports[name]
        d=json.loads(path.read_text())
        if not current(path):raise ValueError('Noncurrent or unpassed report '+name)
        reports[name]=d;artifacts[name]=sha(path)
        for n,h in d['inputs_sha256'].items():
            if n in inputs and inputs[n]!=h:raise ValueError('Conflicting source closure '+n)
            inputs[n]=h
        for n,h in d['artifacts_sha256'].items():artifacts[str((path.parent/n).resolve().relative_to(ROOT))]=h
        binaries=binary_paths(path,d)
        if path.parent.parent.name in {'editor-browser-runs','workflow-runs','compatibility-runs'}:binaries.update({ROOT/'.tools/P10/editor-browser'/d['run_id']/n:h for n,h in d.get('binary_sha256',{}).items()})
        for p,h in binaries.items():
            if sha(p)!=h:raise ValueError('Binary drift '+str(p))
            artifacts[str(p.relative_to(ROOT))]=h
        if 'stats' in d:
            if any(d['stats'].get(n) for n in ['skipped','flaky','unexpected']):raise ValueError('Incomplete selected browser '+name)
            browsers[name]=d['stats']['expected']
        nested=d.get('reports',{});nested=nested if isinstance(nested,dict) else {}
        for n in [d.get('browser_report'),d.get('ci_evidence'),*d.get('browser_reports',[]),*nested.values()]:
            if n:accept(ROOT/(n if n.endswith('/report.json') else n+'/report.json'))
        return d
    try:
        verification=accept(args.verification);required={'image','sql-martin','database','permissions','controls','delivery','session-recovery','metadata','saved-native','road-browser','area-browser','lifecycle','packaging','ci'}
        if set(verification['reports'])!=required:raise ValueError('Native gate inventory mismatch')
        pin=json.loads((ROOT/'config/toolchain/stack-images.json').read_text())['postgis'];lock=json.loads((ROOT/'config/toolchain/postgis-native-arm64.json').read_text())
        if lock['image']!=pin or lock['platform']!='linux/arm64':raise ValueError('Native default/lock mismatch')
        for name in ['database','metadata','saved-native','road-browser','area-browser']:
            if reports[verification['reports'][name]]['database_image_pin']!=pin:raise ValueError('Wrong native image '+name)
        for name,count in [('permissions',10),('controls',10),('delivery',13),('session-recovery',5)]:
            row=reports[verification['reports'][name]]
            if row['image_pins']['database']!=pin or row['database_platform']!='linux/arm64' or len(row['cases_passed'])!=count:raise ValueError('Missing native authority gate '+name)
        for name in ['road-browser','area-browser']:
            row=reports[verification['reports'][name]];browser=reports[row['browser_report']]
            if browser['stats']['expected']!=2 or browser['selection']['projects']!=['chromium-desktop']:raise ValueError('Selected native editor browser inventory mismatch '+name)
        if sum(browsers.values())!=4:raise ValueError('Native editor browser count mismatch')
        sql=reports[verification['reports']['sql-martin']]
        if sql['database_image_pin']!=pin or not sql['platforms']['postgis'].startswith('linux/arm64'):raise ValueError('Native SQL/Martin gate mismatch')
        archive=ROOT/lock['archive']
        if sha(archive)!=lock['archive_sha256']:raise ValueError('Native archive drift')
        artifacts[lock['archive']]=lock['archive_sha256']
        image=json.loads((base/'image.json').read_text())
        if image['status']!='passed' or image['pin']!=pin:raise ValueError('Native restore identity gate missing')
        for n,h in image['artifacts_sha256'].items():
            if sha(base/n)!=h:raise ValueError('Native preservation artifact drift '+n)
        state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
        if {n:v['status'] for n,v in state['scenarios'].items()}!=before['scenario_statuses'] or cp['active_release']!=before['active_release'] or cp['active_resources']!=before['active_resources']:raise ValueError('Scenario/resource/release drift')
        allowed={'docs/development/DATABASE.md','docs/development/COMMON-PITFALLS.md'}
        def previous(n,h):
            p=base/'baseline'/(n+'.snapshot')
            if not p.is_file() or sha(p)!=h:raise ValueError('Missing exact previous source '+n)
            return p
        now=dt.datetime.now(dt.timezone.utc).isoformat();pending=[];target=None;originals={n:sha(ROOT/n) for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']}
        for group in ['work_packages','scenarios']:
            for wid,row in state[group].items():
                if not supported(row) or not row.get('evidence_path'):continue
                path=ROOT/row['evidence_path'];m=json.loads(path.read_text())
                if sha(path)!=before['proofs_sha256'][row['evidence_path']]:raise ValueError('Prior canonical proof drift '+wid)
                drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h}
                extra={n:sha(ROOT/n) for n in ['config/toolchain/postgis-native-arm64.json','scripts/dev/native_postgis.py'] if 'config/toolchain/stack-images.json' in m['inputs_sha256'] and n not in m['inputs_sha256']}
                artifact_drift=any(sha(ROOT/item['path'])!=item['sha256'] for item in m['artifacts'])
                if not drift and not extra and not artifact_drift and wid!='P02-W01':
                    if issues:=audit_manifest(FILES,m):raise ValueError(wid+str(issues))
                    continue
                for n,change in drift.items():
                    old=previous(n,change['before'])
                    if inputs.get(n)!=change['after']:
                        if n not in allowed:raise ValueError('Untested changed source '+n)
                        inputs[n]=change['after']
                    diff=out/'diffs'/(n+'.diff')
                    if not diff.exists():diff.parent.mkdir(parents=True,exist_ok=True);diff.write_text(''.join(difflib.unified_diff(old.read_text().splitlines(True),(ROOT/n).read_text().splitlines(True),fromfile=n+' previous',tofile=n+' current')))
                kept=[]
                for item in m['artifacts']:
                    p=ROOT/item['path']
                    if sha(p)!=item['sha256']:p=previous(item['path'],item['sha256'])
                    kept.append(dict(path=str(p.relative_to(ROOT)),sha256=item['sha256']))
                # Reuse the exact retained baseline rather than copying it again.
                backup=base/'proofs'/row['evidence_path']
                if sha(backup)!=before['proofs_sha256'][row['evidence_path']]:raise ValueError('Previous proof snapshot drift '+wid)
                receipt=out/(wid+'-continuation.json');write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),changed_inputs=drift,added_local_image_closure=extra,reports=list(reports),scope=NOTE))
                updated={**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**extra},'artifacts':[*kept,dict(path=str(backup.relative_to(ROOT)),sha256=sha(backup)),dict(path=str(receipt.relative_to(ROOT)),sha256=sha(receipt))],'limitations':[*m['limitations'],NOTE]}
                if wid=='P02-W01':target=(row,path,updated)
                pending.append((group,row,path,updated))
                if len(pending)%25==0:print(json.dumps(dict(canonical_continuations_prepared=len(pending))),flush=True)
        if target is None:raise ValueError('Missing P02-W01 owner proof')
        for failed in (ROOT/'evidence/P02/postgis-native-acceptance').glob('*/failure.json'):
            if failed.parent==out:continue
            for p in failed.parent.rglob('*'):
                if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
        for p in base.rglob('*'):
            if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
        for p in out.rglob('*'):
            if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
        for n in ['docs/development/NATIVE-POSTGIS.md','docs/development/DATABASE.md','docs/development/COMMON-PITFALLS.md','scripts/dev/native_postgis.py','config/toolchain/postgis-native-arm64.json']:inputs[n]=sha(ROOT/n)
        row,path,proof=target;merged={a['path']:a['sha256'] for a in proof['artifacts']}
        for n,h in artifacts.items():
            if n in merged and merged[n]!=h:raise ValueError('Conflicting retained artifact '+n)
            merged[n]=h
        proof.update(scope=proof['scope']+' '+NOTE,command=[sys.executable,*sys.argv],inputs_sha256={**proof['inputs_sha256'],**inputs},artifacts=[dict(path=n,sha256=h) for n,h in sorted(merged.items())])
        for _,_,_,m in pending:
            if issues:=audit_manifest(FILES,m):raise ValueError(str(issues))
        if any(sha(ROOT/n)!=h for n,h in inputs.items()):raise ValueError('Native input changed before commit')
        writes=True
        for group,row,path,m in pending:
            write(path,m)
            if group=='work_packages' or 'input_sha256' in row:row['input_sha256']=m['inputs_sha256']
        result=dict(status='verified',image=pin,platform='linux/arm64',manifest='evidence/P02/P02-W01/manifest.json',verification=str(args.verification.resolve().relative_to(ROOT)),scope=NOTE)
        state['native_postgis']=cp['native_postgis']=result;state['work_packages']['P02-W01']['native_postgis']=result;state['updated_at_utc']=cp['updated_at_utc']=now;cp['failed_checks']=[n for n in cp['failed_checks'] if not n.startswith('P02-W01 local native PostGIS acceptance pending:')]
        owner=next(w for w in tracker['work_packages'] if w['id']=='P02-W01');owner['native_postgis']=result;owner['last_validated_at_utc']=now
        for n,d in [('execution/STATE.json',state),('execution/CHECKPOINT.json',cp),('docs/implementation-plan/PLAN-TRACKER.json',tracker)]:write(ROOT/n,d)
        write(out/'receipt.json',dict(status='passed',scope=NOTE,reports=list(reports),browser_executions=sum(browsers.values()),refreshed_predecessor_proofs=len(pending),unique_file_hashes=len(FILES.cache),original_source_sha256=originals,canonical_writes_started=True));print(json.dumps(dict(status='passed',evidence=str((out/'receipt.json').relative_to(ROOT)),refreshed=len(pending),browser_executions=sum(browsers.values()))))
    except Exception as error:
        shutil.copyfile(__file__,out/'recorder.py.snapshot');write(out/'failure.json',dict(status='failed',error=type(error).__name__+': '+str(error),canonical_writes_started=writes));raise
if __name__=='__main__':main()
