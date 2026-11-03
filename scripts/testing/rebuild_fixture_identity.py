#!/usr/bin/env python3
"""Check current native test executables against executed fixture bytes.

Only unrelated integration-test drift is eligible. This executes no acceptance
test, never repairs a failed runtime result and preserves original source bytes.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
from go_closure import project_inputs

ROOT = Path(__file__).resolve().parents[2]
TARGETS = {'discovery': ('binaries_sha256', 'discovery.test'), 'routing': ('binary_sha256', 'routing.test'), 'areas': ('binary_sha256', 'areas.test'), 'postal': ('binary_sha256', 'postal.test')}
ALLOWED = {'internal/postal/cache_native_integration_test.go', 'internal/areas/compressed_native_integration_test.go', 'internal/metadata/native_integration_test.go', 'internal/metadata/outbox_crash_native_integration_test.go', 'internal/routing/analysis_native_integration_test.go'}


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--package', choices=TARGETS, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = args.report.resolve()
    report.relative_to(ROOT / 'evidence')
    output = args.output.resolve()
    output.relative_to(ROOT / 'evidence')
    output.mkdir(parents=True, exist_ok=False)
    data = json.loads(report.read_text())
    result = dict(status='failed', errors=[], native_report=str(report.relative_to(ROOT)), changed_external_tests={})
    try:
        assert (data.get('status') == 'passed' or str(data.get('outcome','')).startswith('passed_')) and not data['errors'], 'runtime_report_not_passed'
        field, name = TARGETS[args.package]
        go=ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go'
        env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off', GOOS='linux', GOARCH='arm64', CGO_ENABLED='0', GOMAXPROCS='2', GOFLAGS='-mod=readonly -p=2', GOCACHE=str(ROOT / '.tools/go-cache'), GOPATH=str(ROOT / '.tools/go-path'))
        current_inputs = {path: sha(ROOT / path) for path in data['inputs_sha256']}
        # New files in a non-owning dependency's test closure must be included
        # too. Byte-identical owning executables still remain mandatory.
        current_inputs.update({str(p.relative_to(ROOT)):sha(p) for p in project_inputs(ROOT,go,env,['./internal/'+args.package])})
        current_inputs[str(Path(__file__).relative_to(ROOT))] = sha(Path(__file__))
        for path, wanted in data['inputs_sha256'].items():
            if sha(ROOT / path) == wanted:
                continue
            assert path in ALLOWED, 'owning_input_changed:' + path
            assert not path.startswith('internal/' + args.package + '/'), 'owning_test_changed:' + path
            source = report.parent / 'inputs' / (path + '.snapshot')
            assert sha(source) == wanted, 'historical_source_mismatch'
            result['changed_external_tests'][path] = dict(historical_source=str(source.relative_to(ROOT)), sha256=wanted, current_sha256=sha(ROOT / path))
        assert result['changed_external_tests'], 'no_external_test_drift'
        command = [str(ROOT / '.tools/go/go1.27.3-darwin-arm64/go/bin/go'), 'test', '-tags', 'integration', '-c', '-o', str(output / name), './internal/' + args.package]
        started = time.monotonic()
        process = subprocess.run(command, env=env, cwd=ROOT, capture_output=True, text=True, timeout=120)
        (output / 'stdout').write_text(process.stdout)
        (output / 'stderr').write_text(process.stderr)
        assert process.returncode == 0, 'compile_failed'
        current = sha(output / name)
        assert current == data[field][name], 'executed_binary_changed'
        assert all(sha(ROOT / path) == wanted for path,wanted in current_inputs.items()), 'inputs_changed_during_compile'
        result.update(status='passed', command=command, current_sha256=current, executed_sha256=data[field][name], inputs_sha256=current_inputs, duration_seconds=time.monotonic()-started)
    except (OSError, ValueError, AssertionError, KeyError, subprocess.TimeoutExpired) as error:
        result['errors'].append(str(error))
    result['artifacts_sha256'] = {str(path.relative_to(output)): sha(path) for path in output.rglob('*') if path.is_file()}
    result['scope'] = 'Current binary identity only; no fresh native execution, no changed owning test or product proof.'
    (output / 'report.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(status=result['status'], evidence=str((output / 'report.json').relative_to(ROOT)), errors=result['errors'])))
    return result['status'] != 'passed'


if __name__ == '__main__':
    raise SystemExit(main())
