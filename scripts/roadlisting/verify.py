#!/usr/bin/env python3
"""Scoped road-list resource regression, existing rendered journeys and native gates."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
sys.path.insert(0,str(ROOT/'scripts/savedselection'))
from owned_process import run as owned_run,install_cancellation
from regress import current

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def browser_selection_matches(path,project,base,rendered_pagination=False):
    """Exact source hashes alone do not identify the selected engine/path/journeys."""
    try:
        parent=json.loads(path.read_text());child=json.loads((ROOT/parent['browser_report']).read_text());selection=child['selection']
        return parent.get('restart_recovery_passed') is True and selection['projects']==[project] and selection['base']==base and selection['grep']==('saved road section metadata|road metadata lost|road metadata pagination' if rendered_pagination else 'saved road section metadata|road metadata lost') and child['stats']['expected']==(3 if rendered_pagination else 2) and not any(child['stats'].get(k) for k in ['unexpected','skipped','flaky'])
    except (OSError,ValueError,KeyError,TypeError):return False
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--resume',type=Path);mode=ap.add_mutually_exclusive_group();mode.add_argument('--authority',action='store_true',help='Verify native mutation/revoke barriers; reuse unchanged rendered evidence');mode.add_argument('--pagination',action='store_true',help='Verify bounded native road record/history pagination; reuse unchanged rendered evidence');mode.add_argument('--rendered-pagination',action='store_true',help='Verify rendered next-record and older-history controls in the existing road journey');mode.add_argument('--stale-editor',action='store_true',help='Verify the extended two-editor road journey at both hosting paths');ap.add_argument('--project',choices=['chromium-desktop','firefox-desktop'],default='chromium-desktop');a=ap.parse_args()
    if not (a.stale_editor or a.rendered_pagination) and a.project!='chromium-desktop':ap.error('--project requires --stale-editor or --rendered-pagination')
    # The stale-editor slice may select another pinned engine for bounded diagnosis.
    # Original listing/authority modes retain their Chromium inventory.
    prior=json.loads(a.resume.read_text()).get('reports',{}) if a.resume else {}
    out=ROOT/('evidence/P10/road-rendered-pagination-verification' if a.rendered_pagination else 'evidence/P10/road-pagination-verification' if a.pagination else 'evidence/P10/road-stale-editor-verification' if a.stale_editor else 'evidence/P10/road-authority-verification' if a.authority else 'evidence/P10/road-list-verification')/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
    d=dict(status='running',started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),commands=[],reports={},errors=[],inputs_sha256={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))},scope='Single-transaction road metadata listing with one/two-connection concurrent/cancel/recovery native tests, existing selected Chromium editor journeys at root/subpath, safe diagnostic privacy and current scoped native/CI/lifecycle/packaging regressions. Full prior browser matrices retain historical scope; no new UI, product/authenticated/source/India/device/production acceptance.',production_ready=False)
    if a.authority or a.pagination:d['scope']='Native routing editor mutation/revoke serialization: 30 isolated authority-first/write-first cases and exact receipt/fresh-command refusal, current owning native/restart and scoped CI/lifecycle/packaging gates. Unchanged prerequisite/browser reports are reused only at exact current hashes. No runtime/UI change, new rendered matrix, full original/product/authenticated/source/India/device/production acceptance.'
    if a.stale_editor or a.rendered_pagination:d['selected_project']=a.project;d['scope']='Existing road authoring journey extended with two rendered editors: stale 412, exact retained local values, read-only comparison preserving the old write precondition, explicit reload/reapply and immutable history. Selected pinned desktop root/subpath journeys, owning native/restart and exact-current scoped regressions. Test-only continuation; no full browser matrix, original/product/authenticated/source/India/device/production acceptance.'
    if a.pagination:d['scope']='Native road list/history pagination: exact 19/20/21 boundaries, independent receipt ordering, hidden rows before LIMIT, empty tails, current grants/catalogue/section on continuation and malformed cursors. Test-only change with current owning native/restart and scoped CI/lifecycle/packaging gates. Unchanged prerequisites and rendered evidence reused only at exact hashes; rendered pagination/full original/product/authenticated/source/India/device/production acceptance remains open.'
    if a.rendered_pagination:d['scope']='Isolated road pagination journey through 21 UI-created records and 21 immutable revisions: exact next/older page contents and cursors, refresh reset, tail loading, independent ID ordering, retained local drafts/head and immutable historic raw values. Selected pinned desktop root/subpath journeys, owning native/restart and exact-current scoped regressions. Test-only continuation; full browser matrix/original/product/authenticated/source/India/device/operator/production acceptance remains open.'
    # An aggregate can be stale solely because its road child changed. Offer its
    # domain children as candidates; run() still validates each complete closure.
    if 'regressions' in prior:
        at=time.monotonic()
        event=dict(operation='road_verification',stage='resume_inventory',run_id=out.name,request_id='resume')
        try:
            nested=json.loads((ROOT/prior['regressions']).read_text()).get('reports')
            if not isinstance(nested,dict) or not all(isinstance(k,str) and isinstance(v,str) for k,v in nested.items()):raise ValueError('Invalid candidate inventory')
            prior={**nested,**prior};event.update(status='candidates_expanded',candidate_count=len(nested))
        except (OSError,ValueError,TypeError,AttributeError):event.update(status='fallback_to_individual_checks',cause='resume_nested_report_unavailable')
        event['elapsed_ms']=(time.monotonic()-at)*1000;d['resume_inventory']=event
    def write():
        d['artifacts_sha256']={p.name:sha(p) for p in out.iterdir() if p.is_file() and p.name!='report.json'};(out/'report.json').write_text(json.dumps(d,indent=2)+'\n')
    def run(name,argv):
        selected=name not in ['road-root','road-subpath'] or name in prior and browser_selection_matches(ROOT/prior[name],a.project,'/' if name=='road-root' else '/maps-service/',a.rendered_pagination)
        if name in prior and selected and current(ROOT/prior[name]):
            d['reports'][name]=prior[name];d['commands'].append(dict(name=name,kind='reuse_exact_current_inputs_artifacts_and_children',report=prior[name]));write();return
        at=time.monotonic();p=owned_run(argv,cwd=ROOT,env=dict(os.environ,GOMAXPROCS='2'),timeout=1800,grace=45)
        (out/(name+'.stdout')).write_text(p.stdout);(out/(name+'.stderr')).write_text(p.stderr);d['commands'].append(dict(name=name,argv=argv,exit_code=p.returncode,elapsed_seconds=time.monotonic()-at))
        value=json.loads(p.stdout[p.stdout.rfind('\n{')+1:] if '\n{' in p.stdout else p.stdout[p.stdout.find('{'):]);rel=value['evidence'];rel=rel if rel.endswith('/report.json') else rel+'/report.json';d['reports'][name]=rel;write()
        if p.returncode:raise ValueError(name+' failed; first attempt retained')
        if not current(ROOT/rel):raise ValueError('Noncurrent '+name)
        print(json.dumps(dict(completed=name,evidence=rel)),flush=True)
    install_cancellation();write()
    try:
        if a.authority or a.pagination:
            run('roads',['python3','scripts/implementation/probe_roads.py','--native-bridge','evidence/P10/native-road-runs/20261023T020329.367850Z/results'])
        else:
            for name,base in [('road-root','/'),('road-subpath','/maps-service/')]:
                run(name,['python3','scripts/implementation/probe_roads.py','--native-bridge','evidence/P10/native-road-runs/20261023T020329.367850Z/results','--browser','--project',a.project,'--grep','saved road section metadata|road metadata lost|road metadata pagination' if a.rendered_pagination else 'saved road section metadata|road metadata lost','--base',base])
            run('telemetry',['make','telemetry-test'])
        prior['roads']=d['reports']['roads' if a.authority or a.pagination else 'road-root']
        reuse=out/'reuse.json';reuse.write_text(json.dumps(dict(reports=prior),indent=2)+'\n')
        run('regressions',['python3','scripts/savedselection/regress.py','--resume',str(reuse)])
        if any(sha(ROOT/n)!=h for n,h in d['inputs_sha256'].items()):raise ValueError('Verifier input drift')
        d['status']='passed'
    except Exception as e:d['status']='failed';d['errors'].append(type(e).__name__+': '+str(e))
    d['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat();write();print(json.dumps(dict(status=d['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=d['errors']),indent=2));return bool(d['errors'])
if __name__=='__main__':sys.exit(main())
