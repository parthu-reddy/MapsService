#!/usr/bin/env python3
"""Cancel the real analysis fixture and verify ownership-scoped teardown."""
from pathlib import Path
import datetime as dt, hashlib, json, os, signal, subprocess, sys, time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/dev'))
from owned_process import run as owned_run, install_cancellation


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT / 'evidence/P12/analysis-cancellation' / stamp
    out.mkdir(parents=True)
    paths = [Path(__file__), ROOT / 'scripts/analyses/probe.py', ROOT / 'scripts/dev/owned_process.py']
    inputs = {str(p.relative_to(ROOT)): sha(p) for p in paths}
    errors, commands, remaining = [], [], {}
    child, native = None, None
    install_cancellation()

    def docker(*args):
        p = owned_run(['docker', *args], cwd=ROOT, timeout=15, grace=5)
        commands.append(dict(argv=['docker', *args], exit_code=p.returncode))
        if p.returncode:
            raise ValueError('docker_inventory_unavailable')
        return p.stdout.splitlines()

    before = docker('ps', '--all', '--quiet', '--no-trunc')
    previous = set((ROOT / 'evidence/P12/analysis-runs').iterdir())
    try:
        with (out / 'fixture.stdout').open('w') as stdout, (out / 'fixture.stderr').open('w') as stderr:
            child = subprocess.Popen([sys.executable, 'scripts/analyses/probe.py'], cwd=ROOT,
                                     stdout=stdout, stderr=stderr, start_new_session=True)
            deadline = time.monotonic() + 150
            while time.monotonic() < deadline:
                created = set((ROOT / 'evidence/P12/analysis-runs').iterdir()) - previous
                if len(created) == 1:
                    native = created.pop()
                if native and (native / 'native.live.stdout').is_file() and '=== RUN' in (native / 'native.live.stdout').read_text():
                    break
                if child.poll() is not None:
                    raise ValueError('fixture_exited_before_native_cancellation_barrier')
                time.sleep(.05)
            else:
                raise ValueError('native_cancellation_barrier_timeout')
            child.send_signal(signal.SIGTERM)
            child.wait(timeout=60)
        report = json.loads((native / 'report.json').read_text())
        if child.returncode == 0 or report['status'] != 'failed' or not any(c['name'] == 'native-https' and c['exit_code'] == 130 for c in report['commands']):
            raise ValueError('cancellation_not_recorded_as_failed_native_attempt')
        label = 'mapsservice.analyses.run=' + native.name
        for kind, args in [('containers', ['ps', '--all', '--quiet']), ('networks', ['network', 'ls', '--quiet']), ('volumes', ['volume', 'ls', '--quiet'])]:
            remaining[kind] = docker(*args, '--filter', 'label=' + label)
        if any(remaining.values()):
            raise ValueError('owned_fixture_resources_remain')
        if not set(before).issubset(docker('ps', '--all', '--quiet', '--no-trunc')):
            raise ValueError('preexisting_container_missing')
    except Exception as error:
        errors.append(str(error) if isinstance(error, ValueError) else type(error).__name__)
    finally:
        if child and child.poll() is None:
            child.send_signal(signal.SIGTERM)
            try:
                child.wait(timeout=60)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                child.wait(timeout=5)
                errors.append('forced_parent_termination_requires_owned_label_review')
    if any(sha(ROOT / name) != digest for name, digest in inputs.items()):
        errors.append('current_source_drift')
    artifacts = {p.name: sha(p) for p in out.iterdir() if p.is_file()}
    if native and (native / 'report.json').is_file():
        artifacts[os.path.relpath(native / 'report.json', out)] = sha(native / 'report.json')
    result = dict(status='failed' if errors else 'passed', errors=errors, inputs_sha256=inputs,
                  artifacts_sha256=artifacts, commands=commands, remaining=remaining,
                  child_report=str((native / 'report.json').relative_to(ROOT)) if native else None,
                  scope='Actual SIGTERM during the owned native analysis test. Expected failed child is not feature acceptance. Owned labelled fixtures disappear; pre-existing containers remain.', production_ready=False)
    (out / 'report.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(status=result['status'], evidence=str((out / 'report.json').relative_to(ROOT)), errors=errors)))
    return bool(errors)


if __name__ == '__main__':
    sys.exit(main())
