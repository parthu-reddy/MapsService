#!/usr/bin/env python3
"""Record a bounded release transport/readiness continuation without replaying history."""
from pathlib import Path
import argparse
import datetime as dt
import difflib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/implementation'))
from review_maps_core import Files, audit_manifest, supported
sys.path.insert(0, str(ROOT/'scripts/savedselection'))
from regress import binary_paths

NOTE = ('Verified bounded release-pool public tile transport: gzip negotiation and representation-specific release ETags, '
        'HEAD and conditional metadata, credential-free public CORS/preflight, single PMTiles ranges and exact If-Range '
        'against the complete release representation. Admission, cancellation, bounded buffering, old-client pins and '
        'credential isolation remain enforced. Safe correlated operation/stage/duration/cause diagnostics pass privacy '
        'checks. Actual tiny Martin/archive/assets pass at root and subpath, selected standalone Chromium release-client '
        'journeys and affected race/CI/lifecycle/packaging gates pass. Default product mounting, national/source admission, '
        'cross-service product composition, distributed retention/recovery, original scenarios and production remain open.')
HISTORY = ('Scoped P13-W03 public tile transport source continuation. Prior executed source snapshots, manifests and '
           'outcomes are preserved. Fresh affected transport/native/client and required shared gates support the current '
           'source change; this does not rerun or expand historical native/browser/full-original acceptance.')
READINESS_NOTE = ('Verified bounded release-context readiness: each new context probes its exact graph/tile/search '
                  'backends under one chain deadline and rechecks admission/review generation and current publication '
                  'before projection. Post-warm outages, revoked/readmitted/superseded sets and canceled/deadline '
                  'contexts return no-store unavailability without partial pins or fallback. Executing probes remain '
                  'counted during drain and run outside the manager lock. Correlated safe stage/cause diagnostics, '
                  'actual G1/G2 native chains with controlled transport outage/recovery, four existing Chromium '
                  'standalone-client root/subpath checks and current CI/lifecycle/packaging pass. This is point-in-time '
                  'engineering readiness; main-product composition/mounting, native tile/search breadth, distributed '
                  'retention/recovery, full original/source/India/operator/device/production acceptance remain open.')
READINESS_HISTORY = ('Scoped P13-W03 live context-readiness continuation. Prior executed source snapshots, manifests '
                     'and outcomes are preserved. Fresh affected context/readiness/native/client and shared gates '
                     'support this change; historical results are not re-executed or expanded.')

WORKSPACE_NOTE = ('Verified bounded opt-in main public workspace composition: one immutable release client owns the map, '
                  'search/detail and directions/capabilities across publication switches, style recreation and retries. '
                  'Native tile bootstrap returns exact pinned asset and TileJSON URLs; the existing asset hash/MIME '
                  'checks remain enforced. Public POST/query transport omits credentials, checks response pins, preserves '
                  'domain errors and refuses expired or mismatched releases without automatic replacement. Explicit '
                  'reload recreates the workspace and clears route/endpoint state. Eight Chromium/Firefox root/subpath '
                  'journeys use the real Go coordinator with synthetic renderer assets and retained native search/route '
                  'replay. Native tile/bootstrap transport, standalone Chromium root/subpath, current public models, '
                  'legacy style/retry and CI/lifecycle/packaging gates pass. Default product activation, combined live '
                  'native graph/tile/search rendering, postal/private composition, identity, distributed retention, '
                  'full original/source/India/operator/device/production and whole-unit acceptance remain open.')
WORKSPACE_HISTORY = ('Scoped P13-W03 opt-in main workspace source continuation. Prior executed sources/results remain '
                     'retained; fresh affected workspace/transport/native/shared checks support current source. '
                     'Historical feature matrices and native corpus proof are not re-executed or expanded.')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--workspace',action='store_true')
    for name in ['standalone-root','standalone-subpath','models','legacy']:ap.add_argument('--'+name,type=Path)
    ap.add_argument('--readiness', action='store_true', help='Record context-readiness native/client gates instead of tile transport')
    for name in ['baseline', 'native', 'root', 'subpath', 'regressions']:
        ap.add_argument('--'+name, required=True, type=Path)
    a = ap.parse_args()
    if a.workspace and a.readiness:ap.error('Select one continuation')
    note, history = (READINESS_NOTE, READINESS_HISTORY) if a.readiness else (NOTE, HISTORY)
    key = 'release_workspace' if a.workspace else 'release_readiness' if a.readiness else 'release_transport'
    if a.workspace:note,history=WORKSPACE_NOTE,WORKSPACE_HISTORY
    base = a.baseline.resolve()
    baseline = json.loads((base/'report.json').read_text())
    out = ROOT/('evidence/P13/workspace-acceptance' if a.workspace else 'evidence/P13/readiness-acceptance' if a.readiness else 'evidence/P13/transport-acceptance')/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out.mkdir(parents=True)
    files = Files(ROOT)
    inputs, artifacts, reports = {}, {}, {}
    writes = False
    def sha(p): return files.sha(str(p.resolve().relative_to(ROOT)))
    def write(p, value):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(value, **(dict(separators=(',',':')) if p.name=='manifest.json' else dict(indent=2)))+'\n')
    def old(name, expected):
        p = base/'inputs'/(name+'.snapshot' if name.endswith('.go') else name)
        if sha(p) != expected: raise ValueError('Missing prior input '+name)
        return p
    def accept(path):
        path = path.resolve(); name = str(path.relative_to(ROOT))
        if name in reports: return reports[name]
        d = json.loads(path.read_text())
        if d.get('errors') or not (d.get('status') == 'passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_')):
            raise ValueError('Unpassed child '+name)
        reports[name] = d; artifacts[name] = sha(path)
        for n,h in d['inputs_sha256'].items():
            if sha(ROOT/n) != h or n in inputs and inputs[n] != h: raise ValueError('Changed child input '+n)
            inputs[n] = h
        for n,h in d['artifacts_sha256'].items():
            p = path.parent/n
            if sha(p) != h: raise ValueError('Changed child artifact '+n)
            artifacts[str(p.resolve().relative_to(ROOT))] = h
        for p,h in binary_paths(path,d).items():
            if sha(p) != h: raise ValueError('Changed native binary')
            artifacts[str(p.relative_to(ROOT))] = h
        if path.parent.parent.name == 'pool-browser':
            runtime = ROOT/'.tools/P13/pool-browser'/path.parent.name
            for name,h in d.get('build_sha256',{}).items():
                p = runtime/name
                if sha(p) != h: raise ValueError('Changed public client build '+name)
                artifacts[str(p.relative_to(ROOT))] = h
        if path.parent.parent.name == 'map-runs':
            for name,h in d.get('build_sha256',{}).items():
                p=ROOT/name
                if sha(p)!=h:raise ValueError('Changed legacy build '+name)
                artifacts[name]=h
        if path.parent.parent.name == 'pool-native':
            p = ROOT/d['runtime_directory']/'pools.test'
            if sha(p) != d['binary_sha256']: raise ValueError('Changed native pool binary')
            artifacts[str(p.relative_to(ROOT))] = sha(p)
            for name,h in d['native_graph_files_sha256'].items():
                p = ROOT/d['graph_runtime_directory']/name
                if sha(p) != h: raise ValueError('Changed retained native graph')
                artifacts[str(p.relative_to(ROOT))] = h
        nested = d.get('reports',{})
        for name in [d.get('browser_report'), d.get('ci_evidence'), *(nested.values() if isinstance(nested,dict) else [])]:
            if name: accept(ROOT/name)
        return d
    try:
        native = accept(a.native)
        if a.readiness:
            if not native.get('native_graph_chains_passed') or not native.get('preexisting_containers_preserved'):
                raise ValueError('Missing actual native graph/readiness proof')
            expected_commands = {'unit-race', 'build-native', 'native-chains'}
            if not expected_commands <= {c['name'] for c in native['commands'] if c['exit_code'] == 0}:
                raise ValueError('Missing fresh affected race/native inventory')
            output = (a.native.parent/'unit-race.stdout').read_text()
            for name in ['TestContextReadinessChecksEveryBackendAndAdmission', 'TestContextReadinessCancellationAndDrain', 'TestContextReadinessUsesChainDeadline']:
                if '--- PASS: '+name+' (' not in output: raise ValueError('Missing readiness method '+name)
        else:
            if len(native['native-adapter_passed']) != 3 or len(native['scoped-race_passed']) < 17 or native.get('regression_reuse'):
                raise ValueError('Missing fresh native/affected race inventory')
            if not native['preservation']['originals_unchanged'] or not native['preservation']['active_unchanged']:
                raise ValueError('Native preservation incomplete')
            # Native direct assertions execute both bases in the one existing fixture.
            for name in ['TestNativeReleaseTileChainSwitchAndIsolation//', 'TestNativeReleaseTileChainSwitchAndIsolation//maps-service/']:
                if not any(v.startswith(name) for v in native['cases_passed']): raise ValueError('Missing native hosting prefix '+name)
        for path, prefix in [(a.root,'/'),(a.subpath,'/maps-service/')]:
            d = accept(path)
            if d['selection'].get('workspace',False) != a.workspace or d['selection']['projects'] != (['chromium-desktop','firefox-desktop'] if a.workspace else ['chromium-desktop']) or d['selection']['base'] != prefix or d['selection']['grep']:
                raise ValueError('Wrong browser selection')
            if d['stats']['expected'] != (4 if a.workspace else 2) or any(d['stats'].get(k) for k in ['unexpected','skipped','flaky']) or d['raw_ingress_credential_check']['public_credentials'] != 0:
                raise ValueError('Incomplete public client inventory')
        if a.workspace:
            for path,prefix in [(a.standalone_root,'/'),(a.standalone_subpath,'/maps-service/')]:
                if not path:raise ValueError('Missing standalone regression')
                d=accept(path)
                if d['selection'].get('workspace') or d['selection']['base']!=prefix or d['selection']['projects']!=['chromium-desktop'] or d['stats']['expected']!=2 or any(d['stats'].get(k) for k in ['unexpected','skipped','flaky']) or d['raw_ingress_credential_check']['public_credentials']!=0:raise ValueError('Wrong standalone regression')
            model=accept(a.models);legacy=accept(a.legacy)
            if model.get('tests_passed')!=22 or any(c['exit_code'] for c in model['commands']):raise ValueError('Incomplete public models')
            if legacy['selection']['grep']!='superseded resource request' or legacy['selection']['projects']!=['chromium-desktop'] or legacy['stats']['expected']!=1 or any(legacy['stats'].get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('Incomplete legacy style/retry regression')
        reg = accept(a.regressions)
        if set(reg['reports']) != {'lifecycle','ci','packaging'}: raise ValueError('Missing shared current gates')
        for folder in ['scripts/releasetiles']:
            for p in (ROOT/folder).glob('*.py'): inputs[str(p.relative_to(ROOT))] = sha(p)
        for name in ['docs/development/COMMON-PITFALLS.md','docs/development/RELEASE-POOLS.md','docs/development/RELEASE-TILE-ADAPTER.md','docs/development/TELEMETRY.md','docs/testing/AUTOMATION.md','AGENTS.md']:
            inputs[name] = sha(ROOT/name)
        state = json.loads((ROOT/'execution/STATE.json').read_text())
        cp = json.loads((ROOT/'execution/CHECKPOINT.json').read_text())
        tracker = json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
        previous_state = json.loads((base/'inputs/execution/STATE.json').read_text())
        previous_cp = json.loads((base/'inputs/execution/CHECKPOINT.json').read_text())
        if {n:v['status'] for n,v in state['scenarios'].items()} != {n:v['status'] for n,v in previous_state['scenarios'].items()} or cp['active_release'] != previous_cp['active_release'] or cp['active_resources'] != previous_cp['active_resources']:
            raise ValueError('Scenario/active resource drift')
        for n,h in baseline['preserved_uploads_supplement'].items():
            if sha(ROOT/n) != h: raise ValueError('Upload/supplement drift '+n)
        for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
            if sha(ROOT/n) != baseline['inputs_sha256'][n]: raise ValueError('Original source drift')
        now = dt.datetime.now(dt.timezone.utc).isoformat()
        pending, target = [], None
        for group in ['work_packages','scenarios']:
            for wid,row in state[group].items():
                if not supported(row) or not row.get('evidence_path'): continue
                path = ROOT/row['evidence_path']; m = json.loads(path.read_text())
                if sha(path) != baseline['proofs_sha256'][row['evidence_path']]: raise ValueError('Concurrent canonical drift '+wid)
                drift = {n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n) != h}
                extra = {}
                if 'scripts/dev/ci.py' in m['inputs_sha256'] or any(n.startswith('internal/releasepool/') for n in m['inputs_sha256']):
                    extra = {n:h for n,h in inputs.items() if n.startswith('internal/releasepool/') and n.endswith('.go') and n not in m['inputs_sha256']}
                if a.workspace and ('scripts/dev/ci.py' in m['inputs_sha256'] or any(n.startswith('apps/web/src/') for n in m['inputs_sha256'])):
                    extra.update({n:h for n,h in inputs.items() if n.startswith('apps/web/src/') and n not in m['inputs_sha256']})
                if not drift and not extra and wid != 'P13-W03': continue
                for n,change in drift.items():
                    prior = old(n,change['before'])
                    if inputs.get(n) != change['after']: raise ValueError('Untested changed source '+n)
                    p = out/'diffs'/(n+'.diff')
                    if not p.exists():
                        p.parent.mkdir(parents=True,exist_ok=True)
                        p.write_text(''.join(difflib.unified_diff(prior.read_text().splitlines(True),(ROOT/n).read_text().splitlines(True),fromfile=n+' previous',tofile=n+' current')))
                kept = []
                for item in m['artifacts']:
                    p = ROOT/item['path']
                    if sha(p) != item['sha256']: p = old(item['path'],item['sha256'])
                    kept.append(dict(path=str(p.relative_to(ROOT)),sha256=item['sha256']))
                backup = base/'proofs'/row['evidence_path']
                if sha(backup) != baseline['proofs_sha256'][row['evidence_path']]: raise ValueError('Prior proof drift '+wid)
                receipt = out/(wid+'-continuation.json')
                write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),changed_inputs=drift,added_dependency_closure=extra,scope=history,reports=list(reports)))
                updated = {**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**extra},'artifacts':[*kept,dict(path=str(backup.relative_to(ROOT)),sha256=sha(backup)),dict(path=str(receipt.relative_to(ROOT)),sha256=sha(receipt))],'limitations':[*m['limitations'],history]}
                pending.append((group,row,path,updated))
                if wid == 'P13-W03': target = updated
        if target is None: raise ValueError('Missing owning canonical proof')
        for folder in [base,out]:
            for p in folder.rglob('*'):
                if p.is_file(): artifacts[str(p.relative_to(ROOT))] = sha(p)
        # Scratch first failures retain exact executed source snapshots and
        # separate compile failures. They are development, not product passes.
        for p in (ROOT/json.loads((base/'development.json').read_text())['path']).rglob('*'):
            if p.is_file(): artifacts[str(p.relative_to(ROOT))] = sha(p)
        for name,h in json.loads((base/'retained-attempts.json').read_text())['artifacts_sha256'].items():
            if sha(ROOT/name) != h: raise ValueError('Retained first attempt drift '+name)
            artifacts[name] = h
        target.update(scope=target['scope']+' '+note,command=[sys.executable,*sys.argv],inputs_sha256={**target['inputs_sha256'],**inputs},artifacts=[dict(path=n,sha256=h) for n,h in sorted({**{v['path']:v['sha256'] for v in target['artifacts']},**artifacts}.items())])
        for _,_,_,m in pending:
            if issues := audit_manifest(files,m): raise ValueError(str(issues))
        if any(sha(ROOT/n) != h for n,h in inputs.items()): raise ValueError('Final recording input drift')
        writes = True
        for group,row,path,m in pending:
            write(path,m)
            if group == 'work_packages' or 'input_sha256' in row: row['input_sha256'] = m['inputs_sha256']
        refs = dict(status='verified',scope=note,manifest='evidence/P13/P13-W03/manifest.json',receipt=str((out/'receipt.json').relative_to(ROOT)),native=str(a.native.resolve().relative_to(ROOT)),browser_root=str(a.root.resolve().relative_to(ROOT)),browser_subpath=str(a.subpath.resolve().relative_to(ROOT)),regressions=str(a.regressions.resolve().relative_to(ROOT)))
        state[key] = cp[key] = refs
        row = state['work_packages']['P13-W03']; row[key] = refs; row['scope'] += ' '+note; row['last_validated_at_utc'] = now
        work = next(w for w in tracker['work_packages'] if w['id']=='P13-W03'); work[key] = refs; work['execution_note'] += ' '+note; work['last_validated_at_utc'] = now
        for item in [row.get('maps_implementation',{}),work.get('maps_implementation',{})]:
            if 'scope' in item: item['scope'] += ' '+note
            item['verified_at_utc'] = now
        state['active_unit_id'],state['current_work_package_id'] = 'OG07','P13-W03'
        state['updated_at_utc'] = cp['updated_at_utc'] = now
        cp['current_task_id'] = 'P13-W03'
        cp['next_safe_action'] = 'Continue P13-W03 main public-client release-pinned map/search/route composition and truthful release readiness using exact verified prerequisites. Public tile transport is verified in bounded native/root/subpath scope. Oldest-page recovery and general native catalogue upgrades remain separate maps work. Keep identity/session, further source/corpus/language and full original/source/India/device/operator/production gates deferred/open.'
        if a.readiness:
            cp['next_safe_action'] = 'Continue P13-W03 main public-client map/search/route composition using one compatible release pin and the verified point-in-time context readiness contract. Public tile transport and bounded native context outage/recovery are verified. Oldest-page recovery and native catalogue upgrades remain separate maps work; identity/session, further source/corpus/language and full original/source/India/device/operator/production gates stay deferred/open.'
        if a.workspace:cp['next_safe_action']='Continue P13-W03 combined live native graph/tile/search composition through the opt-in main public workspace, retaining exact admitted descriptors and one pin. Native bootstrap and synthetic/replayed browser composition are verified separately. Postal/private composition, default product activation, identity/session, distributed retention/recovery, full original/source/India/operator/device/production and whole-unit acceptance remain open; further source/corpus/language stays deferred.'
        for n,d in [('execution/STATE.json',state),('execution/CHECKPOINT.json',cp),('docs/implementation-plan/PLAN-TRACKER.json',tracker)]: write(ROOT/n,d)
        write(out/'receipt.json',dict(status='passed',scope=note,reports=list(reports),canonical_writes_started=True,refreshed_predecessor_proofs=len(pending)))
        print(json.dumps(dict(status='passed',evidence=str((out/'receipt.json').relative_to(ROOT)),refreshed=len(pending))))
    except Exception as exc:
        write(out/'failure.json',dict(status='failed',error=type(exc).__name__+': '+str(exc),canonical_writes_started=writes))
        raise

if __name__ == '__main__': main()
