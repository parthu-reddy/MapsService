"""Record a judged P14-T017, P14-T018 or P14-T020 run in the shared acceptance records.

usage: record_staging_result.py P14-T017|P14-T018|P14-T020 <commit the run used> [--check]

The procedure's own record.py judges the run and writes its report. This reads that report (it never re-judges), writes the
audited receipt evidence/P14/<id>/manifest.json, and updates the ledger row and counts, execution/STATE.json, and the OG28
checklist and validation status. An input is bound only if it still has the bytes of the run's commit; one that changed
since is named in the limitations. A procedure that already has a verdict is refused. --check prints and writes nothing.
"""
import hashlib
import importlib.util
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/implementation'))
LEDGER = 'execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json'
STATE = 'execution/STATE.json'
PINS = [f'deploy/pins/{n}.env' for n in ('app', 'gateway', 'release', 'valhalla', 'caddy', 'postgis', 'martin', 'public', 'nominatim')]
COMMON = ['scripts/performance/p14_oracle.py', 'scripts/performance/oracle_load.py', 'scripts/performance/soak_sampler.py',
          'scripts/performance/stress_guard.py', 'scripts/performance/mixed-public-load.mjs', 'scripts/performance/open-arrival.mjs',
          'scripts/performance/web-validators.mjs', 'scripts/performance/load_users.py', 'scripts/performance/load_users_vm.py',
          'scripts/performance/p14_keeper.py', 'config/contracts/workloads.v1.json', 'config/operator/production-workload.v1.json',
          'deploy/compose.production.json', 'deploy/Caddyfile.cloudflare'] + PINS
HOST = ('Oracle staging (maps.labouffe.in), one 4-CPU arm64 VM serving and generating: the adopted small_pilot mix (200 logical tiles/s plus 20 '
        'dynamic operations/s, 25 logical actors). capacity_rated and production_ready stay false.')
LOCAL_ROWS = 'Response rows stay local; the committed run files are the controller report, per-shard results, session rows, samplers and guard lines.'
PROCEDURES = {
    'P14-T017': dict(
        plan='p14-t017-oracle/Phase3_Drill', report='cache-stampede-drill.json', inputs=['scripts/performance/cache_drill.py', 'internal/routinggraph/country_budget.go'],
        args=[], scope='Original procedure executed on Oracle staging (maps.labouffe.in): 25 minutes of the adopted mixed traffic with three drops of the host page cache, each '
        'followed by a synchronised burst of hotspot misses above the admission limits. Correct answers, explicit shedding, database connections, recovery, '
        'private/public separation and acknowledged writes re-derived from raw rows and samples. Does not prove capacity or availability.',
        limitations=['The cache dropped is the host page cache, the one every deployed reader depends on. The postal Valkey cache is not deployed, so its loss is not exercised.',
                     'In the 120 s around each drop some rated requests are refused explicitly and some latency targets are missed; the steady windows are judged without either.'],
        fields={}),
    'P14-T018': dict(
        plan='p14-t018-oracle/Phase3_Build', report='build-serving-interference.json',
        inputs=['scripts/performance/build_drill.py', 'execution/maps-priority/p14-t018-oracle/build-plan.json', 'internal/nationaltiles/run.go', 'internal/nationaltiles/planetiler_pin.go'],
        args=['--reviewer', '<name>'], scope='Original procedure executed on Oracle staging (maps.labouffe.in): a capped national basemap build (1 CPU, 4 GiB, lowest CPU weight, its '
        'own volume) beside the adopted mixed traffic, then a memory-exhausted and a disk-exhausted build. Serving interference, containment, the active release and the '
        'capacity report re-derived from raw rows and samples. Same-host placement only; a separate build worker was not tested.',
        limitations=['The builder shared the serving VM; the adopted default, a separate build worker, was not exercised.',
                     'The memory variant was held at its limit until its deadline, not killed (DECISIONS B12).'],
        fields=dict(blocked_by='The builder needs a separate worker: on the serving host a national build exceeds the 20% interference bound and its deadline (run 20261218T202320Z).',
                    next_action='Operator decision: provision a separate build worker, then rerun the original procedure with the builder on it.')),
    'P14-T020': dict(
        plan='p14-t020-oracle/Phase5_OneEngineReplica', report='scale-failure-drill.json',
        inputs=['scripts/performance/scale_drill.py', 'scripts/deploy/national_services.py', 'internal/routinggraph/engine.go', 'internal/routinggraph/regional.go',
                'execution/maps-priority/p14-t020-oracle/record.py',
                'execution/maps-priority/p14-t020-oracle/scale-plan.json'],
        args=[],
        scope='Original procedure executed on Oracle staging (maps.labouffe.in) under the adopted mixed traffic: an unready then ready edge replica added, the '
        'busiest killed with writes in progress, restored and removed. Warm readiness, compatibility, replayed writes, duplicates and ACLs re-derived from raw '
        'rows and samples. Does not prove capacity or availability.',
        limitations=['Replicas share one VM, so the loss of a host is not exercised.',
                     'No replica with a different graph was planted, so refusal of an incompatible replica is not exercised.'],
        fields=dict(blocked_by=None, next_action='None for this procedure.')),
}


def sha(root, path):
    return hashlib.sha256((root/path).read_bytes()).hexdigest()


def bind_inputs(root, commit, paths):
    """({path: sha256} of the inputs unchanged since the run's commit, [the changed ones])."""
    bound, changed = {}, []
    for path in paths:
        then = subprocess.run(['git', 'show', f'{commit}:{path}'], cwd=root, capture_output=True, check=True).stdout
        if hashlib.sha256(then).hexdigest() == sha(root, path):
            bound[path] = hashlib.sha256(then).hexdigest()
        else:
            changed.append(path)
    return bound, changed


def run_ids(judged):
    """Every run the verdict rests on. A pass is refused with a variant of the original procedure not executed, or with one
    called not applicable for any engine replica count (derived, in compose, sampled in the run) other than one."""
    assert judged['verdict'] != 'passed' or not judged.get('variants_not_executed'), 'passed with a variant not executed'
    for variant, basis in (judged.get('variants_not_applicable') or {}).items():
        counts = basis.get('engine_replicas') or {}
        assert set(counts) == {'derived', 'compose', 'sampled_in_run'} and all(n == 1 for n in counts.values()), f'{variant} is applicable'
    return [judged['run_id']]


def not_applicable(judged):
    """The receipt's limitation for each variant the judge derived as not applicable."""
    return [f'Variant {variant} is not applicable (user decision, 21 December 2026): one engine replica by {basis["engine_replicas"]}, so there is no '
            'scaling threshold to vary load around.' for variant, basis in sorted((judged.get('variants_not_applicable') or {}).items())]


def update_ledger(ledger, sid, passed, receipt, decision, fields):
    rows = sum(r['status'] == 'passed' for r in ledger['rows'])
    assert ledger['new_passed'] == rows and ledger['current_passed'] == ledger['baseline_passed'] + rows and \
        ledger['remaining'] == len(ledger['rows']) - rows, 'ledger counts disagree'
    row = next(r for r in ledger['rows'] if r['scenario_id'] == sid)
    assert row['status'] not in ('passed', 'failed_on_staging') and row['verified_receipt'] is None, f'{sid} already has a verdict'
    row.update(status='passed' if passed else 'failed_on_staging', verified_receipt=receipt, decision=decision, **fields)
    if passed:
        ledger['current_passed'] += 1
        ledger['new_passed'] += 1
        ledger['remaining'] -= 1
    ledger['updated_at_utc'] = datetime.now(timezone.utc).isoformat()
    return row


def marks(sid):
    """P14-T006's checklist and status writers, for this procedure."""
    spec = importlib.util.spec_from_file_location('p14_t006_record', ROOT/'execution/maps-priority/p14-t006-oracle/record.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.SID = sid
    return module.mark_checklist, module.mark_status


def mark_documents(checklist, body, sid, row, passed, failing, run, receipt):
    """The OG28 checklist and validation with this verdict; the status names the last attempt the ledger row keeps."""
    mark_checklist, mark_status = marks(sid)
    at = body.index(f'### {sid} ')
    line = next(x for x in body[at:].splitlines() if x.startswith('**Status:**'))
    attempt = (row.get('attempts') or [None])[-1]
    return mark_checklist(checklist, passed, failing, receipt), body[:at] + body[at:].replace(line, mark_status(line, passed, run, receipt, attempt), 1)


def main(sid, commit, *flags):
    assert flags in ((), ('--check',)), __doc__
    p, evidence = PROCEDURES[sid], Path('evidence/P14')/sid
    judged = json.loads((ROOT/evidence/p['report']).read_text())
    run, folder = judged['run_id'], evidence/'generator-runs'/judged['run_id']
    controller = json.loads((ROOT/folder/'report.json').read_text())
    validation = f'execution/maps-priority/{p["plan"]}/validation.md'
    assert judged['scenario_id'] == sid and judged['verdict'] in ('passed', 'failed') and (judged['verdict'] == 'passed') == all(judged['gates'].values())
    assert controller['run_id'] == run and judged['validation_sha256'] == controller['validation_sha256'] == sha(ROOT, validation), 'validation changed'
    passed, failing = judged['verdict'] == 'passed', sorted(k for k, v in judged['gates'].items() if not v)
    bound, changed = bind_inputs(ROOT, commit, COMMON + p['inputs'] + [validation])
    start = datetime.fromtimestamp(controller['stages'][controller['stage']]['start_epoch'], timezone.utc)
    committed = sorted(x for r in run_ids(judged) for x in (ROOT/evidence/'generator-runs'/r).iterdir() if not x.name.endswith('-responses.jsonl.gz') and x.name != 'controller.lock')
    receipt = str(evidence/'manifest.json')
    manifest = dict(
        schema_version=1, id=sid, status=judged['verdict'], scope=p['scope'],
        command=['python3', 'scripts/performance/p14_oracle.py', '--procedure', sid, '--seconds', str(controller['seconds'])] + p['args'],
        started_at_utc=start.isoformat(), finished_at_utc=(start + timedelta(seconds=controller['stages'][controller['stage']]['elapsed_seconds'])).isoformat(),
        inputs_sha256=bound, artifacts=[dict(path=str(x), sha256=sha(ROOT, x)) for x in [evidence/n for n in (p['report'], *p.get('extras', []))] + [c.relative_to(ROOT) for c in committed]],
        limitations=[HOST, *p['limitations'], *not_applicable(judged), LOCAL_ROWS] + ([f'Changed since the run\'s commit {commit}, so not bound: {", ".join(changed)}.'] if changed else []))
    from review_maps_core import Files, audit_manifest
    found = audit_manifest(Files(ROOT), manifest)
    assert found == ([] if passed else ['Missing passed scoped invocation']), found
    decision = f'Oracle staging run {run}: ' + ('all gates hold. ' if passed else f'failed gates: {", ".join(failing)}. ') + p['scope']
    ledger, state = (json.loads((ROOT/x).read_text()) for x in (LEDGER, STATE))
    row = update_ledger(ledger, sid, passed, receipt, decision, p['fields'])
    state['scenarios'][sid] = dict(status=row['status'], evidence_path=receipt, scope=p['scope'], run_id=run, previous_state=state['scenarios'].get(sid))
    checklist, body = mark_documents((ROOT/row['checklist_path']).read_text(), (ROOT/row['validation_path']).read_text(), sid, row, passed, failing, run, receipt)
    if not flags:
        for path, value in ((receipt, manifest), (LEDGER, ledger), (STATE, state)):
            (ROOT/path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
        (ROOT/row['checklist_path']).write_text(checklist)
        (ROOT/row['validation_path']).write_text(body)
    print(json.dumps(dict(id=sid, run=run, verdict=judged['verdict'], failing_gates=failing, inputs=len(bound), changed_inputs=changed, artifacts=len(manifest['artifacts']),
                          written=not flags, counts={k: ledger[k] for k in ('current_passed', 'new_passed', 'remaining')})))


if __name__ == '__main__':
    main(*sys.argv[1:])
