#!/usr/bin/env python3
"""Exercise actual bounded filesystems/OOM under the development supervisor."""
from pathlib import Path
import errno
import importlib.util
import json
import secrets
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('lifecycle', ROOT/'scripts/dev/lifecycle.py')
dev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dev)


def main():
    common = dev.inputs
    extra = [Path(__file__), ROOT/'config/technology/P02-candidates.json']
    dev.inputs = lambda: {**common(), **{str(p.relative_to(ROOT)): dev.sha(p) for p in extra}}
    runner = dev.Runner('P03-T019-contained-resources')
    target = ROOT/'evidence/P03/resource-constraints'/runner.path.name
    target.parent.mkdir(parents=True, exist_ok=True)
    runner.path.rename(target)
    runner.path = target
    runtime = ROOT/'.tools/P03/resource-constraints'/target.name
    workspace = runtime/'workspace'
    workspace.mkdir(parents=True)
    (workspace/'.tools').mkdir()
    for relative in ['scripts/dev/prepare_stack.py', 'scripts/dev/lifecycle.py',
                     'config/toolchain/stack-images.json', 'go.mod', 'go.sum']:
        source = ROOT/relative
        if source.exists():
            destination = workspace/relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
    label = 'mapsservice.p03.resources'
    token = secrets.token_hex(8)
    prefix = 'maps-resources-'+token
    volume, sentinel = prefix+'-state', prefix+'-sentinel'
    created = []
    cases = []
    runner.report.update(cases_passed=cases, scope='Actual tiny tmpfs ENOSPC, kernel cgroup OOM and supervisor/recovery; synthetic checkpoints only, no whole-VM starvation or production capacity.', production_ready=False)
    preserved = {p:dev.sha(ROOT/p) for p in ['Self-Hosted Maps Server Prompt.md', 'maps-deep-research-report.md',
                  'go.mod', 'go.sum', 'apps/web/package-lock.json', 'tools/api-types/package-lock.json']}
    image = json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
    runner.report['fixture_image_pin'] = image
    status = 'failed'

    def call(name, argv, **kwargs):
        return runner.call(name, argv, timeout=kwargs.pop('timeout', 30), **kwargs)

    def docker(name, memory='64m', tmpfs='8m', mounts=(), code=None, detach=False):
        argv = ['docker', 'run', '--name', name, '--pull', 'never', '--label', label+'='+token,
                '--platform', 'linux/arm64', '--network', 'none', '--read-only', '--memory', memory,
                '--memory-swap', memory, '--cpus', '.5', '--pids-limit', '32', '--cap-drop', 'ALL',
                '--security-opt', 'no-new-privileges:true', '--tmpfs', '/workspace/.tools:rw,size='+tmpfs,
                '--mount', 'type=bind,src='+str(workspace)+',dst=/workspace,readonly',
                '--mount', 'type=volume,src='+volume+',dst=/state',
                '--mount', 'type=volume,src='+sentinel+',dst=/sentinel,readonly']
        for mount in mounts:
            argv += ['--mount', mount]
        if detach:
            argv += ['--detach']
        argv += [image, 'python3', '-B', '-c', code or 'import time;time.sleep(240)']
        output, exit_code = call('start-'+name, argv, required=False)
        # Inspect rather than assuming a failed Docker client created nothing.
        _, exists = call('exists-'+name, ['docker', 'container', 'inspect', name], required=False)
        if not exists:
            created.append(('container', name))
        return output, exit_code

    def execute(name, code, required=True):
        return call('exec-'+name, ['docker', 'exec', name, 'python3', '-B', '-c', code], required=required)

    try:
        endpoint, _ = call('local-engine', ['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
        if not endpoint.startswith('unix://') or runner.env.get('DOCKER_HOST') or runner.env.get('DOCKER_CONTEXT'):
            raise ValueError('Local Unix Docker context required')
        before, _ = call('preexisting-containers', ['docker','ps','--all','--quiet','--no-trunc'])
        runner.report['preexisting_containers'] = before.splitlines()
        for name in [volume, sentinel]:
            call('create-'+name, ['docker','volume','create','--label',label+'='+token,name])
            created.append(('volume', name))
        marker = 'synthetic-resource-sentinel-'+token
        call('write-sentinel', ['docker','run','--rm','--pull','never','--network','none','--read-only',
             '--memory','64m','--memory-swap','64m','--cpus','.5','--pids-limit','32','--cap-drop','ALL',
             '--mount','type=volume,src='+sentinel+',dst=/sentinel',image,'python3','-c',
             "from pathlib import Path;Path('/sentinel/value').write_text("+repr(marker)+")"])
        low = prefix+'-disk'
        _, code = docker(low, detach=True)
        if code:
            raise ValueError('Failed to start constrained filesystem fixture')
        observed, _ = execute(low, "import os,json;from pathlib import Path;print(json.dumps({'tmpfs':os.statvfs('/workspace/.tools').f_bavail*os.statvfs('/workspace/.tools').f_frsize,'cgroup_memory':Path('/sys/fs/cgroup/memory.max').read_text().strip()}))")
        runner.report['observed_constraints'] = json.loads(observed)
        if not 0 < runner.report['observed_constraints']['tmpfs'] <= 8*1024*1024 or runner.report['observed_constraints']['cgroup_memory'] != str(64*1024*1024):
            raise ValueError('Actual resource limits differ from fixture declaration')
        # This is the actual build-preparation entry point, with no patched
        # statvfs or executable substitution. It must reject before any build.
        output, code = call('actual-constrained-prepare', ['docker','exec',low,'python3','-B',
             '/workspace/scripts/dev/prepare_stack.py','--runtime','.tools/bounded'], required=False)
        err = (runner.path/(str(len(runner.report['commands'])-1)+'.stderr')).read_text()
        if not code or 'disk' not in err.lower() or 'runtime' not in err.lower() or '5000000000' not in err:
            raise ValueError('Actual prepare failed without identifying constrained runtime disk and required bytes')
        result, _ = execute(low, "from pathlib import Path;assert not Path('/workspace/.tools/bounded').exists();print('no-partial-runtime-created')")
        cases.append('ActualConstrainedRuntimeRejectedBeforeBuildOrMutation')
        # Build a real current Go application artifact, then exercise a late
        # disk shortage while staging those bytes through a supervised child.
        binary = runtime/'maps-edge'
        go = str(ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go')
        call('actual-go-build', [go,'build','-trimpath','-buildvcs=false','-o',str(binary),'./cmd/maps-edge'],
             env=dict(runner.env,CGO_ENABLED='0',GOOS='linux',GOARCH='arm64'), timeout=90)
        if binary.stat().st_size <= 8*1024*1024:
            raise ValueError('Actual artifact does not exceed the tiny filesystem')
        runner.report['built_artifact'] = dict(path=str(binary.relative_to(ROOT)),size=binary.stat().st_size,sha256=dev.sha(binary))
        call('copy-artifact-input', ['docker','cp',str(binary),low+':/state/maps-edge'])
        execute(low, "from pathlib import Path;Path('/state/checkpoint').write_text('acknowledged-revision-7')")
        copy_code = """import errno,hashlib,json,shutil,sys
from pathlib import Path
p=Path('/workspace/.tools/maps-edge')
try:
 shutil.copyfile('/state/maps-edge',p)
except OSError as e:
 print(json.dumps({'errno':e.errno,'partial_bytes':p.stat().st_size,'checkpoint':Path('/state/checkpoint').read_text()}),flush=True)
 sys.exit(73 if e.errno==errno.ENOSPC else 74)
print(json.dumps({'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'checkpoint':Path('/state/checkpoint').read_text()}))
"""
        out, code = execute(low, copy_code, required=False)
        failure = json.loads(out)
        if code != 73 or failure['errno'] != errno.ENOSPC or failure['partial_bytes'] <= 0 or failure['checkpoint'] != 'acknowledged-revision-7':
            raise ValueError('Missing real ENOSPC/partial/checkpoint observation')
        runner.report['disk_failure'] = failure
        cases.append('RealArtifactStagingENOSPCPreservesAcknowledgedCheckpoint')
        # The kernel, rather than a fake exit status, must kill a capped child.
        oom = prefix+'-oom'
        out, code = docker(oom, code="""from pathlib import Path
import json
print(json.dumps({'memory_max':Path('/sys/fs/cgroup/memory.max').read_text().strip(),'checkpoint':Path('/state/checkpoint').read_text()}),flush=True)
chunks=[]
for i in range(192): chunks.append(bytearray(1024*1024))
raise SystemExit('Expected bounded cgroup OOM did not occur')
""")
        inspect, _ = call('oom-kernel-evidence', ['docker','inspect','--format','{{json .State}}',oom])
        state = json.loads(inspect)
        runner.report['oom_state'] = state
        runner.report['oom_initial'] = json.loads(out)
        if code != 137 or state['OOMKilled'] is not True or state['ExitCode'] != 137:
            raise ValueError('Missing actual kernel-confirmed contained OOM')
        cases.append('SupervisorObservesKernelConfirmedContainedMemoryFailure')
        # Retry the same staging operation with enough bounded space, using
        # the original persistent state; no reset or checkpoint rewrite.
        recovered = prefix+'-recovered'
        _, code = docker(recovered, memory='128m', tmpfs='32m', detach=True)
        if code:
            raise ValueError('Failed to start recovery fixture')
        out, _ = execute(recovered, copy_code)
        recovery = json.loads(out)
        if recovery != dict(sha256=dev.sha(binary),checkpoint='acknowledged-revision-7'):
            raise ValueError('Retry changed artifact or acknowledged checkpoint')
        runner.report['recovery'] = recovery
        cases.append('RetryWithBoundedResourcesResumesWithoutReset')
        out, _ = execute(recovered,"from pathlib import Path;print(Path('/sentinel/value').read_text())")
        if out != marker or preserved != {p:dev.sha(ROOT/p) for p in preserved}:
            raise ValueError('Independent sentinel, originals or locks changed')
        after, _ = call('preexisting-containers-after',['docker','ps','--all','--quiet','--no-trunc'])
        if not set(before.splitlines()) <= set(after.splitlines()):
            raise ValueError('Pre-existing container disappeared during isolated run')
        runner.report.update(independent_volume_preserved=True,original_sources_and_locks_preserved=True,preexisting_containers_preserved=True)
        cases.append('IndependentVolumeOriginalsLocksAndExistingResourcesPreserved')
        status = 'passed'
    except Exception as exc:
        runner.report['errors'].append(type(exc).__name__+': '+str(exc))
    finally:
        for kind, name in reversed(created):
            expression = '.Config.Labels' if kind=='container' else '.Labels'
            actual, code = call('verify-owner-'+name,['docker',kind,'inspect','--format','{{index '+expression+' "'+label+'"}}',name],required=False)
            if not code and actual == token:
                _, code = call('cleanup-'+name,['docker','rm','--force',name] if kind=='container' else ['docker','volume','rm',name],required=False)
                if code:
                    runner.report['errors'].append('Owned cleanup failed: '+name)
            else:
                runner.report['errors'].append('Owner mismatch; resource retained: '+name)
        if runner.report['errors']:
            status = 'failed'
        runner.report['source_sha256'] = preserved
        status = runner.finish(status)
    print(json.dumps(dict(evidence=str((runner.path/'report.json').relative_to(ROOT)),status=status,cases_passed=cases,errors=runner.report['errors']),indent=2))
    return status != 'passed'


if __name__ == '__main__':
    raise SystemExit(main())
