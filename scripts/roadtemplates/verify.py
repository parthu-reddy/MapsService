#!/usr/bin/env python3
"""Verify the routing template domain, restart, diagnostics and affected gates."""
from pathlib import Path
import argparse, datetime as dt, hashlib, json, os, subprocess, sys, time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/dev'))
sys.path.insert(0, str(ROOT / 'scripts/savedselection'))
sys.path.insert(0, str(ROOT / 'scripts/implementation'))
from owned_process import run as owned_run, install_cancellation
from fixture_diagnostics import stage_event
from regress import current

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--resume', type=Path)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument('--http', action='store_true', help='Verify routing HTTP and rendered templates at both hosting paths')
    mode.add_argument('--transfer', action='store_true', help='Verify template-aware transfer/correction and current admission before replay')
    ap.add_argument('--curved-trace', action='store_true', help='Verify full clipped native-polyline binding review; requires --transfer')
    a = ap.parse_args()
    if a.curved_trace and not a.transfer: ap.error('--curved-trace requires --transfer')
    resumed = json.loads(a.resume.read_text()) if a.resume else {}
    prior = {**resumed.get('resume_candidates', {}), **resumed.get('reports', {})}
    if prior.get('regressions'):
        nested = json.loads((ROOT / prior['regressions']).read_text()).get('reports', {})
        # Freshly completed nested reports override stale unused candidates;
        # explicitly supplied top-level reports retain their intended slots.
        prior = {**resumed.get('resume_candidates', {}), **nested, **resumed.get('reports', {})}
    out = ROOT / ('evidence/P10/road-curved-correction-verification' if a.curved_trace else 'evidence/P10/road-template-transfer-verification' if a.transfer else 'evidence/P10/road-template-http-verification' if a.http else 'evidence/P10/road-template-verification') / dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out.mkdir(parents=True)
    report = dict(status='running', started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), reports={}, commands=[], errors=[], logging_failures=[],
                  inputs_sha256={str(Path(__file__).relative_to(ROOT)): sha(Path(__file__))},
                  scope='Routing-owned template storage/admission with exact definition pins, current authority before replay, retirement/write serialization, SQL isolation, safe diagnostics and actual restart. Current required scoped domain/CI/lifecycle/packaging and existing workflow regression gates. HTTP template capability/rendered schema builder remains disabled; no new rendered-template or full-original/product/source/India/device/operator/production acceptance.', production_ready=False)
    if a.http:
        report.update(template_http_enabled=True, scope='Opt-in routing-owned template HTTP and shared rendered schema builder: strong preconditions, exact definition/value pins, template retries, type errors, retirement and current authority. Chromium/Firefox root/subpath road journeys and Chromium shared-area template smoke, owning native/restart and scoped regressions. Full original/product/authenticated/source/India/device/operator/production acceptance remains open.')
    if a.transfer:
        report.update(template_transfer_enabled=True, scope='Template-aware road metadata import and explicit binding correction with exact historic definition/value pins, current subject/template admission before replay, retirement serialization, rollback/cancellation and actual restart. Existing scoped regression gates; no new rendered transfer, product/identity/source/India/device/operator/production or full-original acceptance.')
        for name in ['scripts/implementation/check_transfer_schema.mjs', 'contracts/schemas/metadata-record.schema.json', 'contracts/schemas/metadata-transfer.schema.json', 'apps/web/package.json', 'apps/web/package-lock.json', 'apps/web/node_modules/ajv/package.json']:
            report['inputs_sha256'][name] = sha(ROOT / name)
    if a.curved_trace:
        report.update(curved_trace_review_enabled=True, scope='Bounded full clipped-polyline binding review: curve shortcuts/interior gaps/crossings refused, equivalent trace subdivision and point/partial/reverse/closed scopes retained; native geometry in explicit synthetic graph aliases, private draft correction and actual database/process restart. Current scoped regressions; no actual engine upgrade, product/authenticated/source/India/device/operator/production or full-original acceptance.')
    def selection_matches(path, project, base, grep, count, restart=True):
        try:
            parent = json.loads(path.read_text())
            child = json.loads((ROOT / parent['browser_report']).read_text())
            selection = child['selection']
            return (not restart or parent.get('restart_recovery_passed') is True) and selection['projects'] == [project] and selection['base'] == base and selection['grep'] == grep and child['stats']['expected'] == count and not any(child['stats'].get(k) for k in ['unexpected', 'skipped', 'flaky'])
        except (OSError, ValueError, KeyError, TypeError): return False
    report['resume_candidates'] = prior.copy()
    def write():
        report['artifacts_sha256'] = {p.name: sha(p) for p in out.iterdir() if p.is_file() and p.name != 'report.json'}
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    def emit(name, event, **fields):
        if sinks := stage_event(out, out.name, name, event, **fields):
            report['logging_failures'].append(dict(stage=name, event=event, sinks=sinks))
    def run(name, argv, selection=None):
        selected = selection is None or name in prior and selection_matches(ROOT / prior[name], *selection)
        if name in prior and selected and current(ROOT / prior[name]):
            report['reports'][name] = prior[name]
            report['commands'].append(dict(name=name, kind='reuse_exact_current_inputs_artifacts_and_children', report=prior[name]))
            write()
            return
        started = time.monotonic()
        emit(name, 'started')
        try:
            p = owned_run(argv, cwd=ROOT, env=dict(os.environ, GOMAXPROCS='2'), timeout=1800, grace=45)
        except (subprocess.TimeoutExpired, RuntimeError) as e:
            # Preserve bounded child output; never put arbitrary exception text
            # into the structured stage event.
            for suffix, value in [('stdout', getattr(e, 'stdout', '') or ''), ('stderr', getattr(e, 'stderr', '') or '')]:
                (out / (name + '.' + suffix)).write_text(value.decode(errors='replace') if isinstance(value, bytes) else value)
            code = 124 if isinstance(e, subprocess.TimeoutExpired) else 130
            report['commands'].append(dict(name=name, argv=argv, exit_code=code, elapsed_seconds=time.monotonic()-started))
            emit(name, 'failed', exit_code=code, elapsed_seconds=time.monotonic()-started, error_kind='deadline_exceeded' if code == 124 else 'command_interrupted')
            write()
            raise ValueError(name + ' did not complete; output retained') from None
        (out / (name + '.stdout')).write_text(p.stdout)
        (out / (name + '.stderr')).write_text(p.stderr)
        report['commands'].append(dict(name=name, argv=argv, exit_code=p.returncode, elapsed_seconds=time.monotonic() - started))
        emit(name, 'completed', exit_code=p.returncode, elapsed_seconds=time.monotonic()-started)
        value = json.loads(p.stdout[p.stdout.rfind('\n{')+1:] if '\n{' in p.stdout else p.stdout[p.stdout.find('{'):])
        rel = value['evidence']
        rel = rel if rel.endswith('/report.json') else rel + '/report.json'
        report['reports'][name] = rel
        write()
        if p.returncode or not current(ROOT / rel) or selection is not None and not selection_matches(ROOT / rel, *selection): raise ValueError(name + ' failed or noncurrent; first attempt retained')
        print(json.dumps(dict(completed=name, evidence=rel)), flush=True)
    install_cancellation()
    write()
    try:
        if a.transfer:
            started = time.monotonic()
            emit('transfer-schema', 'started')
            argv = ['node', 'scripts/implementation/check_transfer_schema.mjs']
            p = owned_run(argv, cwd=ROOT, timeout=30, grace=5)
            (out/'transfer-schema.stdout').write_text(p.stdout)
            (out/'transfer-schema.stderr').write_text(p.stderr)
            report['commands'].append(dict(name='transfer-schema', argv=argv, exit_code=p.returncode, elapsed_seconds=time.monotonic()-started))
            emit('transfer-schema', 'completed', exit_code=p.returncode, elapsed_seconds=time.monotonic()-started)
            value = json.loads(p.stdout)
            if p.returncode or value.get('passed') is not True or value.get('cases') != 18: raise ValueError('Transfer schema gate failed')
            report['transfer_schema_cases'] = value['cases']
            run('metadata-editor', ['make', 'metadata-editor-test'])
            # The editor native inventory contains all nine primitive metadata
            # groups plus lifecycle/HTTP/area transfer. Reuse that superset once.
            prior['metadata'] = report['reports']['metadata-editor']
        if a.http:
            road_grep = 'road template builder|saved road section metadata|road metadata lost'
            for project in ['chromium-desktop', 'firefox-desktop']:
                for label, base in [('root', '/'), ('subpath', '/maps-service/')]:
                    run('road-'+project+'-'+label, ['python3', 'scripts/implementation/probe_roads.py', '--native-bridge', 'evidence/P10/native-road-runs/20261023T020329.367850Z/results', '--browser', '--project', project, '--grep', road_grep, '--base', base], (project, base, road_grep, 3))
            for label, base in [('root', '/'), ('subpath', '/maps-service/')]:
                run('area-'+label, ['python3', 'scripts/implementation/probe_metadata_browser.py', '--project', 'chromium-desktop', '--grep', 'optional template builder', '--base', base], ('chromium-desktop', base, 'optional template builder', 1, False))
            report['reports']['roads'] = report['reports']['road-chromium-desktop-root']
        else:
            run('roads', ['python3', 'scripts/implementation/probe_roads.py', '--native-bridge', 'evidence/P10/native-road-runs/20261023T020329.367850Z/results'])
        native = ROOT / report['reports']['roads']
        d = json.loads(native.read_text())
        if not d.get('restart_recovery_passed') or 'RoutingTemplatesOwnershipAdmissionAndRecovery' not in d['integration_cases_passed']: raise ValueError('Template/restart gate absent')
        output = (native.parent / 'native-integration.stdout').read_text()
        for action in ['create', 'replace']:
            for first in ['retirement', 'write']:
                if '--- PASS: TestNativeRoads/RoutingTemplatesOwnershipAdmissionAndRecovery/AdmissionRetirementSerialization/'+action+'/'+first+'_first (' not in output: raise ValueError('Template serialization gate absent')
        if a.http and '--- PASS: TestNativeRoads/SelectionHTTPAuthorityPinsExactScopeAndStrictWire/RoutingTemplateHTTP (' not in output: raise ValueError('Routing template HTTP gate absent')
        if a.transfer:
            if 'CorrectionTemplateTransferAndAdmission' not in d['integration_cases_passed']: raise ValueError('Template transfer inventory absent')
            for action in ['import', 'correction']:
                for first in ['retirement', 'write']:
                    if '--- PASS: TestNativeRoads/CorrectionTemplateTransferAndAdmission/'+action+'/'+first+'_first (' not in output: raise ValueError('Transfer serialization gate absent')
        if a.curved_trace:
            if 'NativeCurvedBindingCorrectionAndRecovery' not in d['integration_cases_passed']: raise ValueError('Native curved correction inventory absent')
            if '--- PASS: TestReviewedCurvedTraceInterior (' not in (native.parent / 'unit-contracts.stdout').read_text(): raise ValueError('Curved trace regression absent')
        run('telemetry', ['make', 'telemetry-test'])
        prior['roads'] = report['reports']['roads']
        reuse = out / 'reuse.json'
        reuse.write_text(json.dumps(dict(reports=prior), indent=2) + '\n')
        run('regressions', ['python3', 'scripts/savedselection/regress.py', '--resume', str(reuse)])
        if report['logging_failures']: raise ValueError('Diagnostic sink failed; owned commands completed')
        if any(sha(ROOT / n) != h for n, h in report['inputs_sha256'].items()): raise ValueError('Verifier input drift')
        report['status'] = 'passed'
    except Exception as e:
        report['status'] = 'failed'
        report['errors'].append(type(e).__name__ + ': ' + str(e))
    report['finished_at_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
    write()
    print(json.dumps(dict(status=report['status'], evidence=str((out / 'report.json').relative_to(ROOT)), errors=report['errors']), indent=2))
    return bool(report['errors'])

if __name__ == '__main__': sys.exit(main())
