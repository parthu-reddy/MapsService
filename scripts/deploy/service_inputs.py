#!/usr/bin/env python3
"""What each service of the stack was started from, so that Compose restarts exactly the services whose inputs changed.

stack.py configure places this file on the Maps server, where the rollout runs it as root:

  service_inputs.py label OVERRIDE COMPOSE...   # write the compose override that gives every service its inputs label
  service_inputs.py state COMPOSE...            # JSON per service: is it current, its inputs now and when it was started
  service_inputs.py waves DONE COMPOSE...       # the services outside DONE (a|b|c), one line per start wave
  service_inputs.py mounts COMPOSE... < EXPECTED   # JSON per service: files a running container sees that are not the
                                                # deployed ones; EXPECTED is {server path: sha256} of the sent files

Compose compares a container's stored config hash with the expected one, but never looks into a mounted file: on
1 December 2026 a running edge kept an old java-adapter.json and refused every sign-in. The label puts those files into
the hash. It is a JSON object with one short digest per input, so two of them side by side say why a service restarted:

  definition       the service's own compose hash: image, environment, limits
  <target>         one per read-only mount or compose secret, named by its path in the container
  national         the sealed list of the national data, for a service that mounts any of it
  after:<service>  the container it depends on or calls by URL, so it follows when that one is replaced, by whoever

Mounts and dependencies come from the resolved compose files, never from a list kept here. Nothing here prints a value
of the environment or the content or digest of a mounted file, except the label's own digests.
"""
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile

LABEL = 'maps.inputs'
HASH = 'com.docker.compose.config-hash'
SERVICE = 'com.docker.compose.service'
PRIVATE = '/opt/maps/runtime/private'
# Gigabytes that only the national pushes write, each after verifying its SHA-256: identified by size and time.
DATA = '/opt/maps/data'
NATIONAL, NATIONAL_LIST = f'{DATA}/national', f'{DATA}/national.sha256'
SEALED = (f'{DATA}/search/manifest.json',)
# Caddy's file_server opens these on each request, so only the folder itself, which the mount pins, is an input.
READ_LIVE = {('proxy', '/srv')}
# Copies files into the secret volumes and exits. Every rollout runs it; a service follows the files, not this container.
INSTALLER = 'secrets-init'
URL_HOST = re.compile(r'//(?:[^/@\s]*@)?([A-Za-z0-9_.-]+)')


class Refused(Exception):
    pass


def output(argv, step):
    done = subprocess.run(argv, capture_output=True, text=True)
    if done.returncode:
        raise Refused(f'{step}_rc_{done.returncode}')  # never the text: compose output can hold resolved values
    return done.stdout


def short(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def file_digest(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as file:
        for block in iter(lambda: file.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def under(path, folder):
    return path == folder or path.startswith(folder + '/')


def walk(source):
    """(relative path, absolute path) of the source and everything below it, in a fixed order."""
    yield '', source
    if os.path.isdir(source) and not os.path.islink(source):
        for folder, folders, files in os.walk(source):
            folders.sort()
            for name in sorted(folders + files):
                path = os.path.join(folder, name)
                yield os.path.relpath(path, source), path


def entry(relative, path, pinned):
    """One line for a file or folder. `pinned`: a bind mount, which keeps the inode it was started with, and whose
    process may keep an open file, so the same bytes in a new file count as a change."""
    found = os.lstat(path)
    line = [relative, f'{found.st_mode:o}', f'{found.st_uid}:{found.st_gid}']
    if stat.S_ISLNK(found.st_mode):
        line.append(os.readlink(path))
    elif stat.S_ISREG(found.st_mode):
        by_time = pinned and under(path, DATA) and path not in SEALED
        line.append(f'{found.st_size} {found.st_mtime_ns}' if by_time else file_digest(path))
    if pinned and (not relative or stat.S_ISREG(found.st_mode)):
        line.append(f'inode {found.st_ino}')
    return json.dumps(line)


def source_digest(source, pinned=True, live=False):
    if not os.path.lexists(source):
        return 'absent'
    found = [('', source)] if live else walk(source)
    return short('\n'.join(entry(relative, path, pinned) for relative, path in found))


def follows(services):
    """service -> the services it names in depends_on or in an environment URL. A client can keep the old address of a
    replaced container (the gateway's Java client does), so it is replaced with it."""
    found = {}
    for name, spec in services.items():
        named = set(spec.get('depends_on') or {})
        for value in (spec.get('environment') or {}).values():
            named.update(URL_HOST.findall(value or ''))
        found[name] = sorted((named & set(services)) - {name, INSTALLER})
    return found


def waves(graph, done):
    """Start order: every service after the ones it follows, because its label names their containers."""
    left, order, ready = {n for n in graph if n not in done}, [], set(done)
    while left:
        wave = sorted(n for n in left if set(graph[n]) <= ready)
        if not wave:
            raise Refused('services_follow_each_other:' + ','.join(sorted(left)))
        order.append(wave)
        ready.update(wave)
        left.difference_update(wave)
    return order


class Stack:
    def __init__(self, compose):
        self.compose = compose
        config = json.loads(output([*compose, 'config', '--format', 'json'], 'compose_config'))
        self.project, self.services = config['name'], config['services']
        self.volumes = {key: value['name'] for key, value in (config.get('volumes') or {}).items()}
        self.secrets = {key: value['file'] for key, value in (config.get('secrets') or {}).items()}
        self.graph = follows(self.services)

    def hashes(self, *extra):
        lines = output([*self.compose, *extra, 'config', '--hash', '*'], 'compose_hash').splitlines()
        return dict(line.split() for line in lines)

    def containers(self):
        """service -> its containers, as docker inspect describes them."""
        ids = output(['docker', 'ps', '-aq', '--no-trunc', '--filter', f'label=com.docker.compose.project={self.project}',
                      '--filter', 'label=com.docker.compose.oneoff=False'], 'docker_ps').split()
        found = {}
        for item in json.loads(output(['docker', 'inspect', *ids], 'docker_inspect')) if ids else []:
            found.setdefault(item['Config']['Labels'][SERVICE], []).append(item)
        return found

    def volume_path(self, key):
        done = subprocess.run(['docker', 'volume', 'inspect', '--format', '{{.Mountpoint}}', self.volumes[key]],
                              capture_output=True, text=True)
        return done.stdout.strip() if done.returncode == 0 else ''  # not created yet: the first rollout

    def mounts(self, name):
        """target -> digest of each read-only mount and secret. What a service may write is its state, not an input."""
        found, national = {}, False
        for mount in self.services[name].get('volumes') or []:
            if not mount.get('read_only'):
                continue
            source, target = mount['source'], mount['target']
            if mount['type'] == 'volume':
                # The folder stays the same and services read it when they start: what counts is what secrets-init wrote.
                path = self.volume_path(source)
                found[target] = source_digest(path, pinned=False) if path else 'absent'
            elif mount['type'] == 'bind':
                found[target] = source_digest(source, live=(name, target) in READ_LIVE)
                national = national or under(source, NATIONAL)
            else:
                raise Refused(f'mount_type_unknown:{name}:{mount["type"]}')
        for secret in self.services[name].get('secrets') or []:
            found[secret.get('target') or f'/run/secrets/{secret["source"]}'] = source_digest(self.secrets[secret['source']])
        if national:
            found['national'] = file_digest(NATIONAL_LIST)[:16] if os.path.isfile(NATIONAL_LIST) else 'absent'
        return found

    def inputs(self, containers):
        definitions, found = self.hashes(), {}
        for name in self.services:
            after = {f'after:{other}': ' '.join(sorted(c['Id'][:12] for c in containers.get(other, []))) or 'absent'
                     for other in self.graph[name]}
            found[name] = dict(definition=definitions[name][:16], **self.mounts(name), **after)
        return found

    def state(self):
        """A service is current when each of its containers has the config hash that the labelled files give now."""
        containers = self.containers()
        inputs = self.inputs(containers)
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'inputs.json')
            write_override(path, inputs)
            expected = self.hashes('-f', path)
        found = {}
        for name in self.services:
            labels = [c['Config']['Labels'] for c in containers.get(name, [])]
            started = labels[0].get(LABEL) if labels else None
            found[name] = dict(current=bool(labels) and all(row.get(HASH) == expected[name] for row in labels),
                               inputs=inputs[name], started=json.loads(started) if started else None)
        return found

    def differing(self, expected):
        """service -> paths a running container sees that are missing or not the deployed file. Read through the
        container's own mounts (/proc/<pid>/root), which keep a replaced file, not through the server's paths."""
        found = {}
        for name, containers in self.containers().items():
            for container in containers:
                if container['State']['Running']:
                    bad = found.setdefault(name, [])
                    for mount in container['Mounts']:
                        if not mount['RW']:
                            bad += differing_mount(mount, container['State']['Pid'], expected)
        return {name: sorted(set(bad)) for name, bad in found.items()}


def differing_mount(mount, pid, expected, root='/proc/{pid}/root'):
    source, inside = mount['Source'], root.format(pid=pid) + mount['Destination']
    # secrets-init copies the private files into the volumes, so a volume's file is compared with the private one.
    origin = PRIVATE if mount['Type'] == 'volume' else source
    seen, bad = set(), []

    def named(relative):
        return os.path.join(origin, relative) if relative else origin
    for relative, path in walk(inside):
        host = named(relative)
        if not os.path.isfile(path):
            continue
        seen.add(host)
        if under(source, DATA) and mount['Type'] == 'bind' and host not in SEALED:
            same = os.path.isfile(host) and os.path.samestat(os.stat(path), os.stat(host))
        else:
            digest = file_digest(path)
            same = os.path.isfile(host) and digest == file_digest(host) and expected.get(host, digest) == digest
        if not same:
            bad.append(host)
    if mount['Type'] == 'bind':
        on_host = {named(relative) for relative, path in walk(source) if os.path.isfile(path)}
        sent = {path for path in expected if under(path, source)}
        bad += sorted((on_host | sent) - seen)
    elif not seen:
        bad.append(mount['Destination'])  # an empty secret volume
    return bad


def write_override(path, inputs):
    text = json.dumps(dict(services={name: dict(labels={LABEL: json.dumps(value, sort_keys=True).replace('$', '$$')})
                                     for name, value in inputs.items()}))
    with open(path + '.tmp', 'w') as file:
        file.write(text)
    os.replace(path + '.tmp', path)


def main(argv):
    command, rest = argv[0], argv[1:]
    if command == 'label':
        stack = Stack(rest[1:])
        write_override(rest[0], stack.inputs(stack.containers()))
    elif command == 'state':
        print(json.dumps(Stack(rest).state()))
    elif command == 'waves':
        for wave in waves(Stack(rest[1:]).graph, set(rest[0].split('|'))):
            print(' '.join(wave))
    elif command == 'mounts':
        print(json.dumps(Stack(rest).differing(json.load(sys.stdin))))
    else:
        raise Refused('command_unknown')


if __name__ == '__main__':
    try:
        main(sys.argv[1:])
    except Refused as failure:
        print(f'service_inputs {failure}', file=sys.stderr)
        sys.exit(1)
