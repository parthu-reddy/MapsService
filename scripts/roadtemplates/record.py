#!/usr/bin/env python3
"""Record the bounded routing-template foundation and version prior proof bytes."""
from pathlib import Path
import argparse, datetime as dt, difflib, json, sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/implementation'))
sys.path.insert(0, str(ROOT / 'scripts/savedselection'))
from review_maps_core import Files, audit_manifest, supported
from regress import current, binary_paths

NOTE = ('Verified bounded routing-owned template foundation: immutable private definitions and retirement, exact typed road-record admission, current template/section/road authority before receipt replay, active historic pins, exact record/history/publication/enrichment definitions, four real PostgreSQL create/replace retirement/write lock-order cases, rollback/cancellation/SQL-role isolation and database/process restart. Shared type validation is reused. HTTP template backend and rendered template controls remain disabled pending their integration. Scoped native/domain/workflow/telemetry/CI/lifecycle/packaging gates pass. Historical browser proofs retain executed source/scope; this continuation is not a new historical pass. Full original/product/authenticated/source/India/device/operator/production and whole-unit acceptance remain open.')
NEXT = ('Continue P10-W03 / OG19 routing-template HTTP and rendered generic schema-builder integration using the verified routing-owned domain foundation. Inspect current suites and exact prerequisite evidence, apply/adapt the pending unavailability assertions only while that contract remains current, and verify typed road forms, immutable pins, retirement and authority failures through real controls. Keep default product mounts, identity/session, source/corpus/language and full original/source/India/operator/device/production gates deferred/open as recorded.')

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--baseline', required=True, type=Path)
    ap.add_argument('--verification', required=True, type=Path)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument('--http', action='store_true')
    mode.add_argument('--transfer', action='store_true')
    ap.add_argument('--curved-trace', action='store_true')
    a = ap.parse_args()
    if a.curved_trace and not a.transfer: ap.error('--curved-trace requires --transfer')
    global NOTE, NEXT
    field = 'road_curved_correction' if a.curved_trace else 'road_template_transfer' if a.transfer else 'road_template_http' if a.http else 'road_template_foundation'
    owning_id = 'P10-W06' if a.transfer else 'P10-W03'
    if a.http:
        NOTE = ('Verified opt-in routing-template HTTP and shared rendered schema-builder integration: routing-owned create/revise/list/read/retire with strong preconditions and safe domain error mapping; exact decimal typed forms, immutable historical units/pins, lost-acknowledgement exact retry, type/retirement refusals and native current template grants. Selected Chromium/Firefox root/subpath road journeys, Chromium shared-area template smoke, owning native/database-process restart and scoped native/workflow/telemetry/CI/lifecycle/packaging gates pass. Template-bearing transfers, full original/product/authenticated/source/India/device/operator/production and whole OG19 acceptance remain open.')
        NEXT = ('Continue the maps-core completion review against remaining tracker implementation and exact prerequisite evidence. P10-W03 routing-template HTTP/rendered integration is verified in selected scope. Next inspect template-bearing transfer/correction ownership and admission, and oldest-page restart recovery gaps before selecting the next independent maps slice. Keep default product mounts, identity/session, source/corpus/language and full original/source/India/operator/device/production gates deferred/open.')
    if a.transfer:
        NOTE = ('Verified bounded template-aware road metadata transfer and explicit binding correction: exact immutable template/definition/value pins, current subject/road/template authority before new effects and receipt replay, historical source revision for correction replay, active historic definitions, retirement serialization, rollback/cancellation and actual database/process restart. Shared transfer schema and validation are reused. Owning native, safe telemetry and current scoped domain/workflow/CI/lifecycle/packaging gates pass. No new rendered transfer journey, default product mount, full original/authenticated/source/India/device/operator/production or whole-unit acceptance.')
        NEXT = ('Continue the maps-core completion review and remaining exact-prerequisite implementation. Template-aware transfer/correction is verified in bounded domain scope. Inspect oldest-page restart recovery, native correction/catalogue breadth and public release wiring before selecting the next maps slice. Keep identity/session, source/corpus/language deferred and full original/source/India/device/operator/production gates open.')
    if a.curved_trace:
        NOTE = 'Verified bounded continuous selected-polyline binding review: same-endpoint native-curve shortcuts, changed closed interiors, crossed traversals and interior gaps refuse admission; exact clipped point/partial/reverse and equivalent subdivisions remain supported. A conservative two-metre angular corridor checks every segment continuously in both directions with carriageway/grade/canonical-direction guards. Native geometry uses explicit synthetic source/target graph aliases; unchanged shape review, exact private-draft correction, publication and immutable histories survive actual database/process restart. Existing template-transfer and scoped native/workflow/telemetry/CI/lifecycle/packaging gates pass. This is not a newly built engine graph upgrade, product/authenticated/source/India/device/operator/production, full original or whole-unit acceptance.'
        NEXT = 'Continue remaining maps engineering after exact prerequisites: oldest-page restart recovery, native correction/catalogue breadth beyond this retained curve, and public release wiring. Keep identity/session, source/corpus/language deferred; full original/source/India/device/operator/production and whole-unit acceptance remain open.'
    files = Files(ROOT)
    def sha(p): return files.sha(str(p.resolve().relative_to(ROOT)))
    def write(p, d):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(d, ensure_ascii=True, **(dict(separators=(',', ':')) if p.name == 'manifest.json' else dict(indent=2)))+'\n')
    base = a.baseline.resolve()
    before = json.loads((base/'report.json').read_text())
    out = ROOT/('evidence/P10/road-curved-correction-acceptance' if a.curved_trace else 'evidence/P10/road-template-transfer-acceptance' if a.transfer else 'evidence/P10/road-template-http-acceptance' if a.http else 'evidence/P10/road-template-acceptance')/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out.mkdir(parents=True)
    inputs, artifacts, reports = {}, {}, {}
    writes = False
    def old(n, h):
        for p in [base/'inputs'/(n+'.snapshot' if n.endswith('.go') else n), base/'proofs'/n]:
            if p.is_file() and sha(p) == h: return p
        raise ValueError('Missing exact prior bytes '+n)
    def accept(path):
        path=path.resolve(); name=str(path.relative_to(ROOT))
        if name in reports: return reports[name]
        if not current(path): raise ValueError('Noncurrent/unpassed report '+name)
        d=json.loads(path.read_text()); reports[name]=d; artifacts[name]=sha(path)
        for n,h in d['inputs_sha256'].items():
            if n in inputs and inputs[n]!=h: raise ValueError('Conflicting tested source '+n)
            inputs[n]=h
        for n,h in d['artifacts_sha256'].items(): artifacts[str((path.parent/n).resolve().relative_to(ROOT))]=h
        binaries=binary_paths(path,d)
        if path.parent.parent.name in {'editor-browser-runs','workflow-runs','compatibility-runs'}:
            binaries.update({ROOT/'.tools/P10/editor-browser'/d['run_id']/n:h for n,h in d.get('binary_sha256',{}).items()})
        for p,h in binaries.items():
            if sha(p)!=h: raise ValueError('Binary drift '+str(p.relative_to(ROOT)))
            artifacts[str(p.relative_to(ROOT))]=h
        children=d.get('reports',{}); children=children if isinstance(children,dict) else {}
        for child in [d.get('browser_report'),d.get('ci_evidence'),*d.get('browser_reports',[]),*children.values()]:
            if child: accept(ROOT/(child if child.endswith('/report.json') else child+'/report.json'))
        return d
    try:
        verification=accept(a.verification)
        gates = {'roads','telemetry','regressions'}
        if a.transfer: gates.add('metadata-editor')
        if a.http: gates |= {'road-'+project+'-'+base for project in ['chromium-desktop','firefox-desktop'] for base in ['root','subpath']} | {'area-root','area-subpath'}
        if set(verification['reports']) != gates or a.http and verification.get('template_http_enabled') is not True: raise ValueError('Missing template acceptance gate')
        if a.http:
            for name in gates - {'roads','telemetry','regressions'}:
                parent = reports[verification['reports'][name]]
                child = reports[parent['browser_report']]
                selection = child['selection']
                road = name.startswith('road-')
                project = 'firefox-desktop' if 'firefox' in name else 'chromium-desktop'
                hosting_base = '/maps-service/' if name.endswith('subpath') else '/'
                grep = 'road template builder|saved road section metadata|road metadata lost' if road else 'optional template builder'
                if selection != {**selection, 'projects':[project], 'base':hosting_base, 'grep':grep} or child['stats']['expected'] != (3 if road else 1) or any(child['stats'].get(k) for k in ['unexpected','flaky','skipped']): raise ValueError('Wrong rendered selection '+name)
                if road and not parent.get('restart_recovery_passed'): raise ValueError('Missing road restart '+name)
        native=reports[verification['reports']['roads']]
        if not native.get('restart_recovery_passed') or 'RoutingTemplatesOwnershipAdmissionAndRecovery' not in native['integration_cases_passed']: raise ValueError('Missing template/restart acceptance')
        regression=reports[verification['reports']['regressions']]
        if set(regression['reports'])!={'database','permissions','controls','metadata','roads','areas','saved-native','workflow-root','workflow-subpath','lifecycle','ci','packaging'}: raise ValueError('Missing scoped regression gate')
        if a.transfer:
            if verification.get('template_transfer_enabled') is not True: raise ValueError('Transfer capability gate missing')
            if verification.get('transfer_schema_cases') != 18: raise ValueError('Transfer schema gate missing')
            if len(reports[verification['reports']['metadata-editor']]['integration_cases_passed']) != 15: raise ValueError('Area metadata transfer regression missing')
            road = reports[verification['reports']['roads']]
            native = ((ROOT/verification['reports']['roads']).parent/'native-integration.stdout').read_text()
            if not road.get('restart_recovery_passed') or 'CorrectionTemplateTransferAndAdmission' not in road['integration_cases_passed']: raise ValueError('Transfer/restart gate missing')
            for action in ['import','correction']:
                for first in ['retirement','write']:
                    if '--- PASS: TestNativeRoads/CorrectionTemplateTransferAndAdmission/'+action+'/'+first+'_first (' not in native: raise ValueError('Transfer serialization gate missing')
        if a.curved_trace:
            if verification.get('curved_trace_review_enabled') is not True or 'NativeCurvedBindingCorrectionAndRecovery' not in road['integration_cases_passed']: raise ValueError('Native curve correction gate missing')
            if '--- PASS: TestReviewedCurvedTraceInterior (' not in ((ROOT/verification['reports']['roads']).parent/'unit-contracts.stdout').read_text(): raise ValueError('Curved trace unit gate missing')
        for n in ['docs/development/COMMON-PITFALLS.md','docs/development/METADATA-EDITOR.md','docs/development/TELEMETRY.md','docs/development/CLEANUP.md','docs/development/DATABASE.md','phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/HumanResponsibility/human-responsibility.md','phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/HumanResponsibility/checklist.md',*[str(p.relative_to(ROOT)) for p in Path(__file__).parent.glob('*.py')]]: inputs[n]=sha(ROOT/n)
        if a.transfer: inputs['docs/development/METADATA-CORRECTIONS.md'] = sha(ROOT/'docs/development/METADATA-CORRECTIONS.md')
        state=json.loads((ROOT/'execution/STATE.json').read_text()); cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text()); tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
        previous_state=json.loads((base/'inputs/execution/STATE.json').read_text()); previous_cp=json.loads((base/'inputs/execution/CHECKPOINT.json').read_text())
        if {n:v['status'] for n,v in state['scenarios'].items()}!={n:v['status'] for n,v in previous_state['scenarios'].items()} or cp['active_release']!=previous_cp['active_release'] or cp['active_resources']!=previous_cp['active_resources']: raise ValueError('Scenario/release/resource drift')
        for n,h in before['preserved_uploads_supplement'].items():
            if sha(ROOT/n)!=h: raise ValueError('Upload/supplement drift '+n)
        for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
            if sha(ROOT/n)!=before['inputs_sha256'][n]: raise ValueError('Original source drift '+n)
        now=dt.datetime.now(dt.timezone.utc).isoformat(); pending=[]; target=None
        for group in ['work_packages','scenarios']:
            for wid,row in state[group].items():
                if not supported(row) or not row.get('evidence_path'): continue
                p=ROOT/row['evidence_path']; m=json.loads(p.read_text())
                if sha(p)!=before['proofs_sha256'][row['evidence_path']]: raise ValueError('Canonical drift '+wid)
                drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h}
                extra={}
                for folder in ['internal/roads/','internal/platform/database/','internal/platform/httpapi/']:
                    if 'scripts/dev/ci.py' in m['inputs_sha256'] or any(n.startswith(folder) for n in m['inputs_sha256']):
                        extra.update({n:h for n,h in inputs.items() if n.startswith(folder) and n.endswith(('.go','.sql')) and n not in m['inputs_sha256']})
                artifact_drift=any(sha(ROOT/v['path'])!=v['sha256'] for v in m['artifacts'])
                if not drift and not extra and not artifact_drift and wid!=owning_id: continue
                for n,v in drift.items():
                    previous=old(n,v['before'])
                    if inputs.get(n)!=v['after']: raise ValueError('Untested changed input '+n)
                    diff=out/'diffs'/(n+'.diff')
                    if not diff.exists():
                        diff.parent.mkdir(parents=True,exist_ok=True)
                        diff.write_text(''.join(difflib.unified_diff(previous.read_text().splitlines(True),(ROOT/n).read_text().splitlines(True),fromfile=n+' previous',tofile=n+' current')))
                kept=[]
                for item in m['artifacts']:
                    q=ROOT/item['path']
                    if sha(q)!=item['sha256']: q=old(item['path'],item['sha256'])
                    kept.append(dict(path=str(q.relative_to(ROOT)),sha256=item['sha256']))
                backup=base/'proofs'/row['evidence_path']
                if sha(backup)!=before['proofs_sha256'][row['evidence_path']]: raise ValueError('Previous proof drift '+wid)
                receipt=out/(wid+'-continuation.json')
                write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),changed_inputs=drift,added_dependency_closure=extra,scope=NOTE,reports=list(reports)))
                updated={**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**extra},'artifacts':[*kept,dict(path=str(backup.relative_to(ROOT)),sha256=sha(backup)),dict(path=str(receipt.relative_to(ROOT)),sha256=sha(receipt))],'limitations':[*m['limitations'],NOTE]}
                pending.append((group,row,p,updated))
                if wid==owning_id: target=updated
        if target is None: raise ValueError('Missing owning proof')
        for folder in [base,out]:
            for p in folder.rglob('*'):
                if p.is_file(): artifacts[str(p.relative_to(ROOT))]=sha(p)
        retained=json.loads((base/'retained-attempts.json').read_text())
        for n,h in retained['artifacts_sha256'].items():
            if sha(ROOT/n)!=h: raise ValueError('Retained attempt drift '+n)
            artifacts[n]=h
        target.update(scope=target['scope']+' '+NOTE,command=[sys.executable,*sys.argv],inputs_sha256={**target['inputs_sha256'],**inputs},artifacts=[dict(path=n,sha256=h) for n,h in sorted({**{v['path']:v['sha256'] for v in target['artifacts']},**artifacts}.items())])
        for _,_,_,m in pending:
            if issues:=audit_manifest(files,m): raise ValueError(str(issues))
        if any(sha(ROOT/n)!=h for n,h in inputs.items()): raise ValueError('Source drift before recording')
        writes=True
        for group,row,p,m in pending:
            write(p,m)
            if group=='work_packages' or 'input_sha256' in row: row['input_sha256']=m['inputs_sha256']
        refs=dict(status='verified',scope=NOTE,verification=str(a.verification.resolve().relative_to(ROOT)),manifest='evidence/P10/'+owning_id+'/manifest.json',receipt=str((out/'receipt.json').relative_to(ROOT)),http_template_capability_enabled=a.http)
        if a.transfer:
            refs.pop('http_template_capability_enabled')
            refs['template_transfer_enabled'] = True
        state[field]=cp[field]=refs
        state['work_packages'][owning_id][field]=refs
        work=next(w for w in tracker['work_packages'] if w['id']==owning_id);work[field]=refs;work['last_validated_at_utc']=now
        if a.transfer:
            row = state['work_packages'][owning_id]
            row['scope'] += ' ' + NOTE
            row['last_validated_at_utc'] = now
            work['execution_note'] += ' ' + NOTE
            for entry in [row.get('maps_implementation', {}), work.get('maps_implementation', {})]:
                entry['scope'] += ' ' + NOTE
                entry['verified_at_utc'] = now
            state['active_unit_id'], state['current_work_package_id'] = 'OG22', owning_id
        if a.http:
            unavailable = 'Routing templates remain explicitly unavailable.'
            enabled = 'Routing-owned optional template HTTP/schema-builder integration is verified in selected desktop/root/subpath scope, including exact pins, typed forms, retirement, retry and authority failures.'
            row = state['work_packages']['P10-W03']
            row['scope'] = row['scope'].replace(unavailable, enabled)
            row['last_validated_at_utc'] = now
            for entry in [row.get('maps_implementation', {}), work.get('maps_implementation', {})]:
                if 'scope' in entry: entry['scope'] = entry['scope'].replace(unavailable, enabled)
                entry['verified_at_utc'] = now
            work['execution_note'] = work['execution_note'].replace(unavailable, enabled)
        state['updated_at_utc']=cp['updated_at_utc']=now;cp['next_safe_action']=NEXT
        for n,d in [('execution/STATE.json',state),('execution/CHECKPOINT.json',cp),('docs/implementation-plan/PLAN-TRACKER.json',tracker)]:write(ROOT/n,d)
        write(out/'receipt.json',dict(status='passed',scope=NOTE,reports=list(reports),canonical_writes_started=True,refreshed_predecessor_proofs=len(pending),new_rendered_template_acceptance=a.http))
        print(json.dumps(dict(status='passed',evidence=str((out/'receipt.json').relative_to(ROOT)),refreshed=len(pending))))
    except Exception as e:
        write(out/'failure.json',dict(status='failed',error=type(e).__name__+': '+str(e),canonical_writes_started=writes))
        raise

if __name__=='__main__': main()
