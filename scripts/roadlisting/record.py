#!/usr/bin/env python3
"""Record bounded road-list proof and exact historical source continuations."""
from pathlib import Path
from collections import Counter
import hashlib
import argparse,datetime as dt,difflib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/implementation'))
sys.path.insert(0,str(ROOT/'scripts/savedselection'))
from review_maps_core import Files,audit_manifest,supported
from regress import binary_paths,current
FILES=Files(ROOT)
NOTE=('Verified bounded single-transaction road metadata listing: current actor/section/road/head/catalogue and visible record authority share one connection through projection/commit. Native one/two-connection pools, eight simultaneous lists per pool, canceled acquisition/recovery, current record/road grants, catalogue refusal and current section filtering pass. Existing selected Chromium road authoring/recovery journeys pass at both hosting paths, with native restart and current scoped native/telemetry/CI/lifecycle/packaging regressions. Prior full browser matrices retain historical scope. Product routes stay unmounted; routing templates, further authority barriers/pagination/stale comparison, full original/authenticated/source/India/device/operator/production acceptance remain open.')
NEXT=('Continue P10-W03 / OG19 current-section mutation/revoke barriers, bounded list/history pagination, explicit stale-editor comparison and routing-template ownership/admission. Single-transaction road listing small-pool/concurrency is verified in scope. Inspect/reuse current suites and exact evidence before expanding tests. Keep product mounts, identity/session and source/corpus/language deferred; full original/source/India/operator/device/production gates remain open.')
AUTHORITY_NOTE=('Verified native routing editor serialization for create, complete replacement, publish and withdraw against current section revision and section/road/record grants. Thirty isolated cases observe actual PostgreSQL blockers in both authority-first and write-first orders, verify zero-effect denial or exactly one immutable snapshot/event/receipt/outbox, and refuse exact receipt replay and fresh commands after authority changes. Runtime/UI sources are unchanged. Owning native/restart and scoped CI/lifecycle/packaging gates pass; unchanged prerequisites/rendered evidence are reused only at exact current hashes. Product routes, bounded pagination, explicit stale comparison, routing templates and full original/authenticated/source/India/device/operator/production acceptance remain open.')
AUTHORITY_NEXT=('Continue P10-W03 / OG19 bounded road metadata list/history pagination, explicit stale-editor comparison and routing-template ownership/admission. Single-transaction listing and native current-section mutation/revoke serialization are verified in scope. Inspect/reuse current suites and exact evidence before expanding tests. Keep product mounts, identity/session and source/corpus/language deferred; full original/source/India/operator/device/production gates remain open.')
STALE_NOTE=('Verified selected pinned desktop road-section two-editor stale comparison at root/subpath: rejected stale saves retain exact decimal/null values, sources, effective interval and reason; comparison shows the current revision without advancing the original write precondition; a second stale save is still refused; explicit reload/reapply commits one revision with exact target and immutable winner history. The existing authoring/publication/recovery journeys and owning native/restart gates pass. All application runtime sources are unchanged. Unchanged scoped prerequisite/workflow evidence is reused at exact current hashes. Full browser matrix/original/product/authenticated/source/India/device/operator/production acceptance, pagination and routing templates remain open.')
STALE_NEXT=('Continue P10-W03 / OG19 bounded road metadata list/history pagination and routing-template ownership/admission. Selected pinned desktop root/subpath stale-editor comparison is verified in scope; other browser/device coverage and full original acceptance remain open. Inspect the independent pagination coverage review and exact-current suites/evidence before expanding tests. Keep product mounts, identity/session and source/corpus/language deferred; full original/source/India/operator/device/production gates remain open.')
PAGINATION_NOTE=('Verified bounded native road metadata record/history pagination: exact 19/20/21 boundaries, independently sorted immutable receipt IDs, complete multi-page enumeration and empty tails, 21 hidden records before 21 permitted records, current record/section/road grants between pages, current catalogue and section revision guards, exact immutable history reasons/precision and malformed UUID/integer/negative cursors. All application runtime sources are unchanged. Owning native/restart and current scoped CI/lifecycle/packaging gates pass; unchanged prerequisites and prior rendered journeys are reused only at exact current hashes. Rendered pagination, routing-template ownership/admission and full original/product/authenticated/source/India/device/operator/production acceptance remain open.')
PAGINATION_NEXT=('Continue P10-W03 / OG19 routing-template ownership/admission or rendered road list/history pagination after reviewing existing coverage and exact prerequisites. Bounded native/HTTP pagination is verified; rendered next/older-page and full original acceptance remain open. Keep product mounts, identity/session and source/corpus/language deferred; full original/source/India/operator/device/production gates remain open.')
RENDERED_NOTE=('Verified selected pinned desktop road metadata pagination at root/subpath: an isolated rendered pagination journey creates 21 records and 21 immutable revisions through rendered controls. Next records and older history show exact independent ordering and cursors without skipped/duplicate IDs; refresh resets each page; tail loads and oldest/winner raw values remain exact while history reads preserve the local draft/current head. Existing stale/editor/recovery journeys and owning native/database-process restart gates pass. Application runtime sources are unchanged. Scoped prerequisites/regressions are reused only at exact current hashes. Full browser matrix/original/product/authenticated/source/India/device/operator/production acceptance and routing-template ownership/admission remain open.')
RENDERED_NEXT=('Continue P10-W03 / OG19 routing-template ownership/admission after reviewing current suites and exact prerequisites. Selected pinned desktop root/subpath rendered road pagination and bounded native pagination are verified. Keep product mounts, identity/session and source/corpus/language deferred; full browser matrix/original/source/India/operator/device/production gates remain open.')
def sha(p):return FILES.sha(str(p.resolve().relative_to(ROOT)))
def write(p,d):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=True,**(dict(separators=(',',':')) if p.name=='manifest.json' else dict(indent=2)))+'\n')
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--baseline',required=True,type=Path);ap.add_argument('--verification',required=True,type=Path);ap.add_argument('--peer-verification',action='append',type=Path,default=[]);mode=ap.add_mutually_exclusive_group();mode.add_argument('--authority',action='store_true');mode.add_argument('--stale-editor',action='store_true');mode.add_argument('--pagination',action='store_true');mode.add_argument('--rendered-pagination',action='store_true');a=ap.parse_args();
    if a.peer_verification and not (a.stale_editor or a.rendered_pagination):ap.error('--peer-verification requires --stale-editor or --rendered-pagination')
    base=a.baseline.resolve();before=json.loads((base/'report.json').read_text());out=ROOT/('evidence/P10/road-rendered-pagination-acceptance' if a.rendered_pagination else 'evidence/P10/road-pagination-acceptance' if a.pagination else 'evidence/P10/road-stale-editor-acceptance' if a.stale_editor else 'evidence/P10/road-authority-acceptance' if a.authority else 'evidence/P10/road-list-acceptance')/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
    note,next_action,key=(RENDERED_NOTE,RENDERED_NEXT,'road_rendered_pagination') if a.rendered_pagination else (PAGINATION_NOTE,PAGINATION_NEXT,'road_pagination') if a.pagination else (STALE_NOTE,STALE_NEXT,'road_stale_editor') if a.stale_editor else (AUTHORITY_NOTE,AUTHORITY_NEXT,'road_authority') if a.authority else (NOTE,NEXT,'road_listing')
    inputs={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))};artifacts={};reports={};browsers={};capture_audits={};writes=False
    def previous(n,h):
        for p in [base/'inputs'/(n+'.snapshot' if n.endswith('.go') else n),base/'proofs'/n]:
            if p.is_file() and sha(p)==h:return p
        raise ValueError('Missing exact previous bytes '+n)
    def accept(p):
        p=p.resolve();name=str(p.relative_to(ROOT))
        if name in reports:return reports[name]
        if not current(p):raise ValueError('Noncurrent/unpassed report '+name)
        d=json.loads(p.read_text());reports[name]=d;artifacts[name]=sha(p)
        for n,h in d['inputs_sha256'].items():
            if n in inputs and inputs[n]!=h:raise ValueError('Conflicting tested input '+n)
            inputs[n]=h
        for n,h in d['artifacts_sha256'].items():artifacts[str((p.parent/n).resolve().relative_to(ROOT))]=h
        bins=binary_paths(p,d)
        if p.parent.parent.name in {'editor-browser-runs','workflow-runs','compatibility-runs'}:bins.update({ROOT/'.tools/P10/editor-browser'/d['run_id']/n:h for n,h in d.get('binary_sha256',{}).items()})
        for b,h in bins.items():
            if sha(b)!=h:raise ValueError('Binary drift '+str(b))
            artifacts[str(b.relative_to(ROOT))]=h
        if 'stats' in d:
            if any(d['stats'].get(k) for k in ['skipped','unexpected','flaky']):raise ValueError('Incomplete browser '+name)
            browsers[name]=d['stats']['expected']
        children=d.get('reports',{});children=children if isinstance(children,dict) else {}
        for n in [d.get('browser_report'),d.get('ci_evidence'),*d.get('browser_reports',[]),*children.values()]:
            if n:accept(ROOT/(n if n.endswith('/report.json') else n+'/report.json'))
        return d
    try:
        selections=[accept(p) for p in [a.verification,*a.peer_verification]]
        verified=selections[0]
        if a.authority or a.stale_editor or a.pagination or a.rendered_pagination:
            def runtime_source(n):return n.startswith(('internal/','cmd/','apps/web/src/')) and Path(n).suffix in {'.go','.sql','.ts','.tsx','.css'} and not n.endswith('_test.go')
            original_runtime={n:h for n,h in before['inputs_sha256'].items() if runtime_source(n)}
            current_runtime={str(p.relative_to(ROOT)):sha(p) for folder in ['internal','cmd','apps/web/src'] for p in (ROOT/folder).rglob('*') if p.is_file() and runtime_source(str(p.relative_to(ROOT)))}
            if current_runtime!=original_runtime:raise ValueError('Test-only mode requires unchanged complete application runtime sources')
        for verified in selections:
            if set(verified['reports'])!=({'roads','regressions'} if a.authority or a.pagination else {'road-root','road-subpath','telemetry','regressions'}):raise ValueError('Missing selected gate')
            for name in (['roads'] if a.authority or a.pagination else ['road-root','road-subpath']):
                d=reports[verified['reports'][name]]
                if not d.get('restart_recovery_passed'):raise ValueError('Missing road restart gate')
                native=((ROOT/verified['reports'][name]).parent/'native-integration.stdout').read_text()
                if a.pagination:
                    if '--- PASS: TestNativeRoads/SelectionHTTPAuthorityPinsExactScopeAndStrictWire/BoundedRecordAndHistoryPagination (' not in native:raise ValueError('Missing bounded pagination case')
                elif a.authority:
                    prefix='--- PASS: TestNativeRoads/SelectionHTTPAuthorityPinsExactScopeAndStrictWire/CurrentSectionMutationAndRevokeBarriers/'
                    expected={prefix+action+'/'+target+'/'+first+'_first (' for action in ['create','replace','publish','withdraw'] for target in ['section_revision','section_grant','road_grant','record_grant'] for first in ['authority','write'] if (action,target)!=('create','record_grant')}
                    if len(expected)!=30 or not all(n in native for n in expected):raise ValueError('Missing authority barrier case')
                else:
                    browser=reports[d['browser_report']]
                    if browser['stats']['expected']!=(3 if a.rendered_pagination else 2) or browser['selection']['projects']!=[verified.get('selected_project','chromium-desktop')]:raise ValueError('Missing road prefix/editor gate')
                    if (a.stale_editor or a.rendered_pagination) and verified.get('selected_project') not in ['chromium-desktop','firefox-desktop']:raise ValueError('Missing pinned desktop selection')
                    if a.rendered_pagination:
                        if browser['selection']['base']!=('/' if name=='road-root' else '/maps-service/') or browser['selection']['grep']!='saved road section metadata|road metadata lost|road metadata pagination':raise ValueError('Wrong rendered pagination base/journeys')
                        audits=[(ROOT/d['browser_report']).parent/n for n in browser['artifacts_sha256'] if n.endswith('/road-http.json')]
                        if len(audits)!=3:raise ValueError('Missing response capture audits')
                        for audit in audits:
                            capture=json.loads(audit.read_text());copies=capture['rows'];protocol=capture['protocol_responses'];capture_audits[str(audit.relative_to(ROOT))]=capture['capture']
                            if not copies or capture['capture']!={'complete':True,'protocol_responses':len(protocol),'captured_responses':len(copies),'missing':0,'unexpected':0,'failures':0}:raise ValueError('Incomplete current response capture')
                            if Counter(r['key'] for r in copies)!=Counter(r['key'] for r in protocol):raise ValueError('Response inventory mismatch')
                            for copy in copies:
                                raw=copy.get('raw_body')
                                if copy.get('failure') or not isinstance(raw,str) or len(raw.encode('utf-8'))!=copy['bytes'] or hashlib.sha256(raw.encode('utf-8')).hexdigest()!=copy['raw_body_sha256']:raise ValueError('Invalid exact raw response text')
                            if capture['errors'] or capture.get('audit_failures') or any(r.get('failure') or 'no-store' not in r['headers'].get('cache-control','') for r in protocol):raise ValueError('Response privacy/header audit failed')
                        observations=[(ROOT/d['browser_report']).parent/n for n in browser['artifacts_sha256'] if n.endswith('/road-pagination-observations.json')]
                        if len(observations)!=1:raise ValueError('Missing rendered pagination observations')
                        observed=json.loads(observations[0].read_text());ids=observed['ordered_ids']
                        if len(ids)!=21 or len(set(ids))!=21 or ids!=sorted(ids) or observed['first_page']!=ids[:20] or observed['last_page']!=ids[20:] or observed['history_first']!=list(range(21,1,-1)) or observed['history_last']!=[1]:raise ValueError('Incomplete rendered record/history enumeration')
                        prefix=browser['selection']['base']+'api/v1/road-metadata/'
                        if prefix+'sections/'+observed['section']+'?after='+ids[19] not in observed['requests'] or prefix+'records/'+observed['record']+'/history?before=2' not in observed['requests']:raise ValueError('Missing actual rendered continuation cursors')
                    if a.stale_editor:
                        observations=[(ROOT/d['browser_report']).parent/n for n in browser['artifacts_sha256'] if n.endswith('/road-stale-write-preconditions.json')]
                        if len(observations)!=1:raise ValueError('Missing distinct two-editor precondition observations')
                        attempts=json.loads(observations[0].read_text())
                        if len(attempts)!=3 or [x['status'] for x in attempts]!=[412,412,200] or attempts[0]['etag']!=attempts[1]['etag'] or not attempts[0]['etag'].endswith(':5"') or attempts[2]['etag']!=attempts[0]['etag'][:-2]+'6"':raise ValueError('Invalid compare/reload write preconditions')
                if '--- PASS: TestNativeRoads/SelectionHTTPAuthorityPinsExactScopeAndStrictWire/SingleTransactionSmallPoolConcurrentListsAndCancellation' not in native:raise ValueError('Small-pool native regression did not pass')
            reg=reports[verified['reports']['regressions']]
            if set(reg['reports'])!={'database','permissions','controls','metadata','roads','areas','saved-native','workflow-root','workflow-subpath','lifecycle','ci','packaging'}:raise ValueError('Missing affected regression gate')
        verified=selections[0]
        if a.stale_editor or a.rendered_pagination:note+=' Browser selections: '+', '.join(sorted({v['selected_project'] for v in selections}))+' at both hosting paths; unexecuted projects and full matrix acceptance remain open.'
        if a.rendered_pagination:note+=' Current response-clone audits retain exact raw UTF-8 JSON with SHA-256 and byte counts, independently match every protocol response inventory and pass no-store/page-error gates with zero missing/extra/failed copies.'
        if a.rendered_pagination and 'chromium-desktop' not in {v['selected_project'] for v in selections}:
            note+=' Chromium remains unverified after retained readiness/capture and existing-journey deadline failures; its pagination journey was not executed in those attempts.'
            next_action='Retry the retained Chromium root/subpath rendered pagination composition when the existing map/action/journey deadlines can be met; do not weaken bounds or call this gate passed. Firefox root/subpath pagination is verified in scope. Then continue P10-W03 / OG19 routing-template ownership/admission. Keep identity/product/source/India/device/operator/production and full original gates open.'
        state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
        oldstate=json.loads((base/'inputs/execution/STATE.json').read_text());oldcp=json.loads((base/'inputs/execution/CHECKPOINT.json').read_text())
        if {k:v['status'] for k,v in state['scenarios'].items()}!={k:v['status'] for k,v in oldstate['scenarios'].items()} or cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('Original scenario/resource/release drift')
        for n,h in before['preserved_uploads_supplement'].items():
            if sha(ROOT/n)!=h:raise ValueError('Upload/supplement drift '+n)
        for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
            if sha(ROOT/n)!=before['inputs_sha256'][n]:raise ValueError('Original source drift '+n)
        now=dt.datetime.now(dt.timezone.utc).isoformat();pending=[];target=None
        for group in ['work_packages','scenarios']:
            for wid,row in state[group].items():
                if not supported(row) or not row.get('evidence_path'):continue
                p=ROOT/row['evidence_path'];m=json.loads(p.read_text())
                if sha(p)!=before['proofs_sha256'][row['evidence_path']]:raise ValueError('Canonical drift '+wid)
                drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h}
                extra={n:h for n,h in inputs.items() if n.startswith('internal/platform/httpapi/') and n.endswith('.go') and n not in m['inputs_sha256']} if any(n.startswith('internal/access/') for n in m['inputs_sha256']) else {}
                if a.authority and any(n.startswith('internal/roads/') for n in m['inputs_sha256']):extra.update({n:h for n,h in inputs.items() if n.startswith('internal/roads/') and n.endswith('.go') and n not in m['inputs_sha256']})
                artifact_drift=any(sha(ROOT/v['path'])!=v['sha256'] for v in m['artifacts'])
                if not drift and not extra and not artifact_drift and wid!='P10-W03':continue
                for n,v in drift.items():
                    old=previous(n,v['before'])
                    if inputs.get(n)!=v['after']:
                        if n not in {'docs/development/COMMON-PITFALLS.md','docs/development/METADATA-EDITOR.md','docs/development/TELEMETRY.md'}:raise ValueError('Untested changed input '+n)
                        inputs[n]=v['after']
                    diff=out/'diffs'/(n+'.diff')
                    if not diff.exists():diff.parent.mkdir(parents=True,exist_ok=True);diff.write_text(''.join(difflib.unified_diff(old.read_text().splitlines(True),(ROOT/n).read_text().splitlines(True),fromfile=n+' previous',tofile=n+' current')))
                kept=[]
                for item in m['artifacts']:
                    q=ROOT/item['path']
                    if sha(q)!=item['sha256']:q=previous(item['path'],item['sha256'])
                    kept.append(dict(path=str(q.relative_to(ROOT)),sha256=item['sha256']))
                backup=base/'proofs'/row['evidence_path']
                if sha(backup)!=before['proofs_sha256'][row['evidence_path']]:raise ValueError('Previous proof drift '+wid)
                receipt=out/(wid+'-continuation.json');write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),changed_inputs=drift,added_dependency_closure=extra,reports=list(reports),scope=note))
                updated={**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**extra},'artifacts':[*kept,dict(path=str(backup.relative_to(ROOT)),sha256=sha(backup)),dict(path=str(receipt.relative_to(ROOT)),sha256=sha(receipt))],'limitations':[*m['limitations'],note]}
                pending.append((group,row,p,updated))
                if wid=='P10-W03':target=(row,p,updated)
        if target is None:raise ValueError('Missing P10-W03 owner')
        retained=json.loads((base/'retained-attempts.json').read_text())
        for n,h in retained['artifacts_sha256'].items():
            if sha(ROOT/n)!=h:raise ValueError('Retained first failure drift '+n)
            artifacts[n]=h
        for folder in [base,out]:
            for p in folder.rglob('*'):
                if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
        for n in ['docs/development/COMMON-PITFALLS.md','docs/development/METADATA-EDITOR.md','docs/development/TELEMETRY.md']:inputs[n]=sha(ROOT/n)
        row,p,proof=target;merged={v['path']:v['sha256'] for v in proof['artifacts']};merged.update(artifacts)
        proof.update(scope=proof['scope']+' '+note,command=[sys.executable,*sys.argv],inputs_sha256={**proof['inputs_sha256'],**inputs},artifacts=[dict(path=n,sha256=h) for n,h in sorted(merged.items())])
        for _,_,_,m in pending:
            if issues:=audit_manifest(FILES,m):raise ValueError(str(issues))
        if any(sha(ROOT/n)!=h for n,h in inputs.items()):raise ValueError('Input drift before recording')
        writes=True
        for group,row,p,m in pending:
            write(p,m)
            if group=='work_packages' or 'input_sha256' in row:row['input_sha256']=m['inputs_sha256']
        refs=dict(status='verified',scope=note,verification=str(a.verification.resolve().relative_to(ROOT)),manifest='evidence/P10/P10-W03/manifest.json',receipt=str((out/'receipt.json').relative_to(ROOT)))
        if a.stale_editor or a.rendered_pagination:refs.update(selected_projects=sorted({v['selected_project'] for v in selections}),verifications=[str(p.resolve().relative_to(ROOT)) for p in [a.verification,*a.peer_verification]])
        if a.rendered_pagination:refs['response_capture']=dict(status='verified',method='bounded_current_fetch_response_clone',raw_text_and_sha256=True,complete_inventory_required=True,audits=len(capture_audits),responses=sum(v['captured_responses'] for v in capture_audits.values()),missing=0,unexpected=0,failures=0)
        state[key]=cp[key]=refs;state['work_packages']['P10-W03'][key]=refs;next(w for w in tracker['work_packages'] if w['id']=='P10-W03')[key]=refs
        state['updated_at_utc']=cp['updated_at_utc']=now;cp['next_safe_action']=next_action
        state.pop(key+'_pending_evidence',None);cp.pop(key+'_pending_evidence',None)
        next(w for w in tracker['work_packages'] if w['id']=='P10-W03')['last_validated_at_utc']=now
        for n,d in [('execution/STATE.json',state),('execution/CHECKPOINT.json',cp),('docs/implementation-plan/PLAN-TRACKER.json',tracker)]:write(ROOT/n,d)
        fresh=sum(browsers[n] for n in {reports[v['reports'][name]]['browser_report'] for v in selections for name in ['road-root','road-subpath']}) if a.stale_editor or a.rendered_pagination else 0 if a.authority or a.pagination else sum(browsers.values())
        if a.rendered_pagination:
            fresh_names=set()
            def fresh_children(name):
                report=reports[name]
                if 'stats' in report:fresh_names.add(name)
                if report.get('browser_report'):fresh_children(report['browser_report'])
                children=report.get('reports',{});children=children if isinstance(children,dict) else {}
                for command in report.get('commands',[]):
                    child=children.get(command.get('name'))
                    if child and not str(command.get('kind','')).startswith(('reuse','reused')):fresh_children(child if child.endswith('/report.json') else child+'/report.json')
            for selected in [str(p.resolve().relative_to(ROOT)) for p in [a.verification,*a.peer_verification]]:fresh_children(selected)
            fresh=sum(browsers[name] for name in fresh_names)
        write(out/'receipt.json',dict(status='passed',scope=note,reports=list(reports),browser_executions=sum(browsers.values()),browser_evidence_kind='selected_runtime_reports_with_exact_current_reuse' if a.stale_editor or a.rendered_pagination else 'exact_current_reuse' if a.authority or a.pagination else 'selected_runtime_reports',fresh_browser_executions=fresh,response_capture_audits=capture_audits,refreshed_predecessor_proofs=len(pending),canonical_writes_started=True));print(json.dumps(dict(status='passed',evidence=str((out/'receipt.json').relative_to(ROOT)),refreshed=len(pending),browser_executions=sum(browsers.values()))))
    except Exception as e:
        shutil.copyfile(__file__,out/'recorder.py.snapshot');write(out/'failure.json',dict(status='failed',error=type(e).__name__+': '+str(e),canonical_writes_started=writes));raise
if __name__=='__main__':main()
