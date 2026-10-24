#!/usr/bin/env python3
"""Record a scoped live inspection continuation without inventing historical runs."""
from pathlib import Path
import argparse, datetime as dt, difflib, hashlib, json, shutil, sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/implementation'))
from review_maps_core import Files, audit_manifest, supported
sys.path.insert(0, str(ROOT/'scripts/savedselection'))
from regress import binary_paths

FILES = Files(ROOT)
NOTE = ('Verified opt-in P10-W05 calculated-route and persisted saved-path public-road metadata inspection, '
        'with separate current saved-path private notes. Exact accepted native calculations and configured catalogue '
        'pins are verified without recalculation. Persisted path projection reacquires current route authority, '
        'refuses changed snapshots and holds authority through native verification and bounded public metadata reads. '
        'Public records/private notes retain separate targets, scopes and signed cursors. Exact decimal tokens, '
        'contradictory provenance, publication withdrawal, revoked/archived/historical refusal, replacement clearing, '
        'late-response fencing and database/process restart pass in tiny fixed-principal fixtures. '
        'Product handlers remain unmounted. Explicit map-section composition, multi-catalogue/profile deployment, '
        'authenticated product, full original/source/India/operator/device/production acceptance remain open.')
CONTEXT = ('Scoped persisted-path enrichment continuation with exact pre-edit source snapshots and current affected '
           'native/browser/restart/domain/CI/lifecycle/packaging proof. Prior shared matrices retain historical scope; '
           'no new historical execution or full scenario pass is inferred. Two existing affected journeys run across '
           'five configurations and both bases, plus four existing workflow checks. Unchanged prerequisites are reused '
           'only after complete input/artifact/binary checks. Public-road and private-note budgets and authority remain '
           'separate. Original sources, scenario outcomes, uploads, active resources and independent slices are preserved.')
NEXT = ('Continue P10-W05 / OG22 explicit map road-section metadata inspection with current section/road authority, '
        'exact graph/profile/catalogue and selection revision pins, and explicit point/interval/ordered/whole-road '
        'matching. Do not treat arbitrary section selections as a continuous calculated path. Persisted saved-path '
        'public-road and private-note composition is verified in the owned fixture. Read owner records/common pitfalls '
        'and coverage/runtime preflight first. Keep identity/session and source/language/corpus follow-up deferred; '
        'full original/source/India/operator/device/production acceptance remains open.')

def sha(path):
    return FILES.sha(str(path.resolve().relative_to(ROOT)))

def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    # Preserve every field/hash while keeping canonical proofs within the existing
    # packaging limit. Prior exact bytes remain in immutable baseline snapshots.
    formatting = dict(separators=(',', ':')) if path.name == 'manifest.json' else dict(indent=2)
    path.write_text(json.dumps(value, ensure_ascii=True, **formatting)+'\n')

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--sections', action='store_true'); ap.add_argument('--routes', type=Path)
    for name in ['baseline', 'matrix', 'regressions', 'visual', 'models']:
        ap.add_argument('--'+name, required=True, type=Path)
    a = ap.parse_args()
    global NOTE, CONTEXT, NEXT
    if a.sections:
        NOTE = ('Verified opt-in P10-W05 explicit current map-section metadata inspection in addition to calculated/persisted native paths and separate private saved notes. Current section/road authority is held through exact configured catalogue/revision verification and bounded public metadata projection. Point, partial interval, ordered/repeated and disconnected whole-road selections retain their own semantics and road_selection occurrences, without being treated as calculated paths. Exact values, independent contradictory sources, directional/physical/grade identity, clearing/cancellation/denial, signed target/revision pins and real database/process restart pass in owned fixed-principal fixtures. Product handlers remain unmounted. Multi-catalogue/profile deployment and full original/authenticated/source/India/operator/device/production acceptance remain open.')
        CONTEXT = ('Scoped map-section continuation with exact pre-edit sources, existing selector/native/restart and current affected calculated/persisted-path/browser/workflow/CI/lifecycle/packaging proof. Prior shared matrices retain historical scope. Sixty selector executions and twenty route executions across five projects/two bases plus four existing workflow checks; unchanged prerequisites reused only after complete input/artifact/binary checks. Fixture publication is pre-seeded, not a rendered publisher journey. Original sources/scenarios/uploads/releases/resources and independent slices are preserved.')
        NEXT = ('Continue P10-W03 / OG19 live road-section metadata authoring and separate publisher actions, reusing the existing generic area editor/value contracts with exact current road/section revision/catalogue authority. Current useMetadata and METADATA-EDITOR.md remain area-only; road PutMetadata/PublishMetadata domain methods and selection/inspection prerequisites already exist. Read owning plan/checklist/validation, exact maps prerequisites, common pitfalls and mandatory coverage/runtime preflight. Keep default product mounts and identity/session integration deferred; full original/authenticated/source/India/operator/device/production acceptance remains open.')
    base = a.baseline.resolve()
    out = ROOT/'evidence/P10/live-enrichment-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out.mkdir(parents=True)
    baseline = json.loads((base/'baseline.json').read_text())
    reports, inputs, artifacts, browsers = {}, {}, {}, {}
    # This invocation is current proof of the recorder itself. Register its
    # starting bytes before comparing predecessor inputs, then refuse drift.
    recorder_input = str(Path(__file__).resolve().relative_to(ROOT))
    recorder_sha = sha(Path(__file__))
    inputs[recorder_input] = recorder_sha

    def accept(path):
        path = path.resolve(); rel = str(path.relative_to(ROOT))
        if rel in reports: return reports[rel]
        d = json.loads(path.read_text())
        if d.get('errors') or not (d.get('status') == 'passed' or d.get('passed') is True or str(d.get('outcome', '')).startswith('passed_')):
            raise ValueError('Unpassed report '+rel)
        reports[rel] = d; artifacts[rel] = sha(path)
        for n, h in d.get('inputs_sha256', {}).items():
            if sha(ROOT/n) != h or n in inputs and inputs[n] != h: raise ValueError('Input drift/skew '+rel+' '+n)
            inputs[n] = h
        for n, h in d.get('artifacts_sha256', {}).items():
            p = (path.parent/n).resolve()
            if sha(p) != h: raise ValueError('Artifact drift '+str(p))
            artifacts[str(p.relative_to(ROOT))] = h
        for p, h in binary_paths(path, d).items():
            if sha(p) != h: raise ValueError('Native binary drift '+str(p))
            artifacts[str(p.relative_to(ROOT))] = h
        if 'stats' in d:
            if any(d['stats'].get(k) for k in ['unexpected', 'skipped', 'flaky']): raise ValueError('Incomplete browser '+rel)
            browsers[rel] = d['stats']['expected']
        nested = d.get('reports', {}); nested = nested if isinstance(nested, dict) else {}
        for n in [d.get('browser_report'), d.get('ci_evidence'), *d.get('browser_reports', []), *nested.values()]:
            if n: accept(ROOT/(n if n.endswith('/report.json') else n+'/report.json'))
        return d

    matrix = accept(a.matrix); reg = accept(a.regressions); accept(a.models)
    if (base/'checks.json').exists(): accept(base/'checks.json')
    if (base/'tooling.json').exists(): accept(base/'tooling.json')
    if (base/'recorder-tooling.json').exists(): accept(base/'recorder-tooling.json')
    if a.sections:
        if not a.routes: raise ValueError('--sections requires current --routes proof')
        routes = accept(a.routes)
        if set(matrix.get('reports',{})) != {'root','subpath'}: raise ValueError('Missing section prefixes')
        for n in matrix['reports'].values():
            parent=reports[n]; child=reports[parent['browser_report']]
            if len(parent.get('integration_cases_passed',[]))!=25 or not parent.get('restart_recovery_passed') or child['stats']['expected']!=30 or len(child['selection']['projects'])!=5: raise ValueError('Missing section/browser/restart gate')
        if not routes.get('saved_selection_restart_passed') or routes.get('profile_corpus_cases')!=90: raise ValueError('Missing current path regression')
        if len(routes.get('browser_reports',[]))!=2: raise ValueError('Missing route prefixes')
        for n in routes['browser_reports']:
            child=reports[n]
            if child['stats']['expected']!=10 or len(child['selection']['projects'])!=5 or not child['selection']['grep']: raise ValueError('Missing affected path inventory')
    else:
        if not matrix.get('saved_selection_restart_passed') or matrix.get('profile_corpus_cases') != 90 or len(matrix.get('browser_reports', [])) != 2:
            raise ValueError('Missing native/restart/legality gate')
        for n in matrix['browser_reports']:
            child = reports[n]
            if child['stats']['expected'] != 10 or len(child['selection']['projects']) != 5 or not child['selection']['grep']:
                raise ValueError('Missing affected inspection inventory')
    required = {'database','permissions','controls','metadata','roads','areas','saved-native','workflow-root','workflow-subpath','lifecycle','ci','packaging'}
    if set(reg['reports']) != required: raise ValueError('Missing regression gate')
    saved = reports[reg['reports']['saved-native']]
    if len(saved['integration_cases_passed']) != 15 or not saved['restart_recovery_passed']: raise ValueError('Missing owning native gate')
    for name in ['workflow-root', 'workflow-subpath']:
        child = reports[reports[reg['reports'][name]]['browser_report']]
        if child['stats']['expected'] != 2: raise ValueError('Missing workflow check')
    runtime = routes if a.sections else matrix
    for field in ['candidate_files_sha256', 'binary_sha256']:
        for n, h in runtime[field].items():
            p = ROOT/runtime['runtime_directory']/n
            if sha(p) != h: raise ValueError('Native fixture drift '+n)
            artifacts[str(p.relative_to(ROOT))] = h
    visual = json.loads(a.visual.read_text())
    if visual['status'] != 'passed' or len(visual['reviewed_images']) < 3: raise ValueError('Missing visual review')
    artifacts[str(a.visual.resolve().relative_to(ROOT))] = sha(a.visual)
    for n,h in visual['artifacts_sha256'].items():
        if sha(ROOT/n) != h: raise ValueError('Visual drift '+n)
        artifacts[n] = h
    state = json.loads((ROOT/'execution/STATE.json').read_text())
    cp = json.loads((ROOT/'execution/CHECKPOINT.json').read_text())
    tracker = json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
    preserved = json.loads((base/'preservation.json').read_text())
    if {k:v['status'] for k,v in state['scenarios'].items()} != preserved['scenario_statuses'] or cp['active_release'] != preserved['active_release'] or cp['active_resources'] != preserved['active_resources']:
        raise ValueError('Original scenario/resource/release drift')
    for n,h in {**preserved['inputs_sha256'], **preserved['uploads_sha256']}.items():
        if sha(ROOT/n) != h: raise ValueError('Source/upload drift '+n)
    # Section matrices delegate run clocks to their accepted native children.
    # Use a recorded child timestamp, and validate it before predecessor audits.
    started = min(reports[n]['started_at_utc'] for n in matrix['reports'].values()) if a.sections else matrix['started_at_utc']
    if dt.datetime.fromisoformat(started).utcoffset() != dt.timedelta(0): raise ValueError('Non-UTC runtime start')
    now = dt.datetime.now(dt.timezone.utc).isoformat(); pending = []

    def previous(n,h):
        p = base/'baseline'/(n+'.snapshot')
        if sha(p) != h: raise ValueError('Missing exact prior source '+n)
        return p

    for group in ['work_packages','scenarios']:
        for wid,row in state[group].items():
            if not supported(row) or not row.get('evidence_path'): continue
            p = ROOT/row['evidence_path']; m = json.loads(p.read_text())
            if sha(p) != baseline['proofs_sha256'][row['evidence_path']]: raise ValueError('Prior proof changed '+wid)
            drift = {n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n) != h}
            extra = {}
            if 'scripts/dev/ci.py' in m['inputs_sha256'] or any(n.startswith('internal/routing/') for n in m['inputs_sha256']):
                extra = {n:h for n,h in inputs.items() if n.endswith('.go') and n.startswith(('internal/routeinspection/','internal/roadnative/','internal/routing/')) and n not in m['inputs_sha256']}
            if not drift and not extra: continue
            for n,v in drift.items():
                old = previous(n,v['before'])
                if inputs.get(n) != v['after']:
                    if n not in {'docs/development/COMMON-PITFALLS.md','docs/development/METADATA-ENRICHMENT.md'}: raise ValueError('Untested changed input '+n)
                    inputs[n] = v['after']
                diff = out/'diffs'/(n+'.diff')
                if not diff.exists():
                    diff.parent.mkdir(parents=True,exist_ok=True)
                    diff.write_text(''.join(difflib.unified_diff(old.read_text().splitlines(True),(ROOT/n).read_text().splitlines(True),fromfile=n+' previous',tofile=n+' current')))
                    artifacts[str(diff.relative_to(ROOT))] = sha(diff)
            kept = []
            for item in m['artifacts']:
                q = ROOT/item['path']
                if sha(q) != item['sha256']: q = previous(item['path'],item['sha256'])
                kept.append(dict(path=str(q.relative_to(ROOT)),sha256=item['sha256']))
            backup = out/'previous-proofs'/group/wid/'manifest.json'
            backup.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(p,backup)
            receipt = out/(wid+'-continuation.json')
            write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),changed_inputs=drift,added_dependency_closure=extra,scope=CONTEXT,reports=list(reports)))
            updated = {**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**extra},'artifacts':[*kept,*[dict(path=str(q.relative_to(ROOT)),sha256=sha(q)) for q in [backup,receipt]]],'limitations':[*m['limitations'],CONTEXT]}
            if errors := audit_manifest(FILES,updated): raise ValueError(wid+str(errors))
            pending.append((group,row,p,updated))
    # Retain the entire old W05 proof and artifacts, including exact historical
    # bytes for artifacts that were source files rather than immutable snapshots.
    prior = base/'proofs/evidence/P10/P10-W05/manifest.json'
    artifacts[str(prior.relative_to(ROOT))] = sha(prior)
    for item in json.loads(prior.read_text())['artifacts']:
        p = ROOT/item['path']
        if sha(p) != item['sha256']: p = previous(item['path'],item['sha256'])
        artifacts[str(p.relative_to(ROOT))] = item['sha256']
    for p in base.rglob('*'):
        if p.is_file(): artifacts[str(p.relative_to(ROOT))] = sha(p)
    # First failures remain failed evidence, never acceptance children. Bind the
    # retained logs, source snapshots, screenshots/traces and failed summaries.
    for parent in ['directions-runs', 'directions-browser']:
        for folder in (ROOT/'evidence/P09'/parent).iterdir():
            if folder.is_dir() and base.name <= folder.name <= a.matrix.parent.name:
                for p in folder.rglob('*'):
                    if p.is_file() and p.name != '.DS_Store': artifacts[str(p.relative_to(ROOT))] = sha(p)
    retained = base/'retained-attempts.json'
    if retained.exists():
        failed = json.loads(retained.read_text())
        for n,h in failed['artifacts_sha256'].items():
            p = ROOT/n
            if sha(p) != h: raise ValueError('Retained attempt drift '+n)
            artifacts[n] = h
        artifacts[str(retained.relative_to(ROOT))] = sha(retained)
    if sha(Path(__file__)) != recorder_sha: raise ValueError('Recorder changed during execution')
    for p in [Path(__file__),ROOT/'AGENTS.md',ROOT/'docs/testing/AUTOMATION.md',ROOT/'docs/development/METADATA-ENRICHMENT.md',ROOT/'docs/development/COMMON-PITFALLS.md']:
        inputs[str(p.resolve().relative_to(ROOT))] = sha(p)
    manifest = dict(schema_version=1,id='P10-W05',status='passed',scope=NOTE,command=[sys.executable,*sys.argv],started_at_utc=started,finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=[NOTE,CONTEXT])
    if errors := audit_manifest(FILES,manifest): raise ValueError(str(errors))
    for group,row,p,m in pending:
        write(p,m)
        if group=='work_packages' or 'input_sha256' in row: row['input_sha256'] = m['inputs_sha256']
    target = ROOT/'evidence/P10/P10-W05/manifest.json'; write(target,manifest)
    maps = dict(status='verified',scope=NOTE,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
    state['work_packages']['P10-W05'].update(status='in_progress',scope=NOTE,evidence_path=str(target.relative_to(ROOT)),input_sha256=inputs,maps_implementation=maps)
    row = next(w for w in tracker['work_packages'] if w['id']=='P10-W05')
    row.update(status='in_progress',execution_note=NOTE,maps_implementation=maps,last_validated_at_utc=now)
    refs = dict(manifest=str(target.relative_to(ROOT)),matrix=str(a.matrix.resolve().relative_to(ROOT)),regressions=str(a.regressions.resolve().relative_to(ROOT)),visual=str(a.visual.resolve().relative_to(ROOT)))
    state.update(active_unit_id='OG22',current_work_package_id='P10-W05',updated_at_utc=now,live_enrichment_evidence=refs)
    cp.update(current_task_id='P10-W05',updated_at_utc=now,next_safe_action=NEXT,live_enrichment_evidence=refs)
    write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker)
    write(out/'receipt.json',dict(status='passed',scope=NOTE,reports=list(reports),refreshed_predecessor_proofs=len(pending),browser_executions=sum(browsers.values()),browser_counts=browsers,limitations=CONTEXT))
    print(json.dumps(dict(status='passed',receipt=str((out/'receipt.json').relative_to(ROOT)),browser_executions=sum(browsers.values()),refreshed=len(pending)),indent=2))

if __name__=='__main__':
    main()
