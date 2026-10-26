#!/usr/bin/env python3
"""Verify the selected postal adapter without parsing held polygon inputs."""
from pathlib import Path
import csv
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'scripts/dev'), str(ROOT/'scripts/implementation')]
from owned_process import run as owned_run, install_cancellation
from fixture_diagnostics import stage_event


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def main():
    rid = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT/'evidence/P04/postal-source-runs'/rid
    out.mkdir(parents=True)
    runtime = ROOT/'.tools/P04/postal-source'/rid
    runtime.mkdir(parents=True)
    go = ROOT/'.tools/go/go1.27.2-darwin-arm64/go/bin/go'
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off', GOFLAGS='-mod=readonly',
               GOPATH=str(ROOT/'.tools/go-path'), GOCACHE=str(ROOT/'.tools/go-cache'))
    inputs = [Path(__file__), go, ROOT/'go.mod', ROOT/'go.sum', ROOT/'config/data-source-selection.json',
              ROOT/'scripts/implementation/probe_postal_import.py', ROOT/'scripts/dev/owned_process.py',
              ROOT/'scripts/implementation/fixture_diagnostics.py']
    inputs += [p for folder in ['internal', 'cmd']
               for p in (ROOT/folder).rglob('*') if p.suffix in {'.go', '.sql'}]
    report = dict(status='running', run_id=rid, commands=[], errors=[], reports={}, inputs_sha256={},
                  production_admitted=False, production_ready=False,
                  scope='Selected actual postal sample and office CSV adapter, exact-source reuse, independent source-row/geometry comparison and inactive native staging. Synthetic engineering coverage only. No source admission, national import/build, complete directory quality, approved coverage, browser or production acceptance.')
    clock = time.monotonic()
    install_cancellation()

    def rel(p): return str(p.resolve().relative_to(ROOT))

    def save():
        report['artifacts_sha256'] = {str(p.relative_to(out)): sha(p) for p in out.rglob('*') if p.is_file() and p.name != 'report.json'}
        (out/'report.json').write_text(json.dumps(report, indent=2)+'\n')

    def call(stage, argv, timeout=120, expected=0):
        stage_event(out, rid, stage, 'started', operation='postal_source_verification')
        at = time.monotonic()
        p = owned_run([str(x) for x in argv], cwd=ROOT, env=env, timeout=timeout, grace=10)
        (out/(stage+'.stdout')).write_text(p.stdout)
        (out/(stage+'.stderr')).write_text(p.stderr)
        report['commands'].append(dict(stage=stage, argv=[str(x) for x in argv], exit_code=p.returncode, expected_exit_code=expected, elapsed_seconds=time.monotonic()-at))
        stage_event(out, rid, stage, 'completed', operation='postal_source_verification', elapsed_seconds=time.monotonic()-at,
                    exit_code=p.returncode, error_kind='none' if p.returncode == expected else 'command_failed')
        save()
        if p.returncode != expected:
            raise ValueError('command_failed:'+stage)
        return p.stdout

    try:
        selection = json.loads((ROOT/'config/data-source-selection.json').read_text())
        selected = next(x for x in selection['sources'] if x['id'] == selection['default_by_role']['postal_polygon_candidate'])
        directory = next(x for x in selection['sources'] if x['id'] == selection['default_by_role']['postal_office_lookup'])
        if not selected['use_for_new_polygon_parse'] or selected['id'] != 'postal-boundary-kaggle-geojson':
            raise ValueError('source_selection_changed')
        for source in [selected, directory]:
            for row in source['files']:
                p = ROOT/row['path']
                if p.stat().st_size != row['bytes'] or sha(p) != row['sha256']:
                    raise ValueError('selected_source_drift')
                inputs.append(p)
        inspection = ROOT/'evidence/P01/postal-inspection/20261019T085855.244526Z/report.json'
        old = json.loads(inspection.read_text())
        if old['errors'] or old['outcome'] != 'inventory_completed_not_admitted' or len(old['commands']) != 4 or any(c['exit_code'] != 0 for c in old['commands']):
            raise ValueError('sample_origin_unpassed')
        # Reuse exact parser/config/output closure, not a new polygon parse.
        for name, want in old['inputs_sha256'].items():
            if sha(ROOT/name) != want: raise ValueError('sample_parser_drift')
            inputs.append(ROOT/name)
        for name, want in old['artifacts_sha256'].items():
            if sha(inspection.parent/name) != want: raise ValueError('sample_artifact_drift')
            inputs.append(inspection.parent/name)
        sample = inspection.parent/'0-sample.geojson'
        if old['source_sha256'][Path(selected['files'][0]['path']).name] != selected['files'][0]['sha256']:
            raise ValueError('sample_source_mismatch')
        inputs.append(inspection)
        report['sample_reuse'] = dict(report=rel(inspection), sample=rel(sample), selected_parent_sha256=selected['files'][0]['sha256'],
                                    polygon_parses_executed=0, held_sources_parsed=[])
        report['inputs_sha256'] = {rel(p): sha(p) for p in inputs}
        save()
        call('unit-race', [go, 'test', '-race', '-count=1', '-json', './internal/ingestion', './cmd/maps-postal-source'], 90)
        call('vet', [go, 'vet', '-tags', 'integration', './internal/ingestion', './internal/graphupgrade', './internal/catalogue', './cmd/maps-postal-source'], 90)
        binary = runtime/'maps-postal-source'
        call('build', [go, 'build', '-trimpath', '-buildvcs=false', '-o', binary, './cmd/maps-postal-source'], 90)
        report['binary_sha256'] = {rel(binary): sha(binary)}
        source = ROOT/directory['files'][0]['path']
        argv = [binary, '--directory', source, '--directory-sha256', directory['files'][0]['sha256'], '--sample', sample, '--sample-sha256', sha(sample)]
        raw = call('actual-source', argv, 25)
        candidate = out/'candidate.json'
        parents={'directory':{'path':rel(source),'sha256':directory['files'][0]['sha256']},'boundaries':{'path':rel(sample),'sha256':sha(sample)}}
        candidate.write_text(raw.rstrip()[:-1]+',\"parents\":'+json.dumps(parents)+'}\n')
        data = json.loads(raw, parse_float=str)
        actual = data['candidate']
        original = json.loads(sample.read_text(), parse_float=str)
        pins = {f['properties']['Pincode'] for f in original['features']}
        expected = []
        scanned = 0
        with source.open(newline='') as f:
            reader = csv.reader(f)
            next(reader)
            for n, row in enumerate(reader, 1):
                scanned = n
                if row[4] in pins:
                    expected.append(dict(ordinal=n, source_office_id=f'directory-row-{n:06d}', values=row))
        if expected != actual['office_source_rows'] or scanned != actual['directory_rows_scanned']:
            raise ValueError('independent_directory_oracle_failed')
        if len(actual['boundaries']['features']) != len(original['features']):
            raise ValueError('source_feature_loss')
        for mapped, prior in zip(actual['boundaries']['features'], original['features']):
            if mapped['geometry'] != prior['geometry'] or mapped['properties']['source_properties'] != prior['properties']:
                raise ValueError('source_geometry_or_property_change')
        for office, row in zip(actual['directory']['offices'], expected):
            if office['postal_code'] != row['values'][4] or office['name'] != row['values'][3] or office['status'] != 'unknown':
                raise ValueError('source_identity_or_unknown_changed')
        report['independent_oracle'] = dict(selected_pins=sorted(pins), directory_rows=scanned, offices=len(expected), boundaries=len(original['features']),
                                            source_geometry_and_properties_preserved=True, all_office_statuses_unknown=True)
        bad = argv.copy()
        bad[bad.index('--directory-sha256')+1] = '0'*64
        refusal = json.loads(call('wrong-hash-control', bad, 25, expected=1))
        if refusal['code'] != 'SOURCE_HASH_MISMATCH': raise ValueError('wrong_hash_not_first')
        raw_child = call('native-postal', [sys.executable, ROOT/'scripts/implementation/probe_postal_import.py', '--source-candidate', candidate], 300)
        child = json.loads(raw_child)
        if child['status'] != 'passed': raise ValueError('native_source_import_failed')
        path = ROOT/child['evidence']
        path = path if path.name == 'report.json' else path/'report.json'
        report['reports']['native_postal'] = rel(path)
        report['reports_sha256'] = {'native_postal': sha(path)}
        report['status'] = 'passed'
    except Exception as error:
        report['status'] = 'failed'
        report['errors'].append(str(error) if isinstance(error, ValueError) else type(error).__name__)
    if any(sha(ROOT/n) != h for n, h in report['inputs_sha256'].items()):
        report['status'] = 'failed'
        report['errors'].append('source_drift')
    report['elapsed_seconds'] = time.monotonic()-clock
    save()
    print(json.dumps(dict(status=report['status'], evidence=rel(out/'report.json'), errors=report['errors']), indent=2), flush=True)
    return report['status'] != 'passed'


if __name__ == '__main__':
    raise SystemExit(main())
