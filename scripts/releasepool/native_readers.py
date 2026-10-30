#!/usr/bin/env python3
"""Selected actual-engine physical-reader lifetime check; no country builds."""
from pathlib import Path
import datetime as dt
import hashlib
import json
import os
import secrets
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/dev'))
sys.path.insert(0, str(ROOT / 'scripts/testing'))
from owned_process import install_cancellation, run as owned_run
from go_closure import project_inputs


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(managed_host=False, managed_retained=False):
    install_cancellation()
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    family = 'managed-retained-engine-host' if managed_retained else 'managed-engine-host' if managed_host else 'native-engine-readers'
    package = './internal/releasestartup' if managed_host or managed_retained else './internal/nativelease'
    test = 'TestNativeManagedRetainedGraphIsolation' if managed_retained else 'TestNativeManagedGraphHostLifecycle' if managed_host else 'TestNativeValhallaInheritedReadersAndDrain'
    out = ROOT / 'evidence/P13' / family / stamp
    runtime = ROOT / '.tools/P13' / family / stamp
    out.mkdir(parents=True)
    runtime.mkdir(parents=True)
    go = ROOT / '.tools/go/go1.27.2-darwin-arm64/go/bin/go'
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off', GOMAXPROCS='2',
               GOFLAGS='-mod=readonly -p=2', GOPATH=str(ROOT / '.tools/go-path'),
               GOCACHE=str(ROOT / '.tools/go-cache'))
    name = 'maps-native-readers-' + secrets.token_hex(6)
    label = 'mapsservice.native.reader.run'
    report = dict(status='running', run_id=stamp, commands=[], errors=[],
                  started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                  scope='One actual pinned Valhalla foreground child against retained tiny G1 files. Inherited lock identity, source-pinned route and exact stop/reap; no host activation, complete references, collector or production acceptance.',
                  production_ready=False)
    if managed_host:
        report['scope'] = 'Explicit single-bundle managed Linux Valhalla configuration, exact release/file/executable binding, child listener ownership, refusal, shutdown/cancel/reap/restart. Database and other-provider full product startup, complete references, collector and production acceptance remain open.'
    if managed_retained:
        report['scope'] = 'Two actual sealed G1/G2 graphs in one Linux namespace, separately pinned runtime relocation and one physical lease store; independent routes, refusal, isolated and concurrent native drain/restart. Full retained DB/map/search composition and collector/production acceptance remain open.'
    started = time.monotonic()
    attempted = False
    inputs = {}

    def call(stage, argv, timeout=60, custom=None, required=True):
        began = time.monotonic()
        try:
            p = owned_run([str(x) for x in argv], cwd=ROOT, env=custom or env,
                          timeout=timeout, grace=3)
            stdout, stderr, code = p.stdout, p.stderr, p.returncode
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout.decode() if isinstance(exc.stdout, bytes) else exc.stdout or ''
            stderr = exc.stderr.decode() if isinstance(exc.stderr, bytes) else exc.stderr or ''
            code = 124
        (out / (stage + '.stdout')).write_text(stdout)
        (out / (stage + '.stderr')).write_text(stderr)
        report['commands'].append(dict(name=stage, argv=[str(x) for x in argv],
                                       exit_code=code, elapsed_seconds=time.monotonic() - began))
        if code and required:
            raise ValueError(stage + '_failed')
        return stdout, code

    try:
        context, _ = call('local-context', ['docker', 'context', 'inspect', '--format', '{{.Endpoints.docker.Host}}'])
        if not context.strip().startswith('unix://') or os.environ.get('DOCKER_HOST') or os.environ.get('DOCKER_CONTEXT'):
            raise ValueError('local_unix_context_required')
        existing, _ = call('preexisting', ['docker', 'ps', '--all', '--quiet', '--no-trunc'])
        original = ROOT / 'evidence/P09/graph-runs/20261020T124650.910042Z/report.json'
        previous = json.loads(original.read_text())
        if previous.get('status') != 'passed':
            raise ValueError('tiny_graph_prerequisite_failed')
        graph = ROOT / previous['runtime_directory'] / 'g1'
        pins = {n.removeprefix('g1/'): h for n, h in previous['candidate_files_sha256'].items() if n.startswith('g1/')}
        files = [Path(__file__), ROOT / 'scripts/releasepool/native.py', original,
                 ROOT / 'scripts/dev/owned_process.py', ROOT / 'go.mod', ROOT / 'go.sum']
        files += project_inputs(ROOT, go, env, [package], report)
        inputs = {str(p.relative_to(ROOT)): sha(p) for p in sorted(set(files))}
        if set(pins) != {str(p.relative_to(graph)) for p in graph.rglob('*') if p.is_file()} or len(pins) != 8:
            raise ValueError('tiny_graph_file_closure_changed')
        if managed_retained:
            for n, h in previous['candidate_files_sha256'].items():
                if n.startswith('g2/'):
                    path = ROOT / previous['runtime_directory'] / n
                    if sha(path) != h:
                        raise ValueError('tiny_second_graph_input_drift')
                    inputs[str(path.relative_to(ROOT))] = h
        for n, h in pins.items():
            if sha(graph / n) != h:
                raise ValueError('tiny_graph_input_drift')
            inputs[str((graph / n).relative_to(ROOT))] = h
        report['inputs_sha256'] = inputs
        for n in inputs:
            p = out / 'inputs' / (n + '.snapshot')
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes((ROOT / n).read_bytes())
        binary = runtime / 'readers.test'
        call('build-native', [go, 'test', '-tags', 'integration', '-c', '-o', binary, package],
             timeout=120, custom=dict(env, CGO_ENABLED='0', GOOS='linux', GOARCH='arm64'))
        report['binary_sha256'] = sha(binary)
        image = previous['engine_image']
        report.update(engine_image=image, runtime_directory=str(runtime.relative_to(ROOT)))
        attempted = True
        extra_mounts = ['--mount', 'type=bind,src=' + str(graph.parent / 'g2') + ',dst=/fixtures/g2,readonly'] if managed_retained else []
        call('native-readers', ['docker', 'run', '--name', name, '--label', label + '=' + stamp,
             '--network', 'none', '--platform', 'linux/arm64', '--pull', 'never',
             '--memory', '512m', '--memory-swap', '512m', '--cpus', '1', '--pids-limit', '128',
             '--read-only', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges:true',
             '--log-driver', 'local', '--log-opt', 'max-size=4m', '--log-opt', 'max-file=1', '--log-opt', 'compress=false',
             '--tmpfs', '/tmp:rw,size=32m', '--env', 'MAPS_NATIVE_READER_FIXTURE=owned-disposable',
             '--mount', 'type=bind,src=' + str(graph) + ',dst=/data,readonly',
             '--mount', 'type=bind,src=' + str(binary) + ',dst=/readers.test,readonly',
             *extra_mounts, '--entrypoint', '/readers.test', image, '-test.v', '-test.run',
             '^' + test + '$', '-test.timeout', '125s' if managed_retained else '95s' if managed_host else '45s'], timeout=135 if managed_retained else 105 if managed_host else 55)
        raw = (out / 'native-readers.stdout').read_text()
        expected = 'listener_owned=true restart=true cancelled_drain_refused=true reap_retry=true payloads_unchanged=true dead_child_refused=true' if managed_host else 'stopped_and_reaped=true listener_absent=true payloads_unchanged=true'
        if managed_retained:
            expected = 'independent_routes=true runtime_mutation_refused=true old_drain_isolated=true shared_executable_protected=true restart=true all_reaped=true payloads_unchanged=true'
        if '--- PASS: ' + test + ' (' not in raw or expected not in raw:
            raise ValueError('native_reader_inventory_missing')
        bounds, _ = call('bounds', ['docker', 'inspect', '--format', '{{json .State}} memory={{.HostConfig.Memory}} cpus={{.HostConfig.NanoCpus}} pids={{.HostConfig.PidsLimit}}', name])
        if 'memory=536870912 cpus=1000000000 pids=128' not in bounds:
            raise ValueError('native_bounds_changed')
        report['native_readers_passed'] = True
    except Exception as exc:
        report['errors'].append(type(exc).__name__ + ': ' + str(exc))
    finally:
        if attempted:
            try:
                owner, _ = call('cleanup-owner', ['docker', 'inspect', '--format', '{{index .Config.Labels "' + label + '"}}', name])
                if owner.strip() != stamp:
                    raise ValueError('owned_container_identity_changed')
                call('native-logs', ['docker', 'logs', '--tail', '80', name], required=False)
                call('cleanup-container', ['docker', 'rm', '--force', name])
            except Exception as exc:
                report['errors'].append(type(exc).__name__ + ': ' + str(exc))
        try:
            after, _ = call('preexisting-after', ['docker', 'ps', '--all', '--quiet', '--no-trunc'])
            if 'existing' in locals() and not set(existing.splitlines()) <= set(after.splitlines()):
                raise ValueError('preexisting_container_missing')
            if any(not (ROOT / n).is_file() or sha(ROOT / n) != h for n, h in inputs.items()):
                raise ValueError('input_drift')
        except Exception as exc:
            report['errors'].append(type(exc).__name__ + ': ' + str(exc))
        if not report['errors'] and report.get('native_readers_passed'):
            # Only this verified successful build is disposable. Failed builds
            # and all first-failure logs/evidence remain at their original paths.
            if sha(binary) != report['binary_sha256']:
                report['errors'].append('successful_binary_identity_changed')
            else:
                binary.unlink()
                report['successful_disposable_binary_removed'] = True
        report.update(status='passed' if not report['errors'] else 'failed',
                      finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                      elapsed_seconds=time.monotonic() - started)
        report['artifacts_sha256'] = {str(p.relative_to(out)): sha(p) for p in out.rglob('*') if p.is_file()}
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(status=report['status'], evidence=str((out / 'report.json').relative_to(ROOT)), errors=report['errors'])))
    return report['status'] != 'passed'


if __name__ == '__main__':
    raise SystemExit(main())
