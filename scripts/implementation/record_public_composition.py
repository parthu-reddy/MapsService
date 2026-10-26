#!/usr/bin/env python3
"""Record scoped public composition/actual pilot with preserved historical proofs."""
from pathlib import Path
import argparse,copy,datetime as dt,difflib,json,os,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/testing'))
from audit_prerequisites import ObservedFiles
sys.path.insert(0,str(ROOT/'scripts/implementation'))
from review_maps_core import audit_manifest,supported
from fixture_diagnostics import stage_event

SCOPE=('Verified bounded configured public postal/canonical-feature integration: explicit postal release and exact bounded binary-geometry read-model/graph descriptors; same immutable graph/tile/search/postal context, live model drift/row quota/descriptor guards, PIN and coordinate search dispatch, normal rendered PIN-to-boundary/corners/style/retry/source-detail, opaque postal pagination after actual process restart and current revocation at root/subpath Chromium/Firefox. Separate actual 12 MB Bengaluru native tile/routing/search pilot, all-tile/source checkpoints and fresh search-dump restore pass. Source research is complete with unresolved exact-version postal provenance/terms/quality and HTTP 403 download blockers. No source admission, national/full cartography/coastline/India coverage, private/identity/publishing/review product, distributed/operator/device/production/full original/whole-unit acceptance.')
HISTORY=('Reviewed source continuation retains exact original manifest/source bytes, commands, results and limitations. Current public composition/pilot evidence is separate; historical commands and architecture are not re-executed or promoted. Original scenario/work statuses and dependency graph remain unchanged.')
REVIEW={
 'Makefile':'Add independent repeatable public-composition/actual-region tooling targets; preserve existing commands.',
 'PROGRESS.md':'Record the verified scoped public composition and actual pilot, source research blockers and next authorised work.',
 'phased-plan/README.md':'Index the scoped continuation without changing phase/dependency/acceptance scope.',
 'docs/development/COMMON-PITFALLS.md':'Record browser-launch/search-pin observations and the postal-key lifecycle correction under existing entries; add the observed literal filename pitfall CP-031.',
 'docs/development/TELEMETRY.md':'Document finite correlated safe public postal diagnostics and measured actual-native tooling.',
 'docs/development/RELEASE-POOLS.md':'Document exact postal startup/pin/bounded read model and source-detail behavior, with source/private limitations.',
 'docs/development/NATIVE-ENGINE-JOBS.md':'Document the separate actual pilot and strict reuse; retain durable synthetic-only policies.',
 'config/public-release.example.json':'Require an explicit independent postal release in configured startup.',
 'internal/postal/binding.go':'Bind complete bounded public read model, exact EWKB and completed graph context.',
 'internal/releasepool/pool.go':'Negotiate optional exact-bound postal service, retain mandatory three-service contract, readiness and close/drain ownership.',
 'internal/releasepool/http.go':'Probe/advertise only configured public services under one current release and existing transport fences.',
 'internal/releasepool/pool_test.go':'Add distinct optional-service admission/negotiation/drain checks with existing registry helpers.',
 'internal/releasesearch/adapter.go':'Delegate PIN/coordinate dispatch to the exact verified public postal store; preserve typed-nil unavailable semantics.',
 'internal/releasestartup/config.go':'Require explicit postal release configuration without enabling production.',
 'internal/releasestartup/config_test.go':'Extend existing invalid-configuration coverage for the required postal release.',
 'internal/releasestartup/start.go':'Construct/verify postal adapter and search dispatch before ordinary host activation; derive a purpose-separated persistent postal cursor key from the configured private root.',
 'internal/releasepool/composition_native_integration_test.go':'Extend existing owned actual-engine fixture with independently authored postal geometry, real exact graph builder, descriptor/drift/quota/dispatch guards; retain previous native assertions.',
 'internal/releasepool/composition_startup_integration_test.go':'Supply explicit fixture postal release and replay an actual opaque neighbor cursor after process restart; preserve startup/refusal assertions.',
 'apps/web/src/map/PostalExplorer.tsx':'Reuse existing explorer controls, validation and rendering through the optional pinned public transport.',
 'apps/web/src/map/Workspace.tsx':'Expose configured public postal explorer/PIN handoff and explicit canonical source detail without mounting private operations.',
 'apps/web/src/map/postal.ts':'Reuse bounded public JSON/credential-free same-pin postal transport and retain domain validation.',
 'apps/web/src/map/release.ts':'Validate optional exact same-origin postal service, retain three-service clients and first-pin semantics.',
 'tests/e2e/releasepool/workspace-live.spec.ts':'Extend the same live journey with source detail, PIN handoff, corner/style/retry and revocation assertions.',
 'tests/map/release.test.mjs':'Extend current transport/invalid-context tests with optional postal origin/release/absence cases.'}
for owner in ['03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback','03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality','04_MapAndSpatialFeatures/OG11_PostalBoundaryExplorer','04_MapAndSpatialFeatures/OG09_MapExperienceAndFeatureInspection','01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights']:
    for name in ['plan.md','checklist.md','validation.md','implementation.md']:
        REVIEW['phased-plan/'+owner+'/'+name]='Record actual scoped implementation/coverage/evidence and remaining acceptance without changing original scenario procedures.'
for name in ['checklist.md','human-responsibility.md']:
    REVIEW['phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/'+name]='Record user-reopened research, existing receipts, current primary-source findings and exact remaining source-publication inputs.'

def write(p,d):
    p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.pending');tmp.write_text(json.dumps(d,indent=2)+'\n');os.replace(tmp,p)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ['baseline','root','subpath','shared','region','region-verification','research','preservation']:ap.add_argument('--'+n,type=Path,required=True)
    ap.add_argument('--apply',action='store_true');a=ap.parse_args();base=a.baseline.resolve();before=json.loads((base/'baseline.json').read_text())
    stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P13/public-composition-recording'/stamp;out.mkdir(parents=True)
    files=ObservedFiles(ROOT);inputs={};artifacts={};accepted={};clock=time.monotonic();report=dict(status='failed',errors=[],scope=SCOPE,production_ready=False,command=[sys.executable,*sys.argv])
    (out/'recorder.py.snapshot').write_bytes(Path(__file__).read_bytes())
    def emit(stage,event,**kw):
        if stage_event(out,stamp,stage,event,operation='public_composition_recording',**kw):raise ValueError('diagnostic_sink_failed')
    def rel(p):return str(p.resolve().relative_to(ROOT))
    def artifact(p,want=None):
        n=rel(p);h=files.sha(n)
        if want is not None and h!=want:raise ValueError('artifact drift '+n)
        artifacts[n]=h
    def accept(p,metadata=False):
        p=p.resolve();n=rel(p)
        if n in accepted:return accepted[n]
        d=json.loads(p.read_text())
        if d.get('errors') or not(d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_') or metadata and d.get('status')=='completed'):raise ValueError('unpassed current report '+n)
        accepted[n]=d;artifact(p)
        for name,h in d.get('inputs_sha256',{}).items():
            if files.sha(name)!=h or name in inputs and inputs[name]!=h:raise ValueError('current input drift '+name)
            inputs[name]=h
        for name,h in d.get('artifacts_sha256',{}).items():artifact(p.parent/name,h)
        for name,h in d.get('runtime_artifacts_sha256',{}).items():artifact(ROOT/name,h)
        for child in d.get('reports',{}).values():accept(ROOT/child)
        if d.get('ci_evidence'):accept(ROOT/d['ci_evidence'])
        return d
    try:
        emit('current_report_closures','started')
        root,sub=accept(a.root),accept(a.subpath);shared=accept(a.shared);region=accept(a.region);verify=accept(a.region_verification);research=accept(a.research,True);preservation=accept(a.preservation)
        for d,hosting in [(root,'/'),(sub,'/maps-service/')]:
            if not d['selection'].get('startup') or d['selection']['base']!=hosting or set(d['selection']['projects'])!={'chromium-desktop','firefox-desktop'} or d['stats']['expected']!=2 or any(d['stats'].get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('incomplete normal-process browser matrix')
        if shared['selection']['shared'] is not True or set(shared['reports'])!={'synthetic','foundation','shared'}:raise ValueError('incomplete shared gates')
        if len(region['routing']['routes'])!=3 or len(region['search']['canaries'])!=3 or verify['tiles']['tiles']!=60 or len(verify['restored']['canaries'])!=3:raise ValueError('incomplete actual-region checks')
        if not preservation['files'] or not all(x['preserved'] for x in preservation['files']):raise ValueError('upload preservation failed')
        source=ROOT/region['source']['path'];artifact(source,region['source']['sha256'])
        # The enclosing first pilot stays failed; independently completed stages
        # and exact original snapshots are retained as historical artifacts.
        if region.get('build_reuse'):
            old=ROOT/region['build_reuse']['report'];artifact(old,region['build_reuse']['sha256'])
            for p in old.parent.rglob('*'):
                if p.is_file():artifact(p)
        artifact(base/'baseline.json')
        preparation=ROOT/'evidence/P13/public-composition-recording/20261026T002718.745028Z'
        for p in preparation.rglob('*'):
            if p.is_file():artifact(p)
        artifact(base/'supplement-preservation.json')
        for name in ['literal-filename-control.json','stale-recorder-control.json','stale-recorder-control.stdout','stale-recorder-control.stderr','recorder-syntax-failure.json','visual-review.json']:
            artifact(base/name)
        supplement=json.loads((base/'supplement-preservation.json').read_text())
        if supplement['status']!='passed':raise ValueError('supplement preservation failed')
        for row in supplement['files']:artifact(ROOT/row['path'],row['sha256'])
        for p in a.research.resolve().parent.rglob('*'):
            if p.is_file():artifact(p)
        # Preserve all first failed and superseded composition attempts separately.
        for p in (ROOT/'evidence/P13/release-composition-runs').glob('*/report.json'):
            if p.parent.name>=before['run_id'] and p.resolve() not in [a.root.resolve(),a.subpath.resolve()]:
                artifact(p)
                for q in p.parent.rglob('*'):
                    if q.is_file():artifact(q)
        emit('current_report_closures','completed',reports=len(accepted))
        current_paths=[Path(__file__),ROOT/'scripts/implementation/finalize_public_composition.py',ROOT/'scripts/implementation/probe_real_region.py',ROOT/'scripts/implementation/verify_real_region.py',ROOT/'scripts/sources/real_region_oracle.py',ROOT/'scripts/sources/review_public_metadata.py',ROOT/'scripts/technology/real_region_native.py',ROOT/'experiments/P02/verify-real-region.mjs',ROOT/'apps/web/src/map/CanonicalFeature.tsx',ROOT/'internal/releasepostal/adapter.go',ROOT/'internal/postal/binding.go',ROOT/'phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/source-admission-research-2026-10-26.md']
        current_paths += [ROOT/n for n in REVIEW if (ROOT/n).is_file()]
        for p in current_paths:inputs[rel(p)]=files.sha(rel(p))
        reviewed={}
        for n,old in before['inputs_sha256'].items():
            new=files.sha(n)
            if new==old:continue
            # Tracker/execution are mutable coordination metadata, never promoted
            # to an old runtime input. They are preserved separately below.
            if n in ['execution/STATE.json','execution/CHECKPOINT.json','docs/implementation-plan/PLAN-TRACKER.json']:continue
            if n not in REVIEW:raise ValueError('unreviewed source delta '+n)
            snap=base/'sources'/(n+'.snapshot');artifact(snap,old)
            diff=out/'diffs'/(n+'.diff');diff.parent.mkdir(parents=True,exist_ok=True);diff.write_text(''.join(difflib.unified_diff(snap.read_text().splitlines(True),(ROOT/n).read_text().splitlines(True),fromfile=n+' before',tofile=n+' after')));artifact(diff)
            reviewed[n]=dict(before=old,after=new,snapshot=rel(snap),diff=rel(diff),review=REVIEW[n])
        state=json.loads((ROOT/'execution/STATE.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());pending=[];now=dt.datetime.now(dt.timezone.utc).isoformat()
        for group in ['work_packages','scenarios']:
            for wid,row in state[group].items():
                if not supported(row):continue
                path=ROOT/row['evidence_path'];old=json.loads(path.read_text());m=copy.deepcopy(old);delta={};moves=[]
                if files.sha(row['evidence_path'])!=before['proofs_sha256'][row['evidence_path']]:raise ValueError('pre-record canonical drift '+wid)
                for n,h in old['inputs_sha256'].items():
                    current=files.sha(n)
                    if current==h:continue
                    if n not in reviewed or reviewed[n]['before']!=h:raise ValueError('unreviewed proof delta '+n)
                    delta[n]=reviewed[n];m['inputs_sha256'][n]=current
                for entry in m['artifacts']:
                    n=entry['path'];h=entry['sha256']
                    if n in before['proofs_sha256']:
                        snap=base/'proofs'/(n+'.snapshot');artifact(snap,h);entry['path']=rel(snap);moves.append(n)
                    elif n in delta:
                        if delta[n]['before']!=h:raise ValueError('old source artifact mismatch')
                        entry['path']=delta[n]['snapshot']
                owning=group=='work_packages' and wid in ['P13-W03','P07-W04','P06-W04','P04-W04','P04-W05']
                if not delta and not moves and not owning:continue
                previous=base/'proofs'/(row['evidence_path']+'.snapshot');artifact(previous,before['proofs_sha256'][row['evidence_path']])
                receipt=out/(wid+'.json');write(receipt,dict(scope=HISTORY,previous_manifest=rel(previous),source_changes=delta,child_relocations=moves,historical_commands_reexecuted=False));artifact(receipt)
                m['finished_at_utc']=now;m['limitations'].append(HISTORY);m['inputs_sha256'][rel(Path(__file__))]=files.sha(rel(Path(__file__)))
                m['artifacts'] += [dict(path=rel(previous),sha256=files.sha(rel(previous))),dict(path=rel(receipt),sha256=files.sha(rel(receipt)))]
                m['artifacts'] += [dict(path=v['snapshot'],sha256=v['before']) for v in delta.values()]
                if owning:
                    m['scope']='Existing original bounded proof retained; current scoped continuation: '+SCOPE;m['limitations'].append(SCOPE);m['inputs_sha256'].update(inputs)
                    m['artifacts'] += [dict(path=n,sha256=h) for n,h in artifacts.items()]
                m['artifacts']=list({v['path']:v for v in m['artifacts']}.values());pending.append((wid,row,path,m))
        emit('canonical_closures','started',proofs=len(pending))
        for i,(wid,row,path,m) in enumerate(pending,1):
            if errors:=audit_manifest(files,m):raise ValueError(wid+': '+str(errors))
            if i%25==0:emit('canonical_closures','progress',proofs_checked=i)
        emit('canonical_closures','completed',proofs_checked=len(pending))
        if errors:=files.stable_errors():raise ValueError('unstable closure '+str(errors))
        if a.apply:
            emit('publish_reviewed_continuations','started')
            for wid,row,path,m in pending:
                write(path,m)
                if 'input_sha256' in row or wid.startswith('P') and '-W' in wid:row['input_sha256']=m['inputs_sha256'];row['last_validated_at_utc']=now
                if wid in [x['id'] for x in tracker['work_packages']]:
                    w=next(x for x in tracker['work_packages'] if x['id']==wid)
                    if wid in ['P13-W03','P07-W04','P06-W04','P04-W04','P04-W05']:
                        w.setdefault('continuations',{})['public_postal_composition']=dict(scope=SCOPE,evidence_path=row['evidence_path'])
            evidence=dict(status='verified',scope=SCOPE,root=rel(a.root),subpath=rel(a.subpath),shared=rel(a.shared),actual_region=rel(a.region),actual_region_verification=rel(a.region_verification),research=rel(a.research),preservation=rel(a.preservation),recording=rel(out/'report.json'))
            state['public_postal_composition']=cp['public_postal_composition']=evidence
            state['actual_region_pilot']=dict(status='verified_bounded',report=rel(a.region),verification=rel(a.region_verification),production_admitted=False,published=False)
            state['source_admission_research']=dict(status='completed_with_unresolved_gates',report=rel(a.research),production_admitted=False)
            for gate in ['G-POSTAL-SOURCE','G-DATA-RIGHTS']:
                state['external_gates'][gate].setdefault('evidence',[]).append(rel(a.research))
                state['external_gates'][gate]['current_research_note']='User-reopened research completed 26 October: current catalogue/licence evidence retained; exact-version binding, quality/applicability and official directory download 403 remain unresolved. Gate stays open.'
            for item in state['human_responsibilities']:
                if item['unit_id']=='OG02':item.update(status='open',reason='Current user-reopened source research completed; exact publisher/version/effective-date/terms binding remains missing. Direct official download returned HTTP 403. Required outputs are documented; prior uploaded resources remain received.')
            follow=state['postal_source_followup'];follow.update(status='research_reopened_exact_version_blocked',current_human_action_requested=True,current_research=rel(a.research),directory='Existing CSV receipt remains fulfilled. Official locator found; direct download returned 403; exact-version binding is missing.')
            cp['postal_source_followup']=copy.deepcopy(follow)
            state.update(active_unit_id='OG07',current_work_package_id='P13-W03',updated_at_utc=now);cp.update(current_task_id='P13-W03',updated_at_utc=now,next_safe_action='Continue dependency-ready maps publication/upgrade-review and real-source adapter engineering; exact postal provenance/terms, source quality/coastline/approved coverage and national resource/operator gates remain open. Public postal/source-feature composition and actual bounded Bengaluru pipeline are verified. Identity/private work stays deferred.')
            for n,d in [('execution/STATE.json',state),('execution/CHECKPOINT.json',cp),('docs/implementation-plan/PLAN-TRACKER.json',tracker)]:write(ROOT/n,d)
        report.update(status='passed' if a.apply else 'prepared_not_applied',canonical_continuations=len(pending),reviewed_source_changes=reviewed,reports=list(accepted),inputs_sha256=inputs,recorded_artifacts_sha256={n:files.sha(n) for n in artifacts},artifacts_sha256={str(p.relative_to(out)):files.sha(rel(p)) for p in out.rglob('*') if p.is_file()},elapsed_seconds=time.monotonic()-clock)
    except Exception as error:report['errors'].append(type(error).__name__+': '+str(error))
    write(out/'report.json',report);print(json.dumps(dict(status=report['status'],report=rel(out/'report.json'),canonical_continuations=report.get('canonical_continuations'),errors=report['errors'])),flush=True)
    return report['status'] not in ['passed','prepared_not_applied']
if __name__=='__main__':raise SystemExit(main())
