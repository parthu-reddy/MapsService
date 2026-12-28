#!/usr/bin/env python3
"""Bounded, owned local development lifecycle. Application/operator binaries are Go."""
from pathlib import Path
import argparse
import datetime
import fcntl
import hashlib
import json
import os
import platform
import re
import secrets
import shutil
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/lib'))
from files import sha256 as sha
MIN_DISK = 5_000_000_000
MIN_MEMORY = 2_000_000_000
VALIDATE_CI_TIMEOUT_SECONDS = 240
LABEL = 'mapsservice.dev.owner'


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def write_json(path, value):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, indent=2)+'\n')
    temporary.replace(path)


def inputs():
    paths = [Path(__file__), ROOT/'scripts/dev/prepare_stack.py', ROOT/'scripts/dev/bootstrap.py',
             ROOT/'deploy/compose.json', ROOT/'deploy/Dockerfile.app', ROOT/'deploy/cache-health.sh',
             ROOT/'config/toolchain/foundation.json', ROOT/'config/toolchain/stack-images.json',
             ROOT/'go.mod', ROOT/'go.sum', ROOT/'contracts/openapi/maps-v1.json']
    for directory, pattern in [('cmd','*.go'), ('internal','*.go'), ('internal/platform/database/sql','*.sql'),
                               ('apps/web/src','*')]:
        paths += [p for p in (ROOT/directory).rglob(pattern) if p.is_file()]
    for directory in ['apps/web', 'tools/api-types']:
        paths += [ROOT/directory/name for name in ['package.json','package-lock.json']]
    return {str(p.relative_to(ROOT)): sha(p) for p in paths}


class Interrupted(Exception):
    pass


class Runner:
    def __init__(self, action):
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
        self.path = ROOT/'evidence/P03/lifecycle-commands'/stamp
        self.path.mkdir(parents=True)
        self.report = dict(action=action, argv=sys.argv, started_at_utc=now(), commands=[],
                           inputs_sha256=inputs(), errors=[], production_ready=False,
                           scope='Local engineering lifecycle only; health is liveness, data/identity readiness stays unavailable.')
        self.deadline = time.monotonic()+600
        self.redactions = []
        self.env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off', GOFLAGS='-mod=readonly',
                        GOCACHE=str(ROOT/'.tools/go-cache'), GOPATH=str(ROOT/'.tools/go-path'),
                        BUILDX_CONFIG=str(ROOT/'.tools/buildx'))
        # Ignore Compose overrides from the calling shell. The owned file is the sole configuration.
        for key in list(self.env):
            if key.startswith(('COMPOSE_', 'MAPS_')):
                self.env.pop(key)

    def call(self, name, argv, timeout=120, required=True, env=None):
        index = len(self.report['commands'])
        row = dict(name=name, argv=argv, started_at_utc=now())
        self.report['commands'].append(row)
        proc = None
        out = err = ''
        code = 1
        try:
            proc = subprocess.Popen(argv, cwd=ROOT, env=env or self.env, text=True,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
            try:
                out, err = proc.communicate(timeout=max(.01, min(timeout, self.deadline-time.monotonic())))
                code = proc.returncode
            except (subprocess.TimeoutExpired, Interrupted) as exc:
                os.killpg(proc.pid, signal.SIGTERM)
                try:
                    out, err = proc.communicate(timeout=3)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    out, err = proc.communicate(timeout=3)
                code = 130 if isinstance(exc, Interrupted) else 124
                raise
        except OSError:
            err = 'Required executable unavailable'
        finally:
            for secret in self.redactions:
                out, err = out.replace(secret, '[REDACTED]'), err.replace(secret, '[REDACTED]')
            (self.path/f'{index}.stdout').write_text(out)
            (self.path/f'{index}.stderr').write_text(err)
            row.update(exit_code=code, finished_at_utc=now())
        if required and code:
            raise ValueError(name+' failed; see retained command output')
        return out.strip(), code

    def finish(self, status):
        if self.report['inputs_sha256'] != inputs():
            self.report['errors'].append('Inputs changed during command; evidence invalid')
            status = 'failed'
        self.report.update(status=status, finished_at_utc=now())
        self.report['artifacts_sha256'] = {p.name:sha(p) for p in self.path.iterdir() if p.is_file()}
        write_json(self.path/'report.json', self.report)
        return status


def disk_check(path, minimum):
    """Measure the target filesystem before creating a partial runtime."""
    target = Path(path).resolve()
    existing = target
    while not existing.exists():
        existing = existing.parent
    available = shutil.disk_usage(existing).free
    return dict(ok=available >= minimum, available_bytes=available, required_bytes=minimum,
                path=str(target), measured_path=str(existing),
                remediation='Free space on this filesystem without deleting acknowledged data or evidence; then retry the same command.')


def doctor(runner, min_disk=MIN_DISK, min_memory=MIN_MEMORY, runtime=None):
    pins = json.loads((ROOT/'config/toolchain/foundation.json').read_text())
    sdk = ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go'
    go = shutil.which('go') or str(sdk)
    checks = {}
    for name, argv, expected, remediation in [
        ('go', [go,'version'], pins['go'], 'Run python3 scripts/technology/bootstrap_go.py for the checksum-pinned SDK.'),
        ('node', ['node','--version'], pins['node'], 'Install the exact Node version in config/toolchain/foundation.json.'),
        ('npm', ['npm','--version'], pins['npm'], 'Use the exact npm version in config/toolchain/foundation.json.'),
        ('git', ['git','--version'], None, 'Install Git.'),
        ('compose', ['docker','compose','version','--short'], None, 'Start local Docker Desktop with Compose.'),
        ('docker_endpoint', ['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'], None, 'Select a local Unix Docker context; remote engines are not admitted.')]:
        output, code = runner.call('doctor-'+name, argv, timeout=5, required=False)
        ok = code == 0 and bool(output)
        if expected:
            ok = ok and expected in output.split()
        if name == 'docker_endpoint':
            ok = ok and output.startswith('unix://') and not runner.env.get('DOCKER_HOST') and not runner.env.get('DOCKER_CONTEXT')
        checks[name] = dict(ok=ok, observed=output, expected=expected, remediation=remediation)
    memory = None
    if checks['docker_endpoint']['ok']:
        raw, code = runner.call('doctor-docker-memory', ['docker','info','--format','{{.MemTotal}}'], timeout=8, required=False)
        if not code and raw.isdigit():
            memory = int(raw)
    checks['disk'] = disk_check(ROOT, min_disk)
    checks['runtime_disk'] = disk_check(runtime or ROOT, min_disk)
    checks['memory'] = dict(ok=memory is not None and memory >= min_memory, available_bytes=memory,
                            required_bytes=min_memory, remediation='Allocate at least the required RAM to local Docker; unknown is not admitted.')
    checks['platform'] = dict(ok=platform.system()=='Darwin' and platform.machine()=='arm64',
                              observed=platform.system()+'/'+platform.machine(), remediation='This local stack currently has a verified macOS arm64 toolchain only.')
    runner.report['doctor'] = checks
    runner.report['toolchain'] = dict(go=go)
    runner.report['image_pins'] = json.loads((ROOT/'config/toolchain/stack-images.json').read_text())
    if any(not v['ok'] for v in checks.values()):
        raise ValueError('Prerequisite/resource admission failed; inspect doctor remediation in report')
    return go


def runtime_path(name):
    if not re.fullmatch('[a-z][a-z0-9-]{0,31}', name):
        raise ValueError('Name must be a lowercase letter followed by up to 31 letters/digits/hyphens')
    path = ROOT/'.tools/dev'/name
    for component in [ROOT/'.tools', path.parent, path]:
        if component.is_symlink():
            raise ValueError('Symlink runtime rejected')
    return path


def compose_base(runtime, project):
    return ['docker','compose','--project-name',project,'--file',str(runtime/'compose.json'),
            '--env-file',str(runtime/'compose.env')]


def owned(runner, project, owner):
    # Inspect every existing project resource before a mutation; refuse accidental adoption.
    for kind, command in [('container',['docker','ps','--all','--quiet']),
                          ('volume',['docker','volume','ls','--quiet']),
                          ('network',['docker','network','ls','--quiet'])]:
        ids, _ = runner.call('owned-'+kind, command+['--filter','label=com.docker.compose.project='+project], timeout=10)
        for identifier in ids.splitlines():
            args = ['docker','inspect'] if kind=='container' else ['docker',kind,'inspect']
            expression = '{{index .Config.Labels "'+LABEL+'"}}' if kind=='container' else '{{index .Labels "'+LABEL+'"}}'
            actual, _ = runner.call('owner-'+kind,args+['--format',expression,identifier],timeout=10)
            if actual != owner:
                raise ValueError('Resource owner mismatch; no mutation admitted')


def remove_job(runner, project, owner):
    name = project+'-job'
    ids, _ = runner.call('find-job',['docker','ps','--all','--quiet','--filter','name=^/'+name+'$'],timeout=8)
    if not ids:
        return
    actual, _ = runner.call('job-owner',['docker','inspect','--format','{{index .Config.Labels "'+LABEL+'"}}',name],timeout=8)
    if actual != owner:
        raise ValueError('Operator job owner mismatch')
    runner.call('stop-owned-job',['docker','rm','--force',name],timeout=10)


def db_job(runner, runtime, project, owner, action):
    record = json.loads((runtime/'operator-image.json').read_text())
    name = project+'-job'
    remove_job(runner,project,owner)
    argv = ['docker','run','--name',name,'--label',LABEL+'='+owner,'--network',project+'_data',
            '--platform','linux/arm64','--memory','128m','--cpus','.5','--pids-limit','64',
            '--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true',
            '--user','65532:65532','--mount','type=bind,src='+str(runtime/'private/operator_dsn')+',dst=/dsn,readonly',
            record['image_id'],'--dsn-file','/dsn','--local-insecure']
    if action == 'fixtures':
        argv += ['--synthetic']
    try:
        output, _ = runner.call('database-'+action,argv+[action],timeout=55)
        runner.report['database_result'] = json.loads(output)
    finally:
        # A killed Docker client can leave a container/connection alive. Remove only our named job.
        remove_job(runner,project,owner)


def prepare(runner, runtime, project, owner, args, go):
    for directory in ['tools/api-types', 'apps/web']:
        runner.call('locked-install-'+directory,['npm','--prefix',directory,'ci','--ignore-scripts','--no-audit','--no-fund',
                                                '--cache',str(ROOT/'.tools/npm-cache')])
    runner.call('prepare-stack',[sys.executable,'scripts/dev/prepare_stack.py','--runtime',str(runtime.relative_to(ROOT)),
                                '--base',args.base,'--port',str(args.port)],timeout=180)
    private = runtime/'private'
    password = (private/'database_password').read_text().strip()
    runner.redactions.append(password)
    dsn = private/'operator_dsn'
    value = 'postgres://maps_bootstrap:'+password+'@database:5432/maps?sslmode=disable\n'
    if dsn.exists() and dsn.read_text()!=value:
        raise ValueError('Existing operator DSN differs; refusing replacement')
    if not dsn.exists():
        dsn.write_text(value)
        dsn.chmod(0o444)  # Parent 0700; read-only mount is available to container UID 65532.
    operator = runtime/'operator-image'
    operator.mkdir(exist_ok=True)
    env = dict(runner.env, CGO_ENABLED='0', GOOS='linux', GOARCH='arm64')
    runner.call('build-db',[go,'build','-trimpath','-buildvcs=false','-o',str(operator/'maps-db'),'./cmd/maps-db'],env=env)
    (operator/'Dockerfile').write_text('FROM scratch\nCOPY maps-db /maps-db\nUSER 65532:65532\nENTRYPOINT ["/maps-db"]\n')
    image = 'mapsservice-dev-db:'+sha(operator/'maps-db')[:24]
    runner.call('build-db-image',['docker','build','--network=none','--tag',image,str(operator)])
    image_id, _ = runner.call('operator-image-id',['docker','image','inspect','--format','{{.Id}}',image])
    write_json(runtime/'operator-image.json', dict(image_id=image_id, binary_sha256=sha(operator/'maps-db')))
    compose = json.loads((ROOT/'deploy/compose.json').read_text())
    preparation = json.loads((runtime/'preparation.json').read_text())
    app_id, _ = runner.call('application-image-id',['docker','image','inspect','--format','{{.Id}}',preparation['application_image']])
    for service in ['edge','spatial','routing']:
        compose['services'][service]['image'] = app_id
    for section in ['services','volumes','networks']:
        for item in compose[section].values():
            item.setdefault('labels',{})[LABEL] = owner
    write_json(runtime/'compose.json',compose)
    runner.report['built_images'] = dict(application=app_id, operator=image_id)
    # Compose receives concrete image IDs/digests and is forbidden to build or pull floating names.
    resolved, _ = runner.call('resolved-config',compose_base(runtime,project)+['config','--format','json'])
    configuration = json.loads(resolved)
    for service in configuration['services'].values():
        image = service['image']
        if not (re.fullmatch(r'sha256:[0-9a-f]{64}',image) or re.search(r'@sha256:[0-9a-f]{64}$',image)):
            raise ValueError('Unpinned image rejected')
    runner.report['resolved_images'] = {k:v['image'] for k,v in configuration['services'].items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['doctor','up','down','migrate','fixtures','validate','status','reset'])
    parser.add_argument('--name',default='local')
    parser.add_argument('--base',default='/')
    parser.add_argument('--port',type=int,default=8790)
    parser.add_argument('--synthetic',action='store_true')
    parser.add_argument('--confirm-owner')
    parser.add_argument('--min-disk-bytes',type=int,default=MIN_DISK)
    parser.add_argument('--min-memory-bytes',type=int,default=MIN_MEMORY)
    args = parser.parse_args()
    runner = Runner(args.action)
    runtime = None
    lock = None
    status = 'failed'
    old_handlers = {s:signal.signal(s,lambda *_: (_ for _ in ()).throw(Interrupted())) for s in [signal.SIGINT,signal.SIGTERM]}
    try:
        runtime = runtime_path(args.name)
        if args.min_disk_bytes < MIN_DISK or args.min_memory_bytes < MIN_MEMORY:
            raise ValueError('Resource thresholds may only be raised')
        if not re.fullmatch(r'/(?:[A-Za-z0-9_-]+/)*',args.base) or not 1024 <= args.port <= 65535:
            raise ValueError('Invalid base path/port')
        if args.action in ['doctor','up']:
            go = doctor(runner,args.min_disk_bytes,args.min_memory_bytes,runtime=runtime)
        if args.action == 'doctor':
            status = 'passed'
        else:
            endpoint, _ = runner.call('local-engine', ['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'], timeout=5)
            if not endpoint.startswith('unix://') or runner.env.get('DOCKER_HOST') or runner.env.get('DOCKER_CONTEXT'):
                raise ValueError('Local Unix Docker context required without endpoint overrides')
            if args.action == 'up':
                runtime.mkdir(parents=True,exist_ok=True,mode=0o700)
            if not runtime.is_dir():
                raise ValueError('Owned runtime missing; run dev-up first')
            lock = (runtime/'command.lock').open('a')
            try:
                fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:
                raise ValueError('Another command owns this stack; no concurrent mutation admitted')
            project = 'maps-dev-'+hashlib.sha256(str(ROOT).encode()).hexdigest()[:10]+'-'+args.name
            owner_file = runtime/'owner.json'
            if not owner_file.exists():
                if args.action != 'up' or any(p.name!='command.lock' for p in runtime.iterdir()):
                    raise ValueError('Unowned runtime is not adopted')
                # Refuse project resources that existed before our ownership token.
                owner = secrets.token_hex(24)
                owned(runner,project,owner)
                write_json(owner_file,dict(owner=owner,project=project,workspace=str(ROOT)))
            record = json.loads(owner_file.read_text())
            if record['project']!=project or record['workspace']!=str(ROOT):
                raise ValueError('Runtime belongs to a different project')
            owner = record['owner']
            runner.report.update(project=project,owner=owner,runtime=str(runtime.relative_to(ROOT)))
            write_json(runtime/'last-command.json',dict(status='running',action=args.action,evidence=str(runner.path.relative_to(ROOT))))
            owned(runner,project,owner)
            base = compose_base(runtime,project)
            if args.action == 'up':
                prepare(runner,runtime,project,owner,args,go)
                runner.call('start',base+['up','--detach','--no-build','--pull','never','--wait','--wait-timeout','75'],timeout=100)
                runner.report['readiness_note'] = 'Compose health checks prove liveness only; /readyz still rejects missing releases/identity.'
            elif args.action == 'down':
                runner.call('stop-preserve-data',base+['down','--timeout','10'],timeout=45)
            elif args.action == 'reset':
                if args.confirm_owner != owner:
                    raise ValueError('Destructive reset requires --confirm-owner with the exact status owner token')
                remove_job(runner,project,owner)
                runner.call('explicit-owned-reset',base+['down','--volumes','--timeout','10'],timeout=45)
            elif args.action in ['migrate','fixtures']:
                if args.action=='fixtures' and not args.synthetic:
                    raise ValueError('Fixture command requires --synthetic')
                if args.action=='migrate':
                    db_job(runner,runtime,project,owner,'bootstrap')
                db_job(runner,runtime,project,owner,args.action)
            elif args.action=='validate':
                runner.call('validate-ci',[sys.executable,'scripts/dev/ci.py'],timeout=VALIDATE_CI_TIMEOUT_SECONDS)
            elif args.action=='status':
                output, _ = runner.call('status',base+['ps','--all','--format','json'])
                runner.report['services'] = [json.loads(line) for line in output.splitlines() if line.startswith('{')]
            status = 'passed'
    except Interrupted:
        status = 'interrupted'
        runner.report['errors'].append('Command interrupted; acknowledged volumes and partial preparation retained')
    except Exception as exc:
        runner.report['errors'].append(type(exc).__name__+': '+str(exc))
    finally:
        for sig, handler in old_handlers.items():
            signal.signal(sig,handler)
        status = runner.finish(status)
        if lock:
            if runner.report.get('owner'):
                write_json(runtime/'last-command.json',dict(status=status,action=args.action,evidence=str(runner.path.relative_to(ROOT))))
            lock.close()
    print(json.dumps(dict(status=status,evidence=str(runner.path.relative_to(ROOT)),errors=runner.report['errors'],
                          doctor=runner.report.get('doctor'),owner=runner.report.get('owner')),indent=2))
    return 0 if status=='passed' else 130 if status=='interrupted' else 1


if __name__=='__main__':
    raise SystemExit(main())
