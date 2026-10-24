#!/usr/bin/env python3
"""Record scoped P08-W01 maps evidence, preserving concurrent search ownership."""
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
    tmp = p.with_name(p.name+'.area-tmp')
    tmp.write_text(json.dumps(value, indent=2)+'\n')
    os.replace(tmp, p)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for n in ['frozen', 'permissions', 'controls']:
        ap.add_argument('--'+n, required=True)
    args = ap.parse_args()
    frozen_path = ROOT/args.frozen
    frozen = json.loads(frozen_path.read_text())
    if frozen['status'] != 'passed' or not frozen['current_area_database_inputs_match'] or not frozen['shared_dependencies_preserved']:
        raise ValueError('Frozen regressions or dependency isolation incomplete')
    reports = {k: ROOT/v for k, v in frozen['reports'].items()}
    reports.update(permissions=ROOT/args.permissions, controls=ROOT/args.controls)
    artifacts = {str(frozen_path.relative_to(ROOT)): sha(frozen_path)}
    if original := frozen.get('original_failed_report'):
        original_path = ROOT/original
        if sha(original_path) != frozen['original_failed_report_sha256']:
            raise ValueError('First frozen failure changed')
        artifacts[original] = sha(original_path)
        first = json.loads(original_path.read_text())
        for n, h in first['artifacts_sha256'].items():
            artifacts[str((original_path.parent/n).relative_to(ROOT))] = h
        # The first lifecycle's report remains separate from its later retry.
        for p in (original_path.parent/'_source/evidence/P03/lifecycle-commands').glob('*/report.json'):
            r = json.loads(p.read_text())
            if r.get('status') == 'failed' and ('Unrelated container disappeared' in str(r.get('errors')) or 'Fixture command did not reach controlled lock wait' in str(r.get('errors'))):
                artifacts[str(p.relative_to(ROOT))] = sha(p)
                for n, h in r.get('artifacts_sha256', {}).items():
                    artifacts[str((p.parent/n).relative_to(ROOT))] = h
    artifacts.update({str((frozen_path.parent/n).relative_to(ROOT)): h for n, h in frozen['artifacts_sha256'].items()})
    for kind, path in reports.items():
        r = json.loads(path.read_text())
        if r.get('errors') or kind == 'ci' and not r['passed'] or kind in ['lifecycle', 'hygiene', 'permissions', 'controls'] and r['status'] != 'passed':
            raise ValueError('Failed '+kind)
        if kind == 'areas' and (r['outcome'] != 'passed_area_schema' or len(r['integration_cases_passed']) != 6):
            raise ValueError('Area inventory incomplete')
        if kind == 'database' and (r['outcome'] != 'passed_database_foundation' or len(r['integration_cases_passed']) != 6):
            raise ValueError('Database inventory incomplete')
        if kind in ['permissions', 'controls'] and len(r['cases_passed']) != 10:
            raise ValueError('Authority regression incomplete')
        artifacts[str(path.relative_to(ROOT))] = sha(path)
        for n, h in r['artifacts_sha256'].items():
            p = path.parent/n
            if sha(p) != h:
                raise ValueError('Report artifact changed '+str(p))
            artifacts[str(p.relative_to(ROOT))] = h
        for n, h in r['inputs_sha256'].items():
            if sha(ROOT/n) != h:
                raise ValueError('Report input changed '+n)
            if n.startswith(frozen['source_directory']+'/'):
                artifacts[n] = h
        if rel := r.get('source_relocation'):
            artifacts[rel['original_report']] = rel['original_report_sha256']
    prefixes = ('internal/areas/', 'internal/access/', 'internal/platform/database/')
    frozen_members = {n for n in frozen['frozen_source_sha256'] if n.startswith(prefixes)}
    current_members = {str(p.relative_to(ROOT)) for folder in ['internal/areas', 'internal/access', 'internal/platform/database'] for p in (ROOT/folder).rglob('*') if p.is_file()}
    if current_members != frozen_members:
        raise ValueError('Current area/access/database source membership changed')
    for n, h in frozen['frozen_source_sha256'].items():
        if n.startswith(prefixes) and sha(ROOT/n) != h:
            raise ValueError('Current area/shared source differs '+n)

    now = dt.datetime.now(dt.timezone.utc).isoformat()
    audit = ROOT/'evidence/P08/schema-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    audit.mkdir(parents=True)
    shared_names = ['execution/STATE.json', 'execution/CHECKPOINT.json', 'docs/implementation-plan/PLAN-TRACKER.json']
    shared = {n: (ROOT/n).read_bytes() for n in shared_names}
    for n, raw in shared.items():
        (audit/Path(n).name).write_bytes(raw)
    state, cp, tracker = [json.loads(shared[n]) for n in shared_names]
    work = {w['id']: w for w in tracker['work_packages']}
    if work['P03-W04']['status'] != 'locally_verified':
        raise ValueError('Database prerequisite not accepted')
    if tracker['maps_first_execution']['maps_core']['implementation_dependency_overrides']['P08-W01'] != ['P03-W04']:
        raise ValueError('Maps-first dependency split changed')

    # Reconstruct the exact prior test catalogue bytes. Production files 0001–
    # 0012 are untouched; only the expected count and next injected version move.
    names = ['internal/platform/database/database_test.go', 'internal/platform/database/native_integration_test.go']
    previous = {names[0]: (ROOT/names[0]).read_text().replace('len(migrations) != 13', 'len(migrations) != 12')}
    previous[names[1]] = (ROOT/names[1]).read_text().replace('result.Versions != 13', 'result.Versions != 12').replace('applied != 13', 'applied != 12').replace('!= "13"', '!= "12"').replace('migration{14, "0014_injected_failure.sql"', 'migration{13, "0013_injected_failure.sql"').replace('migration 0014 failed', 'migration 0013 failed').replace("VALUES(14,'0014_unknown.sql'", "VALUES(13,'0013_unknown.sql'").replace('WHERE version=14', 'WHERE version=13').replace('migration{14, "0014_cancel.sql"', 'migration{13, "0013_cancel.sql"')
    old_db = json.loads((ROOT/state['work_packages']['P03-W04']['evidence_path']).read_text())
    for n, raw in previous.items():
        if old_db['inputs_sha256'][n] not in (hashlib.sha256(raw.encode()).hexdigest(), sha(ROOT/n)):
            raise ValueError('Prior catalogue differs beyond reviewed counters '+n)
        p = audit/'previous-catalogues'/(Path(n).name+'.snapshot')
        p.parent.mkdir(exist_ok=True)
        p.write_text(raw)

    migration = 'internal/platform/database/sql/migrations/0013_area_drafts.sql'
    refresh_scope = ('P08-W01 adds private unvalidated area tables, a resource-kind foreign key and a publication guard only for records in those new tables. Existing rows/releases and migrations 0001–0012 remain unchanged. '
                     'Only two existing database test catalogues advance 12 to 13 and their next injected version 13 to 14; reconstructed old bytes match recorded hashes. Fresh six-case database, six-case area, ten-case permission and ten-case control inventories plus frozen-source CI/lifecycle/packaging support this shared-boundary continuation. '
                     'Prior source-specific/browser evidence retains its original scope; no new original scenario, rendered journey, source admission or whole-workspace acceptance is claimed. Concurrent foreign search drift is left to its owner.')
    prepared, skipped = [], []
    for group in ['work_packages', 'scenarios']:
        for key, row in state[group].items():
            accepted = row.get('status') in ['passed', 'locally_verified'] or row.get('maps_implementation', {}).get('status') == 'verified'
            if not accepted or not row.get('evidence_path'):
                continue
            path = ROOT/row['evidence_path']
            old = json.loads(path.read_text())
            drift = {n: {'before': h, 'after': sha(ROOT/n)} for n, h in old['inputs_sha256'].items() if sha(ROOT/n) != h}
            if not drift:
                continue
            if set(drift)-set(names):
                skipped.append({'id': key, 'changed_inputs': sorted(drift), 'reason': 'Concurrent foreign work; this recorder does not rewrite its proof'})
                continue
            for n, v in drift.items():
                if hashlib.sha256(previous[n].encode()).hexdigest() != v['before']:
                    raise ValueError('Unreviewed predecessor change '+key)
            for item in old['artifacts']:
                if sha(ROOT/item['path']) != item['sha256']:
                    raise ValueError('Prior artifact changed '+key)
            backup = audit/'previous-proofs'/group/key/'manifest.json'
            backup.parent.mkdir(parents=True)
            backup.write_bytes(path.read_bytes())
            context = audit/(key+'-refresh.json')
            write(context, dict(id=key, changed_inputs=drift, previous_manifest=str(backup.relative_to(ROOT)), reports={k: str(v.relative_to(ROOT)) for k, v in reports.items()}, scope=refresh_scope))
            old.update(finished_at_utc=now,
                       inputs_sha256={**old['inputs_sha256'], **{n: v['after'] for n, v in drift.items()}, migration: sha(ROOT/migration)},
                       artifacts=old['artifacts']+[dict(path=str(p.relative_to(ROOT)), sha256=sha(p)) for p in [backup, context, *reports.values()]],
                       limitations=old['limitations']+[refresh_scope])
            if errors := evidence_errors(ROOT, old, old['inputs_sha256']):
                raise ValueError('Predecessor refresh invalid '+key+str(errors))
            prepared.append((group, key, path, old))

    for folder in ['schema-runs', 'cleanup-recovery', 'development-unit', 'startup-review', 'schema-preflight']:
        for p in (ROOT/'evidence/P08'/folder).rglob('*'):
            if p.is_file() and p.name != '.DS_Store':
                artifacts[str(p.relative_to(ROOT))] = sha(p)
    for p in (ROOT/'evidence/P08/regression-continuation').glob('*/report.json'):
        r = json.loads(p.read_text())
        if r['status'] == 'failed':
            artifacts[str(p.relative_to(ROOT))] = sha(p)
            for n, h in r.get('artifacts_sha256', {}).items():
                artifacts[str((p.parent/n).relative_to(ROOT))] = h
    first_permission = ROOT/'evidence/P05/permission-runs/20261021T000450.745811Z/report.json'
    failed_permission = json.loads(first_permission.read_text())
    artifacts[str(first_permission.relative_to(ROOT))] = sha(first_permission)
    for n, h in failed_permission['artifacts_sha256'].items():
        artifacts[str((first_permission.parent/n).relative_to(ROOT))] = h
    review = json.loads((ROOT/'evidence/P08/startup-review/receipt.json').read_text())
    for v in review['changes'].values():
        artifacts[v['original']] = v['before']
        artifacts[v['private_copy']] = v['after']
    files = [Path(__file__), ROOT/'scripts/implementation/probe_areas.py', ROOT/'scripts/implementation/freeze_area_regressions.py', ROOT/'scripts/implementation/continue_area_regressions.py', ROOT/'scripts/implementation/finalize_area_drafts.py', ROOT/'contracts/schemas/area-draft.schema.json', ROOT/'docs/development/AREA-DRAFTS.md', ROOT/'config/contracts/limits.v1.json', ROOT/'config/contracts/metadata.v1.json', ROOT/'config/toolchain/stack-images.json', ROOT/'config/technology/P02-candidates.json', ROOT/'deploy/compose.json', ROOT/'go.mod', ROOT/'go.sum', ROOT/'Self-Hosted Maps Server Prompt.md', ROOT/'maps-deep-research-report.md']
    files += [p for folder in ['internal/areas', 'internal/access', 'internal/platform/database'] for p in (ROOT/folder).rglob('*') if p.is_file()]
    inputs = {str(p.relative_to(ROOT)): sha(p) for p in files}
    scope = ('Verified P08-W01 unmounted maps/schema slice: owner-derived private unvalidated drafts, immutable typed name/address/attribute snapshots, adopted inclusive metadata budgets, strict unique-key/Unicode/safe-number parsing, actor/operation-scoped durable retries and concurrent single effects; current authority/grants, SQL isolation, missing-head rollback and unvalidated-publication denial. Full geometry/product/identity/original scenario acceptance remains open.')
    proof = dict(schema_version=1, id='P08-W01', status='passed', scope=scope, command=[sys.executable, *sys.argv], started_at_utc=json.loads(reports['areas'].read_text())['started_at_utc'], finished_at_utc=now, inputs_sha256=inputs, artifacts=[dict(path=n, sha256=h) for n, h in sorted(artifacts.items())], limitations=[refresh_scope,
        'Unmounted draft domain integration with fixed principals; geometry is explicitly unvalidated and cannot be published. No W02 topology/coverage/geodesic acceptance, CRUD/editor UI, actual source/India coverage, login journey, physical-device or production claim. W01 and OG13 remain in_progress. Original scenarios do not advance.',
        'JSON schema describes the structural envelope; Go additionally enforces UTF-8 bytes, duplicate keys, safe numeric values/depth and U+0000 rejection. Numeric zero canonicalizes to 0; nonzero numeric spelling remains significant for retry identity. JSONB preserves values, not original numeric spelling.',
        'First native inventory passed its six cases but its runner queried the predecessor cleanup label; the run failed overall and retained resources. A separate ownership-verified cleanup receipt and the original outputs remain unchanged. The corrected current runner cleans up successfully.',
        'The first current permission setup exceeded its unchanged 75-second provider startup deadline while importing its fixture; no native application cases ran. A reviewed private-copy-only increase to 150 seconds permits the passing authority regressions. Root probe scripts, product settings, native assertions and resource caps remain unchanged; original private script bytes and the setup failure are retained.',
        'Full CI/lifecycle/packaging certify the archived frozen composition. The first lifecycle completed all eight functional cases but failed because an unrelated container disappeared. Its original report remains failed; a separate selective lifecycle/packaging retry uses the same frozen source and reuses the passing database/area/CI results. Current area/access/database inputs match it; concurrent search changes outside that scope remain owned by the other chat. Global predecessor proof gaps are retained in the receipt. No fresh rendered result is claimed.'])
    if errors := evidence_errors(ROOT, proof, inputs):
        raise ValueError('Area proof invalid '+str(errors))
    if any((ROOT/n).read_bytes() != raw for n, raw in shared.items()):
        raise ValueError('Shared state changed during preparation; no canonical writes applied')
    target = ROOT/'evidence/P08/P08-W01/manifest.json'
    if target.exists():
        raise ValueError('Canonical area proof already exists; preserve it before replacement')
    for group, key, path, value in prepared:
        write(path, value)
        if group == 'work_packages':
            state[group][key]['input_sha256'] = value['inputs_sha256']
            work[key]['last_validated_at_utc'] = now
    target.parent.mkdir(parents=True)
    write(target, proof)
    record = dict(status='verified', scope=scope, evidence_path=str(target.relative_to(ROOT)), verified_at_utc=now)
    state['work_packages']['P08-W01'] = dict(id='P08-W01', status='in_progress', evidence_path=record['evidence_path'], evidence=[record['evidence_path']], input_sha256=inputs, maps_implementation=record, scope=scope)
    state['area_schema_evidence'] = dict(frozen=args.frozen, **{k: str(v.relative_to(ROOT)) for k, v in reports.items()})
    state['updated_at_utc'] = now
    work['P08-W01'].update(status='in_progress', maps_implementation=record, execution_note=scope, last_validated_at_utc=now)
    next(u for u in tracker['implementation_units'] if u['id']=='OG13')['status'] = 'in_progress'
    cp['parallel_maps_work']['custom_area_schema'].update(status='maps_slice_verified', evidence_path=record['evidence_path'], next_safe_action='P08-W02 canonical geometry/coverage/geodesic validation on tiny owned fixtures; identity/product integration remains deferred. Preserve the main search checkpoint.')
    cp['updated_at_utc'] = now
    for n, value in zip(shared_names, [state, cp, tracker]):
        if (ROOT/n).read_bytes() != shared[n]:
            raise ValueError('Concurrent shared write; inspect recording before retry')
        write(ROOT/n, value)
    write(audit/'receipt.json', dict(status='passed', scope=scope, predecessor_proofs_refreshed=len(prepared), concurrent_proofs_left_to_owner=skipped, current_task_preserved=cp['current_task_id'], new_original_scenarios_passed=0, reports={k: str(v.relative_to(ROOT)) for k, v in reports.items()}))
    print(json.dumps(dict(status='passed', evidence=record['evidence_path'], receipt=str((audit/'receipt.json').relative_to(ROOT)), refreshed=len(prepared), concurrent_proofs=len(skipped)), indent=2))


if __name__ == '__main__':
    main()
