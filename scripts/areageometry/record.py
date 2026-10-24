#!/usr/bin/env python3
"""Validate exact P08-W02 native/frozen evidence and record its scoped maps slice."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools'))
from phase0_contracts import evidence_errors


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p, value):
    temp = p.with_name(p.name+'.area-geometry-tmp')
    temp.write_text(json.dumps(value, indent=2)+'\n')
    os.replace(temp, p)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native', required=True)
    parser.add_argument('--regressions', required=True)
    args = parser.parse_args()
    native_path, frozen_path = ROOT/args.native, ROOT/args.regressions
    native, frozen = [json.loads(p.read_text()) for p in [native_path, frozen_path]]
    if native['outcome'] != 'passed_area_geometry' or native['errors'] or len(native['integration_cases_passed']) != 9 or len(native['schema_regression_cases_passed']) != 6:
        raise ValueError('Native inventories incomplete')
    if frozen['status'] != 'passed' or frozen['errors'] or not frozen['current_owned_inputs_match']:
        raise ValueError('Frozen regressions incomplete')
    source = frozen_path.parent/'_source'
    artifacts = {}
    ignored_metadata = []
    inputs = dict(native['inputs_sha256'])

    def artifact(p, expected=None):
        actual = sha(p)
        if expected is not None and expected != actual:
            raise ValueError('Artifact changed '+str(p.relative_to(ROOT)))
        artifacts[str(p.relative_to(ROOT))] = actual

    def report_artifacts(path, report):
        artifact(path)
        for name, h in report.get('artifacts_sha256', {}).items():
            if Path(name).name == '.DS_Store':
                ignored_metadata.append(dict(path=str((path.parent/name).relative_to(ROOT)), recorded_sha256=h, reason='Finder directory metadata is not an input or test output and may change asynchronously; all substantive artifacts remain hash-checked.'))
                continue
            artifact(path.parent/name, h)

    report_artifacts(native_path, native)
    report_artifacts(frozen_path, frozen)
    for n,h in inputs.items():
        if sha(ROOT/n) != h:
            raise ValueError('Current native input changed '+n)
    for n,h in frozen['frozen_source_sha256'].items():
        if not n.startswith(('internal/areas/', 'internal/access/', 'internal/platform/database/', 'config/contracts/')):
            continue
        p = source/(n+'.snapshot' if n.endswith('.go') else n)
        artifact(p,h)
        if sha(ROOT/n) != h:
            raise ValueError('Area/shared composition drift '+n)
    current = {str(p.relative_to(ROOT)) for p in (ROOT/'internal/areas').glob('*.go')}
    tested = {n for n in frozen['frozen_source_sha256'] if n.startswith('internal/areas/') and n.endswith('.go')}
    if current != tested:
        raise ValueError('Area source membership changed')
    go_methods = []
    for kind,rel in frozen['reports'].items():
        path = ROOT/rel
        r = json.loads(path.read_text())
        if r.get('errors') or kind == 'ci' and not r['passed'] or kind != 'ci' and r['status'] != 'passed':
            raise ValueError('Failed frozen '+kind)
        if kind in ('lifecycle','hygiene') and len(r['cases_passed']) != (8 if kind == 'lifecycle' else 5):
            raise ValueError('Missing frozen '+kind+' case')
        report_artifacts(path,r)
        for n,h in r['inputs_sha256'].items():
            p = source/(n+'.snapshot' if n.endswith('.go') else n)
            artifact(p,h)
        if kind == 'ci':
            for p in path.parent.glob('*.stdout'):
                for line in p.read_text().splitlines():
                    try: event=json.loads(line)
                    except ValueError: continue
                    if isinstance(event,dict) and event.get('Action')=='pass' and event.get('Test') and '/' not in event['Test']:
                        go_methods.append((event['Package'],event['Test']))
    expected = {'TestAreaGeometryPreflight','TestAreaGeometryInclusiveBudgets','TestAreaEWKBExactFloatExport'}
    if not expected <= {name for package,name in go_methods if package.endswith('/areas')}:
        raise ValueError('CI omitted area geometry methods')
    # Keep the first failed attempt and its exact reconstructed original source
    # bytes. No current hash is substituted for a failed historical input.
    history = ROOT/'evidence/P08/geometry-history/first-failed-inputs/receipt.json'
    h = json.loads(history.read_text())
    artifact(history)
    first_path = ROOT/h['original_report']
    artifact(first_path,h['original_report_sha256'])
    first = json.loads(first_path.read_text())
    report_artifacts(first_path,first)
    for n,p in h['input_paths'].items():
        artifact(ROOT/p,first['inputs_sha256'][n])
    for n in ['scripts/areageometry/record.py','scripts/areageometry/regressions.py','docs/development/AREA-GEOMETRY.md']:
        inputs[n] = sha(ROOT/n)
    # The original specification files must still equal their native-run bytes.
    for n,h in native['source_sha256'].items():
        if sha(ROOT/n) != h: raise ValueError('Original source changed '+n)
        inputs[n]=h
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    audit = ROOT/'evidence/P08/geometry-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    audit.mkdir(parents=True)
    scope = 'Verified P08-W02 unmounted read-only maps/domain slice: strict early geometry budgets, OGC topology diagnostics, exact orientation/coordinate/part/hole preservation, immutable source-bound whole-product-coverage checks and WGS84 geodesic area/perimeter. Nine native geometry and six W01 draft inventories, seven ordinary area methods, frozen full CI (%d ordinary Go race methods), contract tests, eight lifecycle and five packaging cases pass. Saved validated revisions, original scenarios, editor/identity/product, actual source/India coverage and production acceptance remain open.' % len(go_methods)
    foreign_drift = [n for n,h in frozen['frozen_source_sha256'].items() if n.startswith(('apps/web/src/','internal/discovery/','internal/routing/')) and (not (ROOT/n).is_file() or sha(ROOT/n)!=h)]
    receipt = dict(scope=scope,native=str(native_path.relative_to(ROOT)),frozen=str(frozen_path.relative_to(ROOT)),ordinary_go_race_methods=len(go_methods),first_failed_run=str(first_path.relative_to(ROOT)),foreign_current_drift=foreign_drift,foreign_scope='Foreign code remains at its accepted frozen baseline; no current whole-workspace or rendered proof.',ignored_finder_metadata=ignored_metadata,no_original_scenario_status_changes=True,no_migration_or_write_adapter_change=True,no_new_human_action=True,full_acceptance=False,finished_at_utc=now)
    write(audit/'receipt.json',receipt)
    artifact(audit/'receipt.json')
    manifest = dict(schema_version=1,id='P08-W02',status='passed',scope=scope,command=[sys.executable,'scripts/areageometry/record.py','--native',args.native,'--regressions',args.regressions],started_at_utc=native['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=['Read-only server-domain validation only. Existing W01 drafts remain unvalidated and unpublished. W03/W04 must integrate canonical validation with UI and current authority/concurrency/idempotent saves.', 'Synthetic owned coverage and self-authored fixtures; no actual India coverage, source rights/admission, independent product survey, physical device, deployment or production acceptance.', 'No original scenario or whole OG13 acceptance is closed. New HTTP/editor/repair/export/CRUD/overlay work and identity integration remain open.', receipt['foreign_scope']])
    if errors:=evidence_errors(ROOT,manifest,inputs):
        raise ValueError('Evidence validation failed: '+str(errors[:10]))
    target = ROOT/'evidence/P08/P08-W02/manifest.json'
    target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists():
        (audit/'previous-manifest.json').write_bytes(target.read_bytes())
    write(target,manifest)
    # Merge only this work package into freshly read shared status. The main
    # chat's checkpoint, active releases and all other package rows are retained.
    for rel in ['docs/implementation-plan/PLAN-TRACKER.json','execution/STATE.json']:
        path=ROOT/rel; original=path.read_bytes(); value=json.loads(original)
        (audit/Path(rel).name).write_bytes(original)
        maps=dict(status='verified',scope=scope,evidence_path='evidence/P08/P08-W02/manifest.json',verified_at_utc=now)
        if rel.endswith('PLAN-TRACKER.json'):
            w=next(w for w in value['work_packages'] if w['id']=='P08-W02')
            if w['dependencies'] != ['P08-W01','P04-W02']: raise ValueError('Original W02 dependencies changed')
            w.update(status='in_progress',execution_note=scope,maps_implementation=maps,last_validated_at_utc=now)
        else:
            value['work_packages']['P08-W02']=dict(id='P08-W02',status='in_progress',scope=scope,evidence_path='evidence/P08/P08-W02/manifest.json',evidence=['evidence/P08/P08-W02/manifest.json'],input_sha256=inputs,maps_implementation=maps)
            value['area_geometry_evidence']=dict(native=args.native,frozen=args.regressions,acceptance='evidence/P08/P08-W02/manifest.json')
        if path.read_bytes()!=original: raise ValueError('Concurrent shared status edit; merge required')
        write(path,value)
    print(json.dumps(dict(status='passed',manifest=str(target.relative_to(ROOT)),receipt=str((audit/'receipt.json').relative_to(ROOT)),ordinary_go_race_methods=len(go_methods)),indent=2))


if __name__ == '__main__':
    main()
