#!/usr/bin/env python3
"""Audit retained native route proof and selectively validate its exact schema inventory."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/dev'))
from owned_process import run as owned_run, install_cancellation


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native-report', type=Path, required=True)
    parser.add_argument('--schema-baseline', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    install_cancellation()
    parent = args.native_report.resolve()
    parent.relative_to(ROOT / 'evidence/P09/directions-runs')
    baseline = args.schema_baseline.resolve()
    baseline.relative_to(ROOT / 'evidence')
    out = args.output.resolve()
    out.relative_to(ROOT / 'evidence')
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    report = dict(status='running', operation='route_metadata_acceptance', stage='audit',
                  run_id=out.name, started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                  inputs_sha256={}, artifacts=[], commands=[], errors=[], production_ready=False)
    def artifact(path):
        path = path.resolve()
        path.relative_to(ROOT)
        report['artifacts'].append(dict(path=str(path.relative_to(ROOT)), sha256=sha(path)))
    try:
        native = json.loads(parent.read_text())
        if native['status'] != 'failed' or native['errors'] != ['ValueError: schema failed; retained logs']:
            raise ValueError('expected_retained_schema_inventory_failure')
        if native.get('cases_passed') != ['NativeRepeatedRouteDenseMetadataProfile']:
            raise ValueError('native_selection')
        changed = {'scripts/directions/probe.py', 'scripts/directions/check-schema.mjs'}
        for name, want in native['inputs_sha256'].items():
            source = ROOT / name
            if name in changed:
                source = baseline / (name + '.snapshot')
                if sha(source) != want:
                    raise ValueError('historical_schema_source')
                report['inputs_sha256'][str(source.relative_to(ROOT))] = want
                report['inputs_sha256'][name] = sha(ROOT / name)
            else:
                if sha(source) != want:
                    raise ValueError('native_input_drift:' + name)
                report['inputs_sha256'][name] = want
        report['inputs_sha256'][str(Path(__file__).relative_to(ROOT))] = sha(Path(__file__))
        report['inputs_sha256']['scripts/dev/owned_process.py'] = sha(ROOT / 'scripts/dev/owned_process.py')
        for name, want in native['artifacts_sha256'].items():
            path = parent.parent / name
            if sha(path) != want:
                raise ValueError('native_artifact_drift')
            artifact(path)
        artifact(parent)
        for command in native['commands']:
            if command.get('exit_code', 0) and command['name'] != 'schema':
                raise ValueError('other_native_failure')
        log = (parent.parent / 'native.stdout').read_text()
        if '--- PASS: TestNativeDirections/NativeRepeatedRouteDenseMetadataProfile' not in log or '\nFAIL' in log:
            raise ValueError('native_test_not_passed')
        build = next(c for c in native['commands'] if c['name'] == 'native-test')['argv']
        runtime = Path(build[build.index('-o') + 1]).parent
        runtime.relative_to(ROOT / '.tools/P09/directions')
        for name, want in native['candidate_files_sha256'].items():
            path = runtime / name
            if sha(path) != want:
                raise ValueError('candidate_drift')
            artifact(path)
        for name in ['routing.test', 'maps-graph', 'maps-graph-host']:
            artifact(runtime / name)
        profile = json.loads((parent.parent / 'results/metadata-route-profile.json').read_text())
        if profile['status'] != 'passed' or profile['errors'] or not profile['route_geometry_eta_unchanged']:
            raise ValueError('native_profile')
        spans = profile['path']['Spans']
        # Independently recompute every allowed interval occurrence from the
        # retained pinned path and declared record rules, not expected count only.
        expected = {}
        for identity, rule in profile['record_rules'].items():
            matches = []
            for i, span in enumerate(spans):
                if span['edge_id'] not in rule['edges']:
                    continue
                lo, hi = sorted([span['from_ppm'], span['to_ppm']])
                lo, hi = max(lo, rule['from_ppm']), min(hi, rule['to_ppm'])
                if lo >= hi:
                    continue
                begin, end = (hi, lo) if span['from_ppm'] > span['to_ppm'] else (lo, hi)
                matches.append(dict(kind='road_interval', sequence=i, edge_id=span['edge_id'], from_ppm=begin, to_ppm=end))
            if matches:
                expected[identity] = matches
        if expected != profile['expected_occurrences'] or set(expected) != set(profile['complete_allowed_ids']):
            raise ValueError('independent_occurrence_oracle')
        if len(spans) < 40 or profile['repeated_traversals'] < 25 or len(expected) < 45:
            raise ValueError('insufficient_native_density')
        if profile['short_driver_calls'] != profile['long_driver_calls'] or profile['long_driver_calls'] > 8 or profile['direct_enrichment_native_calls'] != 0:
            raise ValueError('query_fanout')
        pages = profile['http_pages']
        if sum(p['items'] for p in pages) != len(expected) or any(p['bytes'] > 262144 or p['driver_calls'] != profile['long_driver_calls'] for p in pages):
            raise ValueError('pagination_budget')
        engine = {}
        for field in ['route_only_native_transport', 'route_with_metadata_native_transport']:
            rows = profile[field]
            for row in rows:
                path = parent.parent / 'results/engine' / row['artifact']
                if json.loads(path.read_text()) != row['timing'] or row['timing']['status'] != 200:
                    raise ValueError('native_timing_oracle')
            engine[field] = dict(route_http_ms=sum(row['timing']['elapsed_ms'] for row in rows if '-route.timing.' in row['artifact']),
                                 all_native_http_ms=sum(row['timing']['elapsed_ms'] for row in rows), observations=len(rows))
        argv = ['node', 'scripts/directions/check-schema.mjs', str(parent.parent / 'results/directions.json'),
                str(runtime / 'schema/package.json'), '--metadata-profile']
        result = owned_run(argv, cwd=ROOT, timeout=30)
        (out / 'schema.stdout').write_text(result.stdout)
        (out / 'schema.stderr').write_text(result.stderr)
        report['commands'].append(dict(argv=argv, exit_code=result.returncode))
        if result.returncode:
            raise ValueError('selective_schema_failed')
        schema = json.loads(result.stdout)
        if not schema['passed'] or schema['native_responses'] != 2 or schema['negative_controls'] != 6:
            raise ValueError('schema_inventory')
        report.update(status='passed', native_report=str(parent.relative_to(ROOT)),
            native_suite_reexecuted=False, selective_schema_retry=True,
            native_counts=dict(spans=len(spans), repeated=profile['repeated_traversals'], allowed_records=len(expected), pages=len(pages), driver_calls=profile['long_driver_calls']),
            native_transport=engine, incremental_enrichment_ms=profile['incremental_enrichment_ms'],
            route_only_client_ms=profile['native_route_only_ms'],
            native_path_verification_ms=profile['native_path_verification_ms'],
            route_plus_first_metadata_client_ms=profile['native_route_with_metadata_ms'] + profile['native_path_verification_ms'] + profile['incremental_enrichment_ms'],
            route_plus_complete_http_metadata_client_ms=profile['native_route_with_metadata_ms'] + profile['http_total_ms'],
            scope='Complete original bounded native long/repeated route dense-metadata diagnostic, using retained passed native execution plus selective exact schema validation. The parent remains failed. No full ordinary directions/browser run, Java, source, rated load, deployment or whole-unit acceptance.')
        for name, want in report['inputs_sha256'].items():
            if sha(ROOT / name) != want:
                raise ValueError('input_drift')
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        report.update(status='failed', error_kind='proof_unavailable')
        report['errors'].append(str(error) if isinstance(error, ValueError) else type(error).__name__)
    report.update(duration_seconds=time.monotonic() - started, finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    for path in out.iterdir():
        if path.is_file():
            artifact(path)
    (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(status=report['status'], evidence=str((out / 'report.json').relative_to(ROOT)), errors=report['errors']), indent=2))
    return report['status'] != 'passed'


if __name__ == '__main__':
    raise SystemExit(main())
