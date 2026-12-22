#!/usr/bin/env python3
"""One SHA-256 per published image over everything that decides its content (FasterPipeline P3.2).

An image is rebuilt only when its value changes, so a missed input ships old code and reports success. Wherever the rule
is unsure it counts more, or stops with a named InputError.

Everything is read from one commit through git, never the working folder, so a pin's fingerprint can be recomputed from
its `_SOURCE`. The hashes are SHA-256 over file contents (not git's SHA-1 blob ids). `config/deploy/images.json` lists
every image once; a fingerprint covers:
  - the image's own entry there, and for Go images the shared Go version, environment and build flags;
  - its Dockerfile (and .dockerignore files), `.github/actions/push-image`, `.gitattributes`;
  - Go images: go.mod, go.sum, and every file except `_test.go` under the folder of every main-module package a command
    reaches, whatever its build tags, plus whatever a //go:embed names (test files included);
  - the entry's `inputs` files; the pinned Java commits (gateway); the mirrored reference (martin).

    python3 scripts/deploy/image_inputs.py [--commit REF] [--json]
    python3 scripts/deploy/image_inputs.py [--commit REF] --explain IMAGE
"""
import argparse
import ast
import dataclasses
import fnmatch
import hashlib
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FORMAT = 1
CONFIG = 'config/deploy/images.json'
PINS_SCRIPT = 'scripts/deploy/pins.py'
ACTION = '.github/actions/push-image'
ENTRY_KEYS = {'dockerfile', 'external_dockerfile', 'context', 'go', 'inputs', 'commits', 'maven', 'mirror', 'platforms',
              'runners', 'push_minutes', 'system_packages'}
COMMIT = re.compile(r'[0-9a-f]{40}')
PINNED_IMAGE = re.compile(r'[^\s$]+@sha256:[0-9a-f]{64}')


class InputError(Exception):
    """A reason the rule cannot be trusted for this commit; `code` names it."""

    def __init__(self, code, message):
        super().__init__(f'{code}: {message}')
        self.code = code


@dataclasses.dataclass(frozen=True)
class Image:
    fingerprint: str
    entry: dict
    go: dict | None  # the shared Go settings, for Go images
    files: dict  # path (or path#key for a single value) -> (git mode, SHA-256 of the content)


class Tree:
    """The files of one commit, read through git only."""

    def __init__(self, root, commit):
        self.root = str(root)
        try:
            self.commit = self._git('rev-parse', '--verify', '--end-of-options', f'{commit}^{{commit}}').decode().strip()
        except subprocess.CalledProcessError:
            raise InputError('unknown-commit', f'{commit!r} is not a commit in {root} (a shallow checkout?)') from None
        self.files = {}  # path -> (mode, blob id)
        for record in self._git('ls-tree', '-r', '-z', '--full-tree', self.commit).split(b'\0'):
            if record:
                meta, path = record.split(b'\t', 1)
                mode, _, blob = meta.decode().split()
                self.files[path.decode('utf-8', 'surrogateescape')] = (mode, blob)
        self._contents = {}
        self._batch = None

    def _git(self, *args):
        return subprocess.run(['git', '--no-replace-objects', '-C', self.root, *args], capture_output=True, check=True).stdout

    def read(self, path):
        if path not in self.files:
            raise InputError('missing-file', f'{path} is not in {self.commit}')
        mode, blob = self.files[path]
        if mode not in ('100644', '100755'):
            raise InputError('not-a-file', f'{path} has mode {mode}: a link or submodule would hide its content')
        if blob not in self._contents:
            if self._batch is None:
                self._batch = subprocess.Popen(['git', '--no-replace-objects', '-C', self.root, 'cat-file', '--batch'],
                                               stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            self._batch.stdin.write(blob.encode()+b'\n')
            self._batch.stdin.flush()
            size = int(self._batch.stdout.readline().split()[2])
            self._contents[blob] = self._batch.stdout.read(size+1)[:size]
        return self._contents[blob]

    def text(self, path):
        return self.read(path).decode('utf-8')

    def json(self, path):
        try:
            return json.loads(self.text(path))
        except ValueError as failure:
            raise InputError('bad-json', f'{path}: {failure}') from None

    def below(self, folder):
        prefix = folder+'/' if folder else ''
        return {path for path in self.files if path.startswith(prefix)}

    def close(self):
        if self._batch:
            self._batch.stdin.close()
            self._batch.wait()
            self._batch.stdout.close()


# --- Go -----------------------------------------------------------------------------------------------------------------

GO_TOKEN = re.compile(r'''(?P<line>//[^\n]*)|(?P<block>/\*.*?\*/)|(?P<raw>`[^`]*`)|(?P<string>"(?:\\.|[^"\\\n])*")
                          |(?P<rune>'(?:\\.|[^'\\\n])*')|(?P<word>\w+)|(?P<space>\s+)|(?P<other>.)''', re.S | re.X)


def scan_go(text, path):
    """(imports, embed patterns) of one Go file. Comments and strings cannot look like imports: they are tokens."""
    tokens, embeds = [], []
    for match in GO_TOKEN.finditer(text.removeprefix('\ufeff')):
        kind = match.lastgroup
        if kind == 'line':
            directive = re.match(r'//go:embed[ \t]+(.*)', match.group())
            if directive:
                embeds += [p.strip('"`') for p in re.findall(r'"(?:\\.|[^"\\])*"|`[^`]*`|\S+', directive[1])]
        elif kind not in ('block', 'space'):
            tokens.append((kind, match.group()))
    values = [value for _, value in tokens]
    if values[:1] != ['package']:
        raise InputError('go-syntax', f'{path}: no package clause')
    imports, i = [], 2

    def spec(i):
        if i < len(tokens) and (tokens[i][0] == 'word' or values[i] == '.'):
            i += 1  # alias, dot or blank import
        if i >= len(tokens) or tokens[i][0] not in ('string', 'raw') or '\\' in values[i]:
            raise InputError('go-syntax', f'{path}: unreadable import')
        imports.append(values[i][1:-1])
        return i+1

    while i < len(tokens):
        if values[i] == ';':
            i += 1
        elif values[i] != 'import':
            break  # imports precede every other declaration
        elif values[i+1:i+2] == ['(']:
            i += 2
            while i < len(tokens) and values[i] != ')':
                i = i+1 if values[i] == ';' else spec(i)
            if i >= len(tokens):
                raise InputError('go-syntax', f'{path}: unterminated import group')
            i += 1
        else:
            i = spec(i+1)
    if 'C' in imports:
        raise InputError('cgo', f'{path} imports "C": C sources and system headers are outside the rule')
    return imports, embeds


def match_path(pattern, path):
    """Go's path.Match: `*` and `?` never cross a slash."""
    want, have = pattern.split('/'), path.split('/')
    return len(want) == len(have) and all(fnmatch.fnmatchcase(h, w.replace('[^', '[!')) for w, h in zip(want, have))


def expand(pattern, files):
    """The files a path pattern names: those matching it, and everything under a folder that matches it."""
    found = set()
    for path in files:
        parts = path.split('/')
        if any(match_path(pattern, '/'.join(parts[:n])) for n in range(1, len(parts)+1)):
            found.add(path)
    return found


def package_files(below, embedded):
    """What one reached package counts: every file at or below its folder but the tests, plus whatever it embeds."""
    return {path for path in below if not path.endswith('_test.go')} | embedded


def go_files(tree, commands):
    module = re.search(r'^module[ \t]+"?([^\s"]+)', tree.text('go.mod'), re.M)
    if not module:
        raise InputError('go-mod', 'go.mod names no module')
    module = module[1]
    queue = [f'cmd/{name}' for name in commands]
    seen, counted = set(), {'go.mod', 'go.sum'}
    while queue:
        folder = queue.pop()
        if folder in seen:
            continue
        seen.add(folder)
        below = tree.below(folder)
        sources = [p for p in below if p.rpartition('/')[0] == folder and p.endswith('.go') and not p.endswith('_test.go')]
        if not sources:
            raise InputError('missing-package', f'{folder or "."} has no Go file')
        embedded = set()
        for path in sources:
            imports, patterns = scan_go(tree.text(path), path)
            for name in imports:
                if name == module or name.startswith(module+'/'):
                    queue.append(name[len(module)+1:])
            relative = {p[len(folder)+1 if folder else 0:]: p for p in below}
            for pattern in patterns:
                matched = {relative[p] for p in expand(pattern.removeprefix('all:'), relative)}
                if not matched:
                    raise InputError('embed-missing', f'{path}: //go:embed {pattern} matches no committed file')
                embedded |= matched
        counted |= package_files(below, embedded)
    return counted


def check_go_mod(tree, path):
    block = False
    for line in tree.text(path).splitlines():
        line = line.split('//')[0].strip()
        if line.startswith('replace'):
            block = line.rstrip().endswith('(')
            line = '' if block else line[len('replace'):]
        elif block and line == ')':
            block = False
        elif not block:
            continue
        if '=>' in line:
            target = line.split('=>', 1)[1].split()
            if len(target) < 2 or target[0].startswith(('.', '/')):
                raise InputError('local-replace', f'{path} replaces a module with the folder {target[0]!r}')


# --- Dockerfiles --------------------------------------------------------------------------------------------------------

def instructions(text, path):
    if re.match(r'(\s*#[^\n]*\n)*?\s*#\s*(syntax|escape)\s*=', text):
        raise InputError('dockerfile', f'{path}: parser directives are not covered')
    pending = ''
    for line in text.splitlines():
        if line.lstrip().startswith('#') or not line.strip():
            continue
        if line.rstrip().endswith('\\'):
            pending += line.rstrip()[:-1]
            continue
        word, _, rest = (pending+line).strip().partition(' ')
        pending = ''
        word, rest = word.upper(), rest.strip()
        if word in ('COPY', 'ADD', 'RUN') and re.search(r'<<-?\s*["\']?[A-Za-z_]', rest):
            raise InputError('dockerfile', f'{path}: here-documents are not covered')
        if word == 'ONBUILD':
            raise InputError('dockerfile', f'{path}: ONBUILD is not covered')
        yield word, rest
    if pending:
        raise InputError('dockerfile', f'{path}: ends inside a continued line')


def context_sources(text, path):
    """The build-context paths a Dockerfile reads. Every image and download it names must be pinned by content."""
    stages, sources = [], []

    def check_from(value):
        if value.lower() in stages or (value.isdigit() and int(value) < len(stages)-1):
            return
        if not PINNED_IMAGE.fullmatch(value):
            raise InputError('unpinned-from', f'{path}: {value} has no sha256 digest')

    for word, rest in instructions(text, path):
        flags = []
        while rest.startswith('--'):
            flag, _, rest = rest.partition(' ')
            flags.append(flag[2:].partition('=')[::2])
            rest = rest.strip()
        options = dict(flags)
        if word == 'FROM':
            parts = rest.split()
            image = parts[0]
            if image != 'scratch' and image.lower() not in stages and not PINNED_IMAGE.fullmatch(image):
                raise InputError('unpinned-from', f'{path}: {image} has no sha256 digest')
            stages.append(parts[2].lower() if len(parts) == 3 and parts[1].upper() == 'AS' else f'<{len(stages)}>')
        elif word == 'RUN':
            for name, value in flags:
                if name != 'mount':
                    continue
                mount = dict(item.partition('=')[::2] for item in value.split(','))
                if 'from' in mount:
                    check_from(mount['from'])
                elif mount.get('type', 'bind') == 'bind':
                    sources.append(mount.get('source', mount.get('src', '.')))
        elif word in ('COPY', 'ADD'):
            if 'from' in options:
                check_from(options['from'])
                continue
            values = json.loads(rest) if rest.startswith('[') else shlex.split(rest)
            if len(values) < 2:
                raise InputError('dockerfile', f'{path}: {word} without a source')
            for source in values[:-1]:
                if word == 'ADD' and re.match(r'[a-z+]+://|git@', source):
                    git = re.search(r'(\.git|^git@[^#]*|^git://[^#]*)#', source)
                    pinned = (COMMIT.fullmatch(source.rpartition('#')[2]) if git else
                              re.fullmatch(r'sha256:[0-9a-f]{64}', options.get('checksum', '')))
                    if not pinned:
                        raise InputError('unpinned-download', f'{path}: {source} has no checksum or full commit')
                else:
                    sources.append(source)
    return sources


def check_sources(tree, name, dockerfile, context, listed, built):
    """Every context path the Dockerfile reads must be among the files the fingerprint counts."""
    for source in context_sources(tree.text(dockerfile), dockerfile):
        clean = source.lstrip('/').removeprefix('./').rstrip('/')
        if '$' in clean or '..' in clean.split('/'):
            raise InputError('unlisted-copy', f'{name}: {dockerfile} reads {source!r}, which cannot be checked')
        whole = clean in ('', '.')
        if context == '.':
            matched = set(tree.files) if whole else expand(clean, tree.files)
            unlisted = matched-listed
        else:  # a folder the build fills with exactly the Go binaries
            matched = built if whole else expand(clean, built)
            unlisted = set()
        if not matched or unlisted:
            detail = f'{len(unlisted)} files outside its inputs, such as {min(unlisted)}' if unlisted else 'nothing'
            raise InputError('unlisted-copy', f'{name}: {dockerfile} reads {source!r}, which is {detail}')


# --- Images -------------------------------------------------------------------------------------------------------------

def published_images(tree):
    for node in ast.parse(tree.text(PINS_SCRIPT)).body:
        if isinstance(node, ast.Assign) and [getattr(t, 'id', None) for t in node.targets] == ['IMAGES']:
            return set(ast.literal_eval(node.value))
    raise InputError('pins', f'{PINS_SCRIPT} has no IMAGES')


def value_input(label, value):
    return label, ('value', hashlib.sha256(value.encode()).hexdigest())


def image_inputs(tree, name, entry, go):
    """(counted files, single values) of one image."""
    unknown = set(entry)-ENTRY_KEYS
    if unknown:
        raise InputError('images-json', f'{name}: unknown keys {sorted(unknown)}')
    paths, values = set(), {}
    action = tree.below(ACTION)
    if f'{ACTION}/action.yml' not in action:
        raise InputError('missing-file', f'{ACTION}/action.yml is not in {tree.commit}')
    paths |= action | {p for p in tree.files if p.rpartition('/')[2] == '.gitattributes'}

    for pattern in entry.get('inputs', []):
        matched = tree.below(pattern[:-3]) if pattern.endswith('/**') else {pattern} & set(tree.files)
        if not matched:
            raise InputError('missing-file', f'{name}: input {pattern} is not in {tree.commit}')
        paths |= matched
    built = set()
    if 'go' in entry:
        built = set(entry['go']['commands'])
        if not built or entry['go']['output'] != entry['context']:
            raise InputError('images-json', f'{name}: Go commands must build into the context')
        if f"go {go['version']}" not in tree.text('go.mod').splitlines():
            raise InputError('go-version', f"go.mod does not say go {go['version']}")
        paths |= go_files(tree, built)
    for path in sorted(paths):
        if path.rpartition('/')[2] == 'go.mod':
            check_go_mod(tree, path)
        elif path.endswith('.go') and 'go' not in entry and not path.endswith('_test.go'):
            scan_go(tree.text(path), path)

    if 'commits' in entry:
        pinned = tree.json(entry['commits']['file'])
        for repository in entry['commits']['repositories']:
            commit = str(pinned.get(repository, ''))
            if not COMMIT.fullmatch(commit):
                raise InputError('unpinned-commit', f'{name}: {repository} is not a full commit')
            values.update([value_input(f"{entry['commits']['file']}#{repository}", commit)])
    if 'mirror' in entry:
        mirror = entry['mirror']
        reference = str(tree.json(mirror['file']).get('images', {}).get(mirror['image'], {})
                        .get('platforms', {}).get(mirror['platform'], ''))
        if not PINNED_IMAGE.fullmatch(reference):
            raise InputError('unpinned-from', f"{name}: {mirror['file']} has no digest for {mirror['platform']}")
        values.update([value_input(f"{mirror['file']}#{mirror['image']} {mirror['platform']}", reference)])

    dockerfile = entry.get('dockerfile')
    if dockerfile:
        if 'context' not in entry:
            raise InputError('images-json', f'{name}: a Dockerfile without a context')
        ignores = {f'{dockerfile}.dockerignore', '.dockerignore'} & set(tree.files)
        paths |= {dockerfile} | ignores
        check_sources(tree, name, dockerfile, entry['context'], paths, built)
    elif not ({'external_dockerfile', 'commits'} <= set(entry) or 'mirror' in entry):
        raise InputError('images-json', f'{name}: nothing says how it is built')
    return paths, values


def images(commit='HEAD', root=ROOT):
    """image -> Image, for the commit."""
    tree = Tree(root, commit)
    try:
        for path in tree.files:
            parts = path.split('/')
            if parts[-1] == 'go.work':
                raise InputError('go-work', f'{path}: a workspace can change what a build reads')
            if parts[0] == 'vendor' or parts[:2] == ['proxy', 'vendor']:
                raise InputError('vendor', f'{path}: vendored modules are outside the rule')
        config = tree.json(CONFIG)
        if set(config) != {'refresh_days', 'go', 'images'}:
            raise InputError('images-json', f'{CONFIG} must hold exactly refresh_days, go and images')
        published = published_images(tree)
        unknown, missing = set(config['images'])-published, published-set(config['images'])
        if unknown:
            raise InputError('unknown-image', f'{CONFIG} names {sorted(unknown)}, which pins.py does not publish')
        if missing:
            raise InputError('missing-image', f'{CONFIG} lacks {sorted(missing)}')
        found = {}
        for name, entry in config['images'].items():
            paths, values = image_inputs(tree, name, entry, config['go'])
            files = dict(values)
            for path in paths:
                files[path] = (tree.files[path][0], hashlib.sha256(tree.read(path)).hexdigest())
            go = config['go'] if 'go' in entry else None
            document = {'format': FORMAT, 'image': name, 'entry': entry, 'go': go,
                        'inputs': [[path, *files[path]] for path in sorted(files)]}
            canonical = json.dumps(document, sort_keys=True, separators=(',', ':'))
            found[name] = Image(hashlib.sha256(canonical.encode()).hexdigest(), entry, go, files)
        return found
    finally:
        tree.close()


def fingerprints(commit='HEAD', root=ROOT):
    return {name: image.fingerprint for name, image in images(commit, root).items()}


def compare(old, new, root=ROOT):
    """image -> the names of its changed inputs, for every image whose fingerprint differs between two commits."""
    before, after = images(old, root), images(new, root)
    changed = {}
    for name in sorted(set(before) | set(after)):
        a, b = before.get(name), after.get(name)
        if a and b and a.fingerprint == b.fingerprint:
            continue
        if not a or not b:
            changed[name] = ['image added' if b else 'image removed']
            continue
        names = sorted(p for p in set(a.files) | set(b.files) if a.files.get(p) != b.files.get(p))
        names += [f'{CONFIG} entry'] if a.entry != b.entry else []
        names += [f'{CONFIG} go settings'] if a.go != b.go else []
        changed[name] = names or ['fingerprint format']
    return changed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--commit', default='HEAD')
    parser.add_argument('--root', default=ROOT, type=Path, help='the repository to read')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--json', action='store_true')
    mode.add_argument('--explain', metavar='IMAGE')
    args = parser.parse_args(argv)
    try:
        found = images(args.commit, args.root)
    except InputError as failure:
        print(f'FAIL {failure}', file=sys.stderr)
        return 1
    if args.explain:
        image = found.get(args.explain)
        if not image:
            print(f'FAIL unknown-image: {args.explain}', file=sys.stderr)
            return 1
        print(f'{args.explain} {image.fingerprint}')
        print(f'entry {json.dumps(image.entry, sort_keys=True)}')
        if image.go:
            print(f'go {json.dumps(image.go, sort_keys=True)}')
        for path, (mode, digest) in sorted(image.files.items()):
            print(f'{mode} {digest} {path}')
    elif args.json:
        print(json.dumps({name: image.fingerprint for name, image in found.items()}, indent=2))
    else:
        for name, image in found.items():
            print(f'{name} {image.fingerprint}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
