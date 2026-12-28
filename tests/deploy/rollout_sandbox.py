"""The Maps server in a temporary folder, with a fake `docker`, for running the real rollout script (stack.up_script) and
the real service_inputs.py. Used by test_service_inputs.py. No Docker daemon is contacted.

The fake behaves like Compose where the restart rule depends on it: it resolves the two production compose files, hashes
each service's definition and labels, and `up` gives a service a new container only when that hash differs from the one
stored on its container. `docker` on PATH is a few lines of bash that ask this process over a local socket, and so is
`python3`: starting processes was nearly all of a rollout's 2 s, so the server's copy of service_inputs.py runs in this
process too, unless `own_python` is set. One test sets it, to run the file as the server does."""
import hashlib
import itertools
import json
import os
import re
import shutil
import socketserver
import subprocess
import sys
import tempfile
import threading
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import stack  # noqa: E402

TOOLS_IMAGE = 'hyd.ocir.io/axboggo7hxqm/maps/tools:abc@sha256:' + 'ab' * 32
IMAGES = {variable: f'ref-{variable.lower()}' for variable in stack.pins.IMAGES.values() if variable}
PROJECT = stack.PROJECT
# install-secrets.sh places these only when they exist, and removes a stale copy when they do not.
OPTIONAL = ('areas-config.json', 'areas-dsn', 'routing-config.json', 'routing-dsn', 'routing-source-manifest.json',
            'release-admin-config.json', 'release-admin-dsn', 'terrain/')
INTERPOLATION = re.compile(r'\$\$|\$\{([A-Z0-9_]+)(?:(:[?-])([^}]*))?\}')
NUMBERS = itertools.count(1)
SANDBOXES = {}


def secret(name, turn=0):
    return hashlib.sha256(f'{name} {turn}'.encode()).hexdigest()


def placements():
    """(volume folder in secrets-init, private file) for every `place` line of the real install-secrets.sh."""
    text = (ROOT/'deploy/install-secrets.sh').read_text().replace('\\\n', ' ')
    found = re.findall(r'^\s*place \S+ (/(?!identity\b)\S+) (.+)$', text, re.M)
    return [(folder, name) for folder, names in found for name in names.split()]


def interpolate(value, env):
    if isinstance(value, dict):
        return {key: interpolate(item, env) for key, item in value.items()}
    if isinstance(value, list):
        return [interpolate(item, env) for item in value]
    if not isinstance(value, str):
        return value

    def one(match):
        if match.group(0) == '$$':
            return '$'
        name, operator, word = match.groups()
        if env.get(name):
            return env[name]
        if operator == ':?':
            raise ValueError(f'required variable {name} is missing')
        return word if operator == ':-' else ''
    return INTERPOLATION.sub(one, value)


def resolve(project, env_files, files):
    """What `docker compose config --format json` prints for these files."""
    env = dict(line.split('=', 1) for file in env_files for line in Path(file).read_text().splitlines())
    merged = dict(services={}, volumes={}, secrets={})
    for file in files:
        data = interpolate(json.loads(Path(file).read_text()), env)
        merged['volumes'].update(data.get('volumes') or {})
        merged['secrets'].update(data.get('secrets') or {})
        for name, spec in data['services'].items():
            service = merged['services'].setdefault(name, {})
            for key, value in spec.items():
                if key == 'volumes':
                    mounts = {m['target']: m for m in service.get(key, [])}
                    for text in value:
                        source, target, *mode = text.split(':')
                        mount = dict(type='volume' if source in merged['volumes'] else 'bind', source=source, target=target)
                        mounts[target] = dict(mount, read_only=True) if mode == ['ro'] else mount
                    service[key] = list(mounts.values())
                elif key in ('environment', 'labels'):
                    service[key] = {**service.get(key, {}), **value}
                elif key == 'secrets':
                    service[key] = [dict(source=source) for source in value]
                else:
                    service[key] = value
    return dict(name=project, services=merged['services'],
                volumes={key: dict(name=f'{project}_{key}') for key in merged['volumes']},
                secrets={key: dict(name=f'{project}_{key}', file=value['file']) for key, value in merged['secrets'].items()})


def config_hash(spec):
    text = json.dumps({key: value for key, value in spec.items() if key != 'depends_on'}, sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()


class Handler(socketserver.StreamRequestHandler):
    def word(self):
        data = bytearray()
        while (byte := self.rfile.read(1)) not in (b'\0', b''):
            data += byte
        return data.decode()

    def handle(self):
        sandbox = SANDBOXES[self.word()]
        argv = [self.word() for _ in range(int(self.word()))]
        try:
            code, out = sandbox.python(argv[1:]) if argv[0].endswith('.py') else sandbox.docker(argv)
        except Exception as failure:  # a fault of the fake: keep it for the failing test
            sandbox.faults.append(f'{argv}: {failure!r}')
            code, out = 99, ''
        # One line of output travels with the exit code, so that the client needs no `cat` for it.
        short = out.count('\n') <= 1
        self.wfile.write((f'{code} . {out.rstrip()}\n' if short else f'{code} + \n{out}').encode())


class Server(socketserver.ThreadingTCPServer):
    daemon_threads = True
    request_queue_size = 128


SERVER = None
LOCK = threading.Lock()


def port():
    global SERVER
    with LOCK:
        if SERVER is None:
            SERVER = Server(('127.0.0.1', 0), Handler)
            threading.Thread(target=SERVER.serve_forever, kwargs=dict(poll_interval=0.05), daemon=True).start()
    return SERVER.server_address[1]


class Sandbox:
    def __init__(self):
        self.root = Path(os.path.realpath(tempfile.mkdtemp()))
        self.maps = self.root/'maps'
        self.runtime, self.private = self.maps/'runtime', self.maps/'runtime/private'
        self.containers, self.events, self.faults = {}, [], []
        self.on_server, self.in_registry = True, False  # the pinned images, as after the registry's clean-up
        self.pulled = []
        self.search = ['finished']  # what search says of its files, in turn; the last one stays; absent: it is not running
        self.fail = None  # a service whose start fails, or a maps-db action that does
        self.own_python, self.compiled = False, (None, None)
        self.ids = itertools.count(1)
        self.key = str(next(NUMBERS))
        SANDBOXES[self.key] = self
        self.files()
        self.tools()
        self.script = (stack.up_script(TOOLS_IMAGE).replace('/opt/maps', str(self.maps))
                       .replace('/etc/systemd/system', str(self.root/'etc')))

    def write(self, relative, text):
        path = self.maps/relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def files(self):
        for name in ('compose.production.json', 'compose.cloudflare.json', 'install-secrets.sh', 'nominatim-serve.sh',
                     'publicmaps/martin.national.yaml'):
            self.write(f'repo/deploy/{name}', (ROOT/'deploy'/name).read_text())
        self.write('repo/deploy/service_inputs.py',
                   (ROOT/'scripts/deploy/service_inputs.py').read_text().replace('/opt/maps', str(self.maps)))
        env = stack.environment(None, stack.load_config(), IMAGES).replace('/opt/maps', str(self.maps))
        self.write('runtime/compose.env', env)
        self.write('runtime/private/secrets.env',
                   f'MAPS_MARTIN_DSN=postgres://martin_runtime:{secret("martin_password")}@database:5432/maps\n'
                   f'MAPS_GATEWAY_TLS_KEY_STORE_PASSWORD={secret("store_password")}\n'
                   f'MAPS_GATEWAY_CLIENT_KEY_SECRET={secret("client_key_secret")}\n')
        for name in {name for _, name in placements() if not name.startswith(OPTIONAL)} | {
                'database_password', 'relay_password', 'areas_password', 'martin_password', 'origin.crt', 'origin.key',
                'areas-config.json', 'areas-dsn', 'unused'}:
            self.write(f'runtime/private/{name}', secret(name) + '\n')
        for relative in ('runtime/Caddyfile', 'runtime/web/index.html', 'runtime/web/assets/app.js',
                         'runtime/public-maps/public.json', 'runtime/map-assets/assets.json', 'runtime/release/config.json',
                         stack.basemap_dir(stack.load_config()).removeprefix('/opt/maps/') + '/basemap.mbtiles', 'data/national.sha256', 'data/national/places.bin',
                         'data/national/routing/graph/tile', 'data/national/routing/valhalla-serving.json',
                         'data/search/manifest.json', 'data/search/build/db/table'):
            self.write(relative, f'first {relative}\n')

    def tools(self):
        bin_ = self.root/'bin'
        bin_.mkdir()
        (self.root/'etc').mkdir()
        ask = (f'exec 3<>/dev/tcp/127.0.0.1/{port()} || exit 125\n'
               f'printf \'%s\\0\' {self.key} "$#" "$@" >&3\nread -r code more line <&3\n')
        answer = ('if [ "$more" = + ]; then cat <&3; elif [ -n "$line" ]; then printf \'%s\\n\' "$line"; fi\n'
                  'exit "$code"')
        scripts = dict(
            docker=f'case " $* " in *" exec "*) cat >/dev/null;; esac\n{ask}{answer}',
            python3=f'[ -z "$OWN_PYTHON" ] || exec "{sys.executable}" -S "$@"\n{ask}[ "$code" = 0 ] || exec >&2\n{answer}',
            flock='exit 0', systemctl='exit 0', sleep='exit 0',
            paste='exec /usr/bin/paste "$@" -')  # BSD paste needs the file that GNU paste assumes
        for name, body in scripts.items():
            (bin_/name).write_text(f'#!/bin/bash\n{body}\n')
            (bin_/name).chmod(0o755)

    def close(self):
        SANDBOXES.pop(self.key, None)
        shutil.rmtree(self.root, ignore_errors=True)

    def python(self, argv):
        """The server's own copy of service_inputs.py, with `docker` answered here. Returns (exit code, output)."""
        text, printed = (self.maps/'repo/deploy/service_inputs.py').read_text(), []
        if self.compiled[0] != text:
            self.compiled = text, compile(text, 'service_inputs.py', 'exec')

        def run(command, **_):
            assert command[0] == 'docker', command
            code, out = self.docker(command[1:])
            return subprocess.CompletedProcess(command, code, out, '')
        space = dict(__name__='service_inputs')
        exec(self.compiled[1], space)
        space.update(subprocess=types.SimpleNamespace(run=run), print=lambda text: printed.append(f'{text}\n'))
        try:
            space['main'](argv)
        except space['Refused'] as failure:
            return 1, f'service_inputs {failure}\n'
        return 0, ''.join(printed)

    # ---- the fake docker
    def docker(self, argv):
        command, rest = argv[0], argv[1:]
        if command == 'compose':
            return self.compose(rest)
        if command == 'ps':
            if '--format' in rest:
                return 0, ''.join(f'{name} {c["Id"]}\n' for name, c in self.containers.items())
            return 0, ''.join(c['Id'] + '\n' for c in self.containers.values())
        if command == 'inspect':
            return 0, json.dumps([c for c in self.containers.values() if c['Id'] in rest])
        if command == 'volume':
            folder = self.root/'volumes'/rest[-1]
            return (0, f'{folder}\n') if folder.is_dir() else (1, '')
        if command == 'wait':
            return 0, ''.join(f'{c["State"]["ExitCode"]}\n' for c in self.containers.values() if c['Id'] == rest[0])
        if command == 'create':
            return 0, 'tool-container\n'
        if command == 'cp':
            Path(rest[1]).write_text('maps-db')
            return 0, ''
        if command == 'image':
            return int(not self.on_server), ''
        if command == 'pull':
            return self.pull('tools', missing=False)
        if command == 'rm':
            return 0, ''
        if command == 'exec' and rest == [self.containers['nominatim']['Id'], 'cat', stack.SEARCH_FILES]:
            state = self.search.pop(0) if len(self.search) > 1 else self.search[0]
            self.events.append(('search', state))
            return (1, '') if state == 'absent' else (0, state + '\n')
        raise ValueError('unknown docker command')

    def pull(self, what, missing):
        if missing and self.on_server:
            return 0, ''
        self.pulled.append(what)
        return int(not self.in_registry), ''

    def compose(self, argv):
        options, words = {}, iter(argv)
        for word in words:
            if word not in ('--project-name', '--env-file', '-f', '--profile'):
                break
            options.setdefault(word, []).append(next(words))
        rest = list(words)
        config = resolve(options['--project-name'][0], options['--env-file'], options['-f'])
        if word == 'config':
            if '--hash' in rest:
                return 0, ''.join(f'{name} {config_hash(spec)}\n' for name, spec in config['services'].items())
            return 0, json.dumps(config)
        if word == 'up':
            return self.up(config, rest)
        if word == 'ps':
            return 0, ''.join(c['Id'] + '\n' for name, c in self.containers.items() if name == rest[-1])
        if word == 'exec':
            if '/tmp/maps-db' in rest and 'rm' not in rest:
                self.events.append(('database', rest[-1]))
                return int(rest[-1] == self.fail), ''
            return 0, ''
        if word == 'pull':
            return self.pull('services', '--policy missing' in ' '.join(rest))
        if word == 'cp':
            return 0, ''
        raise ValueError('unknown compose command')

    def up(self, config, argv):
        words, names = iter(argv), []
        for word in words:
            if word in ('--pull', '--wait-timeout'):
                next(words)
            elif not word.startswith('--'):
                names.append(word)
        self.events.append(('up', tuple(names)))
        failed = 0
        for name in sorted(names, key=lambda n: n == self.fail):
            spec, found = config['services'][name], self.containers.get(name)
            expected = config_hash(spec)
            if found and found['Config']['Labels']['com.docker.compose.config-hash'] == expected and found['State']['Running']:
                continue
            if name == self.fail:
                failed = 1
                continue
            if not found or found['Config']['Labels']['com.docker.compose.config-hash'] != expected:
                for mount in spec.get('volumes') or []:
                    if mount['type'] == 'volume':
                        (self.root/'volumes'/config['volumes'][mount['source']]['name']).mkdir(parents=True, exist_ok=True)
                found = self.create(name, expected, spec.get('labels') or {})
            found['State'] = dict(Running=True, ExitCode=0)
            if name == 'secrets-init':
                found['State'] = dict(Running=False, ExitCode=self.install(config))
        return failed, ''

    def create(self, name, expected, labels):
        ident = hashlib.sha256(f'{self.key} {next(self.ids)}'.encode()).hexdigest()
        labels = {**labels, 'com.docker.compose.config-hash': expected, 'com.docker.compose.service': name,
                  'com.docker.compose.project': PROJECT, 'com.docker.compose.oneoff': 'False'}
        self.containers[name] = dict(Id=ident, Config=dict(Labels=labels), State=dict(Running=True, ExitCode=0), Mounts=[])
        return self.containers[name]

    def install(self, config):
        """Stands in for install-secrets.sh: a new copy of each placed file in its service's volume."""
        volumes = {m['target']: config['volumes'][m['source']]['name']
                   for m in config['services']['secrets-init']['volumes'] if m['type'] == 'volume'}
        for folder, name in placements():
            source, target = self.private/name, self.root/'volumes'/volumes[folder]/name
            if source.is_file():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, f'{target}.new')
                os.replace(f'{target}.new', target)
            elif name.startswith(OPTIONAL):
                target.unlink(missing_ok=True)
            else:
                return 1
        return 0

    # ---- what a test does
    def ids_now(self):
        return {name: c['Id'] for name, c in self.containers.items()}

    def rollout(self):
        """Run the generated up script. Returns (the finished process, the services that got a new container)."""
        before, self.events = self.ids_now(), []
        env = self.environment()
        done = subprocess.run(['bash', '-c', self.script], capture_output=True, text=True, env=env, timeout=120,
                              stdin=subprocess.DEVNULL)
        assert not self.faults, self.faults
        return done, {name for name, ident in self.ids_now().items() if before.get(name) != ident}

    def environment(self):
        return dict(os.environ, PATH=f'{self.root/"bin"}{os.pathsep}{os.environ["PATH"]}', PYTHONDONTWRITEBYTECODE='1',
                    OWN_PYTHON='1' if self.own_python else '')

    def service_inputs(self, *argv):
        env = self.environment()
        compose = stack.COMPOSE.replace('/opt/maps', str(self.maps)).split()
        done = subprocess.run([str(self.root/'bin/python3'), str(self.maps/'repo/deploy/service_inputs.py'), *argv, *compose],
                              capture_output=True, text=True, env=env, timeout=60)
        assert done.returncode == 0 and not self.faults, (done.stderr, self.faults)
        return done.stdout

    def resolved(self):
        deploy = self.maps/'repo/deploy'
        return resolve(PROJECT, [self.runtime/'compose.env', self.private/'secrets.env'],
                       [deploy/name for name in ('compose.production.json', 'compose.cloudflare.json')])
