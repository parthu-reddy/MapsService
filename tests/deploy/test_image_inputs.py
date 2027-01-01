"""FasterPipeline P3.2/P3.4: every published image has one fingerprint over everything that decides its content
(scripts/deploy/image_inputs.py), read from a commit, and one bounded push action. A missed input would ship old code
while reporting success. No registry or Docker daemon is contacted."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import image_inputs  # noqa: E402
import publish_plan  # noqa: E402
import pins  # noqa: E402

SCRIPT = ROOT/'scripts/deploy/image_inputs.py'
GO_IMAGES = {'app', 'tools', 'public', 'assets', 'release'}
ALL = set(pins.IMAGES)
ACTION = '.github/actions/push-image/action.yml'
MODULE = 'mapsservice.local/maps'


def git(repo, *args, env=None, data=None):
    # No background maintenance in a repository that is changed again at once, and git's own words when it refuses: on 23
    # December one commit ended with 128 on a busy Mac and the log did not say why.
    done = subprocess.run(['git', '-C', str(repo), '-c', 'user.email=t@t', '-c', 'user.name=t', '-c', 'commit.gpgsign=false',
                           '-c', 'core.autocrlf=false', '-c', 'maintenance.auto=false', '-c', 'gc.auto=0', *args],
                          capture_output=True, text=True, input=data, env=env)
    if done.returncode:
        raise RuntimeError(f'git {" ".join(args)} ended with {done.returncode}: {done.stderr.strip()}')
    return done.stdout.strip()


def temporary(case_or_class, prefix):
    folder = tempfile.mkdtemp(prefix=prefix)
    add = case_or_class.addClassCleanup if isinstance(case_or_class, type) else case_or_class.addCleanup
    add(shutil.rmtree, folder, True)
    return Path(folder)


def load_yaml(path):
    """PyYAML is not installed; Ruby's Psych is."""
    out = subprocess.run(['ruby', '-ryaml', '-rjson', '-e', 'puts JSON.dump(YAML.load_file(ARGV[0]))', str(path)],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


# --- a small repository with the real recipes -----------------------------------------------------------------------------

def go(package, *imports, extra=''):
    lines = ''.join(f'\t"{MODULE}/internal/{name}"\n' for name in imports)
    return f'package {package}\n\nimport (\n{lines}\t"fmt"\n)\n{extra}\n'


def project():
    config = json.loads((ROOT/image_inputs.CONFIG).read_text())
    real = [image_inputs.CONFIG, ACTION, image_inputs.PINS_SCRIPT, 'deploy/java-integration.json',
            'config/technology/P02-candidates.json', '.gitattributes']
    real += [entry['dockerfile'] for entry in config['images'].values() if 'dockerfile' in entry]
    files = {path: (ROOT/path).read_text() for path in real}
    files.update({
        'go.mod': f'module {MODULE}\n\ngo 1.27.5\n', 'go.sum': 'a v1 h1:x=\n',
        'internal/shared/shared.go': go('shared'),
        'internal/shared/shared_test.go': go('shared'),
        'internal/unrelated/u.go': go('unrelated'),
        'cmd/maps-build-plan/main.go': go('main', 'unrelated'),
        'docs/notes.md': 'notes\n',
        'proxy/go.mod': 'module mapsservice.local/proxy\n\ngo 1.27.5\n', 'proxy/go.sum': 'b v1 h1:y=\n',
        'proxy/admission/admission.go': 'package admission\n', 'proxy/cmd/caddy/main.go': 'package main\n',
        'deploy/postgis/initdb-postgis.sh': 'echo init\n', 'deploy/postgis/update-postgis.sh': 'echo update\n',
        'deploy/valhalla/prime-server.patch': 'a patch\n',
    })
    for name, entry in config['images'].items():
        for command in entry.get('go', {}).get('commands', []):
            own = command.replace('maps-', 'only').replace('-', '')
            files[f'cmd/{command}/main.go'] = go('main', 'shared', own)
            files[f'internal/{own}/{own}.go'] = go(own)
    return files


class Repository:
    def __init__(self, path, files):
        self.path = path
        git(path, 'init', '-q')
        self.write(files)
        self.base = self.commit()

    def write(self, files):
        for name, content in files.items():
            target = self.path/name
            if content is None:
                target.unlink()
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content)

    def commit(self):
        git(self.path, 'add', '-A', '-f')
        git(self.path, 'commit', '-qm', 'change', '--allow-empty')
        return git(self.path, 'rev-parse', 'HEAD')

    def change(self, files, mode=None):
        """A commit on top of the base with these files; the base stays checked out afterwards."""
        self.write(files)
        if mode:
            (self.path/mode).chmod(0o755)
        commit = self.commit()
        git(self.path, 'reset', '-q', '--hard', self.base)
        git(self.path, 'clean', '-qfdx')
        return commit

    def read(self, name):
        return (self.path/name).read_text()


class Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = Repository(temporary(cls, 'inputs-'), project())
        cls.before = image_inputs.fingerprints(cls.repo.base, cls.repo.path)

    def changed(self, files, mode=None):
        after = image_inputs.fingerprints(self.repo.change(files, mode), self.repo.path)
        return {name for name in after if after[name] != self.before[name]}

    def appended(self, path, text='\n// changed\n'):
        return self.changed({path: self.repo.read(path)+text})

    def config(self, edit):
        value = json.loads(self.repo.read(image_inputs.CONFIG))
        edit(value)
        return {image_inputs.CONFIG: json.dumps(value, indent=2)}


class Changes(Fixture):
    def test_every_image_has_a_fingerprint(self):
        self.assertEqual(set(self.before), ALL)
        self.assertEqual(len(set(self.before.values())), len(ALL))

    def test_each_file_changes_its_image_and_no_other(self):
        cases = {
            'proxy/go.mod': {'caddy'}, 'proxy/go.sum': {'caddy'}, 'proxy/admission/admission.go': {'caddy'},
            'proxy/cmd/caddy/main.go': {'caddy'}, 'deploy/postgis/initdb-postgis.sh': {'postgis'},
            'deploy/postgis/update-postgis.sh': {'postgis'}, 'deploy/valhalla/prime-server.patch': {'valhalla'},
            'internal/shared/shared.go': GO_IMAGES,
        }
        for name, entry in json.loads(self.repo.read(image_inputs.CONFIG))['images'].items():
            if 'dockerfile' in entry:
                cases[entry['dockerfile']] = {name}
            for command in entry.get('go', {}).get('commands', []):
                own = command.replace('maps-', 'only').replace('-', '')
                cases[f'cmd/{command}/main.go'] = {name}
                cases[f'internal/{own}/{own}.go'] = {name}
        for path, expected in cases.items():
            with self.subTest(path):
                text = '\n# changed\n' if 'Dockerfile' in path else '\n// changed\n'
                self.assertEqual(self.appended(path, text), expected)

    def test_each_images_json_entry_counts_for_its_image_only(self):
        for name in ALL:
            with self.subTest(name):
                files = self.config(lambda c: c['images'][name].update(push_minutes=99))
                self.assertEqual(self.changed(files), {name})

    def test_go_sum_counts_for_every_go_image(self):
        self.assertEqual(self.appended('go.sum', 'c v1 h1:z=\n'), GO_IMAGES)

    def test_go_mod_counts_for_every_go_image(self):
        self.assertEqual(self.appended('go.mod', '\nrequire a v1\n'), GO_IMAGES)

    def test_the_build_flags_count_for_every_go_image(self):
        files = self.config(lambda c: c['go'].update(flags=['-trimpath', '-tags=x']))
        self.assertEqual(self.changed(files), GO_IMAGES)

    def test_the_go_environment_and_version_count(self):
        self.assertEqual(self.changed(self.config(lambda c: c['go']['env'].update(GOAMD64='v3'))), GO_IMAGES)
        files = self.config(lambda c: c['go'].update(version='1.28.0'))
        files['go.mod'] = self.repo.read('go.mod').replace('1.27.5', '1.28.0')
        self.assertEqual(self.changed(files), GO_IMAGES)

    def test_the_push_action_counts_for_every_image(self):
        self.assertEqual(self.appended(ACTION, '\n# changed\n'), ALL)

    def test_only_the_commits_its_build_and_tests_read_count_for_the_gateway(self):
        path = 'deploy/java-integration.json'
        value = json.loads(self.repo.read(path))
        for key, expected in (('ApiGateway', {'gateway'}), ('Deployment', {'gateway'}), ('MarketplaceService', {'gateway'}),
                              ('CommunicationService', {'gateway'}), ('IdentityService', set()),
                              ('description', set())):
            with self.subTest(key):
                self.assertEqual(self.changed({path: json.dumps({**value, key: 'c' * 40})}), expected)

    def test_only_the_arm64_reference_counts_for_martin(self):
        path = 'config/technology/P02-candidates.json'
        for platform, expected in (('linux/arm64', {'martin'}), ('linux/amd64', set())):
            with self.subTest(platform):
                value = json.loads(self.repo.read(path))
                value['images']['martin']['platforms'][platform] = 'ghcr.io/maplibre/martin:3@sha256:'+'a' * 64
                self.assertEqual(self.changed({path: json.dumps(value)}), expected)

    def test_tests_documents_unrelated_packages_and_the_refresh_age_change_nothing(self):
        cases = {
            'a test': {'internal/shared/shared_test.go': go('shared', extra='// more')},
            'a new test': {'internal/onlydb/new_test.go': go('onlydb')},
            'a document': {'docs/notes.md': 'other\n'},
            'an unrelated package': {'internal/unrelated/u.go': go('unrelated', extra='var X = 1')},
            'an unserved command': {'cmd/maps-build-plan/main.go': go('main')},
            'refresh_days': self.config(lambda c: c.update(refresh_days=3)),
        }
        for label, files in cases.items():
            with self.subTest(label):
                self.assertEqual(self.changed(files), set())

    def test_an_embedded_file_counts_wherever_it_is(self):
        embed = go('shared', extra='import "embed"\n')  # not used as Go; only the directive matters
        embed = ('package shared\n\nimport "embed"\n\n//go:embed sql/*.sql "data" all:x_test.go\n'
                 'var files embed.FS\n')
        self.repo.write({'internal/shared/shared.go': embed, 'internal/shared/sql/a.sql': 'one\n',
                         'internal/shared/data/deep/_b.txt': 'one\n', 'internal/shared/x_test.go': 'package shared\n'})
        base = self.repo.commit()
        before = image_inputs.fingerprints(base, self.repo.path)
        self.addCleanup(git, self.repo.path, 'reset', '-q', '--hard', self.repo.base)
        for path in ('internal/shared/sql/a.sql', 'internal/shared/data/deep/_b.txt', 'internal/shared/x_test.go'):
            with self.subTest(path):
                self.repo.write({path: 'package shared // two\n'})
                after = image_inputs.fingerprints(self.repo.commit(), self.repo.path)
                git(self.repo.path, 'reset', '-q', '--hard', base)
                self.assertEqual({n for n in after if after[n] != before[n]}, GO_IMAGES)

    def test_files_below_a_package_count_even_unembedded(self):
        self.assertEqual(self.changed({'internal/shared/asm/include.h': 'x\n'}), GO_IMAGES)

    def test_a_build_tagged_file_counts_and_so_does_what_it_imports(self):
        tagged = '//go:build darwin && never\n\n'+go('onlydb', 'unrelated')
        self.repo.write({'internal/onlydb/tagged.go': tagged})
        base = self.repo.commit()
        self.addCleanup(git, self.repo.path, 'reset', '-q', '--hard', self.repo.base)
        self.assertIn('internal/unrelated/u.go', image_inputs.images(base, self.repo.path)['tools'].files)
        before = image_inputs.fingerprints(base, self.repo.path)
        self.repo.write({'internal/unrelated/u.go': go('unrelated', extra='var X = 2')})
        after = image_inputs.fingerprints(self.repo.commit(), self.repo.path)
        self.assertEqual({n for n in after if after[n] != before[n]}, {'tools'})

    def test_a_rename_and_a_changed_mode_count(self):
        script = 'deploy/postgis/update-postgis.sh'
        package = self.repo.read('proxy/admission/admission.go')
        files = {'proxy/admission/admission.go': None, 'proxy/admission/renamed.go': package}
        self.assertEqual(self.changed(files), {'caddy'})
        self.assertEqual(self.changed({}, mode=script), {'postgis'})
        self.assertEqual(self.changed({}, mode='internal/onlydb/onlydb.go'), {'tools'})

    def test_a_dockerignore_counts_for_the_images_built_from_the_repository(self):
        self.assertEqual(self.changed({'deploy/Dockerfile.cache.dockerignore': '*\n'}), {'cache'})

    def test_compare_names_the_changed_inputs(self):
        files = self.config(lambda c: c['images']['caddy'].update(push_minutes=99))
        files['deploy/postgis/initdb-postgis.sh'] = 'echo other\n'
        self.assertEqual(image_inputs.compare(self.repo.base, self.repo.change(files), self.repo.path),
                         {'caddy': [image_inputs.CONFIG+' entry'], 'postgis': ['deploy/postgis/initdb-postgis.sh']})
        flags = self.repo.change(self.config(lambda c: c['go'].update(flags=[])))
        self.assertEqual(image_inputs.compare(self.repo.base, flags, self.repo.path),
                         {name: [image_inputs.CONFIG+' go settings'] for name in GO_IMAGES})

    def test_same_commit_same_result_from_another_folder_with_a_dirty_tree(self):
        self.addCleanup(git, self.repo.path, 'clean', '-qfdx')
        self.addCleanup(git, self.repo.path, 'reset', '-q', '--hard', self.repo.base)
        self.repo.write({'internal/shared/shared.go': 'not Go at all\n', 'internal/shared/untracked.go': 'x\n',
                         image_inputs.CONFIG: '{}', 'go.sum': 'dirty\n'})
        out = subprocess.run([sys.executable, str(SCRIPT), '--root', str(self.repo.path), '--commit', 'HEAD', '--json'],
                             cwd=tempfile.gettempdir(), capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout), self.before)

    def test_the_command_line_prints_explains_and_fails_by_name(self):
        def run(*args):
            return subprocess.run([sys.executable, str(SCRIPT), '--root', str(self.repo.path), *args],
                                  capture_output=True, text=True)
        self.assertIn(f"tools {self.before['tools']}", run().stdout.splitlines())
        self.assertIn('internal/onlydb/onlydb.go', run('--explain', 'tools').stdout)
        self.assertIn('unknown-image', run('--explain', 'nothing').stderr)
        missing = run('--commit', 'f' * 40)
        self.assertEqual(missing.returncode, 1)
        self.assertIn('unknown-commit', missing.stderr)


class Stops(Fixture):
    def stops(self, code, files):
        commit = self.repo.change(files)
        with self.assertRaises(image_inputs.InputError) as raised:
            image_inputs.fingerprints(commit, self.repo.path)
        self.assertEqual(raised.exception.code, code, str(raised.exception))

    def test_layouts_the_rule_does_not_cover(self):
        mod, proxy = self.repo.read('go.mod'), self.repo.read('proxy/go.mod')
        for label, code, files in (
                ('workspace', 'go-work', {'go.work': 'go 1.27.5\n'}),
                ('vendor', 'vendor', {'vendor/modules.txt': '\n'}),
                ('proxy vendor', 'vendor', {'proxy/vendor/modules.txt': '\n'}),
                ('replace', 'local-replace', {'go.mod': mod+'replace a => ../a\n'}),
                ('replace block', 'local-replace', {'proxy/go.mod': proxy+'replace (\n\ta v1 => ./a // why\n)\n'}),
                ('cgo', 'cgo', {'internal/shared/c.go': '//go:build darwin\n\npackage shared\n\nimport "C"\n'}),
                ('proxy cgo', 'cgo', {'proxy/admission/c.go': 'package admission\nimport "C"\n'}),
                ('embed', 'embed-missing', {'internal/shared/e.go': 'package shared\n//go:embed gone.sql\nvar s string\n'}),
                ('no package', 'missing-package', {'internal/shared/e.go': go('shared', 'gone')}),
                ('link', 'not-a-file', {}),
        ):
            with self.subTest(label):
                if label == 'link':
                    (self.repo.path/'deploy/postgis/link.sh').symlink_to('/etc/hosts')
                self.stops(code, files)

    def test_a_remote_replace_is_accepted(self):
        self.assertEqual(self.appended('go.mod', '\nreplace a => b v1.0.0\n'), GO_IMAGES)

    def test_a_copy_source_outside_the_listed_inputs(self):
        for label, path, line in (
                ('outside', 'deploy/Dockerfile.cache', 'COPY docs/notes.md /n'),
                ('whole context', 'deploy/Dockerfile.cache', 'COPY . /all'),
                ('json form', 'deploy/Dockerfile.cache', 'COPY ["docs/notes.md", "/n"]'),
                ('wildcard', 'deploy/Dockerfile.postgis', 'COPY deploy/*/*.sh docs/*.md /x/'),
                ('variable', 'deploy/Dockerfile.postgis', 'COPY $WHAT /x'),
                ('nothing', 'deploy/Dockerfile.postgis', 'COPY absent /x'),
                ('add', 'deploy/Dockerfile.cache', 'ADD --chown=1 docs/notes.md /n'),
                ('mount', 'deploy/Dockerfile.cache', 'RUN --mount=type=bind,source=docs,target=/d true'),
                ('default mount', 'deploy/Dockerfile.cache', 'RUN --mount=target=/d true'),
                ('continued', 'deploy/Dockerfile.cache', 'COPY \\\n  # why\n  docs/notes.md \\\n  /n'),
                ('not a binary', 'deploy/Dockerfile.tools', 'COPY maps-edge /x'),
        ):
            with self.subTest(label):
                self.stops('unlisted-copy', {path: self.repo.read(path)+line+'\n'})

    def test_every_image_and_download_is_pinned(self):
        digest = '@sha256:'+'a' * 64
        for label, code, line in (
                ('from', 'unpinned-from', 'FROM alpine:3 AS more'),
                ('variable from', 'unpinned-from', 'FROM ${BASE}'),
                ('copy from', 'unpinned-from', 'COPY --from=alpine:3 /a /a'),
                ('mount from', 'unpinned-from', 'RUN --mount=from=alpine:3,target=/d true'),
                ('url', 'unpinned-download', 'ADD https://example.org/a.tar.gz /a'),
                ('bad checksum', 'unpinned-download', 'ADD --checksum=md5:1 https://example.org/a /a'),
                ('git branch', 'unpinned-download', 'ADD https://example.org/a.git#main /a'),
                ('heredoc', 'dockerfile', 'RUN <<EOF\ntrue\nEOF'),
        ):
            with self.subTest(label):
                path = 'deploy/Dockerfile.cache'
                self.stops(code, {path: self.repo.read(path)+line+'\n'})
        path = 'deploy/Dockerfile.cache'
        allowed = (f'FROM alpine{digest} AS one\nFROM scratch\nCOPY --from=one /a /a\nCOPY --from=0 /a /b\n'
                   f'COPY --from=alpine{digest} /a /c\nADD --checksum=sha256:{"b" * 64} https://example.org/a /d\n'
                   f'ADD https://example.org/a.git#{"c" * 40} /e\nRUN --mount=type=cache,target=/c true\n')
        self.assertEqual(self.changed({path: allowed}), {'cache'})

    def test_images_json_names_exactly_the_published_images(self):
        self.stops('unknown-image', self.config(lambda c: c['images'].update(stray=c['images']['cache'])))
        self.stops('missing-image', self.config(lambda c: c['images'].pop('cache')))
        self.stops('images-json', self.config(lambda c: c['images']['cache'].update(build_args=['A=1'])))


class Imports(unittest.TestCase):
    def test_every_import_form_and_nothing_that_only_looks_like_one(self):
        text = '''// import "no/comment"
/* package x
import "no/block" */
//go:build linux

package main

import "a/plain"
import alias "a/alias"
import . "a/dot"
import _ "a/blank"; import `a/raw`
import (
    "a/grouped" // "no/trailing"
    /* "no/inner" */ x "a/after"
    _ "a/last")

var s = "import \\"no/string\\" //go:embed no"
var r = `
import "no/rawstring"
//go:embed no/rawstring
`
'''
        imports, embeds = image_inputs.scan_go(text, 'x.go')
        self.assertEqual(imports, ['a/plain', 'a/alias', 'a/dot', 'a/blank', 'a/raw', 'a/grouped', 'a/after', 'a/last'])
        self.assertEqual(embeds, [])


# --- the real repository ----------------------------------------------------------------------------------------------------

def snapshot(case_class):
    """A commit of the working tree (HEAD plus its uncommitted files) in a throwaway clone that shares the objects."""
    clone = temporary(case_class, 'snapshot-')/'repo'
    subprocess.run(['git', 'clone', '-q', '--shared', '--no-checkout', str(ROOT), str(clone)], check=True)
    head = git(ROOT, 'rev-parse', 'HEAD')
    env = {**os.environ, 'GIT_INDEX_FILE': str(clone/'snapshot-index')}
    git(clone, 'read-tree', head, env=env)
    names = git(ROOT, 'diff', '--name-only', '--no-renames', '-z', 'HEAD').split('\0')
    names += git(ROOT, 'ls-files', '--others', '--exclude-standard', '-z').split('\0')
    for name in filter(None, names):
        path = ROOT/name
        if path.is_file():
            blob = git(clone, 'hash-object', '-w', '--path', name, str(path))
            mode = '100755' if os.access(path, os.X_OK) else '100644'
            git(clone, 'update-index', '--add', '--cacheinfo', f'{mode},{blob},{name}', env=env)
        else:
            git(clone, 'update-index', '--force-remove', name, env=env)
    tree = git(clone, 'write-tree', env=env)
    return clone, git(clone, 'commit-tree', tree, '-p', head, '-m', 'snapshot')


def pinned_go():
    """go 1.27.5 and its environment: the one on PATH (CI), else the pinned toolchain under .tools. A worktree under
    .claude/worktrees shares the main checkout's .tools, so parents are searched too."""
    pinned = [parent/'.tools' for parent in (ROOT, *ROOT.parents)]
    candidates = [(shutil.which('go'), pinned[0])]
    candidates += [(str(tools/'go/go1.27.5-darwin-arm64/go/bin/go'), tools) for tools in pinned]
    for go_binary, tools in candidates:
        if not go_binary or not Path(go_binary).exists():
            continue
        env = {**os.environ, 'GOTOOLCHAIN': 'local', 'GOTELEMETRY': 'off'}
        version = subprocess.run([go_binary, 'env', 'GOVERSION'], capture_output=True, text=True, env=env).stdout.strip()
        if version == 'go1.27.5':
            if (tools/'go-path').is_dir():
                env.setdefault('GOCACHE', str(tools/'go-cache'))
                env.setdefault('GOPATH', str(tools/'go-path'))
            return go_binary, env
    return None, None


class RealRepository(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo, cls.commit = snapshot(cls)
        cls.images = image_inputs.images(cls.commit, cls.repo)
        cls.config = json.loads((ROOT/image_inputs.CONFIG).read_text())

    def test_every_published_image_is_listed_once_and_fingerprinted(self):
        text = (ROOT/image_inputs.CONFIG).read_text()
        keys = json.loads(text, object_pairs_hook=lambda pairs: [key for key, _ in pairs] if 'gateway' in dict(pairs)
                          else dict(pairs))['images']
        self.assertEqual(sorted(keys), sorted(ALL))
        self.assertEqual(set(self.images), ALL)
        self.assertEqual(self.config['refresh_days'], 7)

    def test_every_dockerfile_copy_and_the_action_are_counted(self):
        for name, image in self.images.items():
            with self.subTest(name):
                self.assertIn(ACTION, image.files)
                if 'dockerfile' in image.entry:
                    self.assertIn(image.entry['dockerfile'], image.files)
                self.assertEqual('go.sum' in image.files, name in GO_IMAGES)
        self.assertIn('internal/platform/database/schema_window.json', self.images['tools'].files)
        self.assertIn('internal/platform/database/sql/bootstrap.sql', self.images['tools'].files)
        self.assertNotIn('internal/nationaltiles/planetiler_pin.go',
                         {p for name in GO_IMAGES for p in self.images[name].files})

    def test_system_packages_means_not_built_from_scratch(self):
        for name, entry in self.config['images'].items():
            with self.subTest(name):
                scratch = 'dockerfile' in entry and bool(re.search(r'^FROM scratch$', (ROOT/entry['dockerfile']).read_text(), re.M))
                self.assertEqual(entry['system_packages'], not scratch and name != 'martin')

    def test_go_reaches_no_file_the_rule_lacks(self):
        go_binary, env = pinned_go()
        if not go_binary:
            self.skipTest('no go 1.27.5')
        env.update(self.config['go']['env'])
        kinds = ('GoFiles', 'CgoFiles', 'CFiles', 'CXXFiles', 'MFiles', 'HFiles', 'FFiles', 'SFiles', 'SysoFiles',
                 'SwigFiles', 'SwigCXXFiles', 'EmbedFiles')
        for name in sorted(GO_IMAGES):
            with self.subTest(name):
                commands = [f"./cmd/{c}" for c in self.config['images'][name]['go']['commands']]
                out = subprocess.run([go_binary, 'list', '-deps', *self.config['go']['flags'],
                                      '-json=ImportPath,Dir,Module,'+','.join(kinds), *commands],
                                     cwd=ROOT, env=env, capture_output=True, text=True)
                self.assertEqual(out.returncode, 0, out.stderr)
                decoder, text, needed = json.JSONDecoder(), out.stdout.strip(), set()
                while text:
                    package, end = decoder.raw_decode(text)
                    text = text[end:].strip()
                    if package.get('Module', {}).get('Path') != MODULE:
                        continue
                    folder = Path(package['Dir']).resolve().relative_to(ROOT.resolve())
                    needed |= {(folder/f).as_posix() for kind in kinds for f in package.get(kind) or []}
                self.assertTrue(needed)
                self.assertEqual(sorted(needed-set(self.images[name].files)), [])


class RecipeMatchesWorkflow(unittest.TestCase):
    """The builds the workflow starts for each image are the ones images.json, and so the fingerprint, describe."""

    @classmethod
    def setUpClass(cls):
        cls.jobs = load_yaml(ROOT/'.github/workflows/publish-images.yml')['jobs']
        cls.config = json.loads((ROOT/image_inputs.CONFIG).read_text())
        cls.build = {name: dict(tag='t', source='s', platforms=entry['platforms']) for name, entry in cls.config['images'].items()}
        cls.outputs = publish_plan.outputs(dict(build=cls.build))
        cls.rows = json.loads(cls.outputs['builds'])

    def test_every_image_has_its_builds(self):
        self.assertEqual({row['image'] for row in self.rows}, ALL-{'martin', 'gateway'})
        self.assertEqual((self.outputs['gateway'], self.outputs['mirror_tag'], self.outputs['mirror_source'], self.outputs['join']),
                         ('true', 't', 's', 'true'))
        self.assertEqual(len({row['answer'] for row in self.rows}), len(self.rows))
        for name in ALL-{'martin', 'gateway'}:
            entry, rows = self.config['images'][name], [row for row in self.rows if row['image'] == name]
            with self.subTest(name):
                self.assertEqual([row['platform'] for row in rows], entry['platforms'])
                for row in rows:
                    self.assertEqual((row['file'], row['context'], row['push_minutes'], row['runner']),
                                     (entry['dockerfile'], entry['context'], entry['push_minutes'], entry['runners'][row['platform']]))
                    self.assertEqual(row['go'], self.config['go']['version'] if 'go' in entry else '')
                    repository = f'hyd.ocir.io/axboggo7hxqm/maps/{name}'
                    if len(rows) == 1:
                        self.assertEqual((row['tags'], row['outputs']), (f'{repository}:t', ''))
                    else:
                        self.assertEqual((row['tags'], row['outputs']), (
                            '', f'type=image,name={repository},push-by-digest=true,name-canonical=true,push=true'))

    def test_the_build_job_uses_every_value_of_its_row(self):
        text = json.dumps(self.jobs['build'])
        self.assertEqual(set(re.findall(r'matrix\.(\w+)', text)), set(self.rows[0]))
        push = next(step for step in self.jobs['build']['steps'] if step.get('id') == 'push')
        self.assertEqual(push['with'], {'context': '${{ matrix.context }}', 'file': '${{ matrix.file }}',
                                        'platforms': '${{ matrix.platform }}', 'tags': '${{ matrix.tags }}',
                                        'outputs': '${{ matrix.outputs }}', 'push-minutes': '${{ matrix.push_minutes }}'})
        self.assertEqual(self.jobs['build']['runs-on'], '${{ matrix.runner }}')

    def test_the_gateway_build_and_the_mirror_match(self):
        job, entry = self.jobs['gateway'], self.config['images']['gateway']
        steps = job['steps']
        java = next(s for s in steps if s.get('uses', '').startswith('actions/setup-java@'))['with']
        self.assertEqual((java['java-version'], java['distribution']),
                         (entry['maven']['java_version'], entry['maven']['distribution']))
        self.assertEqual([s['run'] for s in steps if s.get('run', '').startswith('mvn')], [entry['maven']['command']])
        repositories = [s['with']['repository'].split('/')[1] for s in steps if 'repository' in s.get('with', {})]
        self.assertEqual(repositories, entry['commits']['repositories'])
        push = next(step for step in steps if step.get('id') == 'push')['with']
        self.assertEqual((push['context'], push['file'], [push['platforms']], push['push-minutes'], job['runs-on']),
                         (entry['context'], entry['external_dockerfile'], entry['platforms'], entry['push_minutes'],
                          entry['runners']['linux/arm64']))
        mirror = self.config['images']['martin']
        step = next(step for step in self.jobs['mirror']['steps'] if step.get('id') == 'push')
        self.assertEqual((step['timeout-minutes'], self.jobs['mirror']['runs-on']),
                         (mirror['push_minutes'], mirror['runners'][mirror['mirror']['platform']]))
        for name in ('gateway', 'mirror'):
            image = 'martin' if name == 'mirror' else name
            answer = next(s for s in self.jobs[name]['steps'] if s.get('name') == 'Hand the digest over')['env']['ANSWER']
            self.assertEqual(answer, publish_plan.part(image, self.config['images'][image]['platforms'][0]))


# --- the push action ----------------------------------------------------------------------------------------------------

class PushAction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.action = load_yaml(ROOT/ACTION)
        cls.steps = cls.action['runs']['steps']

    def test_one_push_and_one_retry_on_a_fresh_builder(self):
        setup, push, fresh, retry = self.steps
        builder = 'docker/setup-buildx-action@f87e5991a6d7451dcb8d9637bfbc97413f497069'
        self.assertEqual((setup['uses'], fresh['uses']), (builder, builder))
        self.assertIn(builder, (ROOT/'.github/workflows/publish-images.yml').read_text())
        self.assertTrue(push['continue-on-error'])
        self.assertNotIn('continue-on-error', retry)
        for step in (fresh, retry):
            self.assertEqual(step['if'], "steps.push.outcome == 'failure'")
        self.assertEqual((push['run'], push['env'], push['shell']), (retry['run'], retry['env'], retry['shell']))
        self.assertEqual(self.action['outputs']['digest']['value'],
                         '${{ steps.push.outputs.digest || steps.retry.outputs.digest }}')
        self.assertNotIn('secrets.', (ROOT/ACTION).read_text())
        for step in self.steps:
            self.assertNotIn('timeout-minutes', step)  # GitHub refuses it in a composite action
            self.assertNotIn('${{', step.get('run', ''))  # inputs reach the shell as variables only

    def run_push(self, digest='sha256:'+'d' * 64, **env):
        folder = temporary(self, 'push-')
        (folder/'timeout').write_text('#!/bin/sh\necho "timeout $1 $2" >> "$LOG"\nshift 2\nexec "$@"\n')
        (folder/'docker').write_text(
            '#!/bin/sh\necho "docker $*" >> "$LOG"\nwhile [ $# -gt 1 ]; do [ "$1" = --metadata-file ] && '
            f'echo \'{{"containerimage.digest":"{digest}"}}\' > "$2"; shift; done\n')
        for name in ('timeout', 'docker'):
            (folder/name).chmod(0o755)
        values = {'CONTEXT': 'out/app', 'FILE': 'deploy/Dockerfile.app', 'PLATFORMS': 'linux/arm64', 'TAGS': '',
                  'OUTPUTS': '', 'PUSH_MINUTES': '8', **env}
        out = subprocess.run(['bash', '-eo', 'pipefail', '-c', self.steps[1]['run']], capture_output=True, text=True,
                             env={**os.environ, **values, 'PATH': f"{folder}:{os.environ['PATH']}",
                                  'LOG': str(folder/'log'), 'GITHUB_OUTPUT': str(folder/'output')})
        read = lambda name: (folder/name).read_text() if (folder/name).exists() else ''
        return out, read('log'), read('output')

    def test_a_tagged_push_is_bounded_and_returns_the_digest(self):
        out, log, output = self.run_push(TAGS='registry/maps/app:abc')
        self.assertEqual(out.returncode, 0, out.stdout+out.stderr)
        self.assertIn('timeout --kill-after=30 480\n', log)
        self.assertIn('docker buildx build --file deploy/Dockerfile.app --platform linux/arm64 --provenance=mode=max '
                      '--tag registry/maps/app:abc --push --metadata-file ', log)
        self.assertTrue(log.rstrip().endswith(' out/app'))
        self.assertEqual(output, 'digest=sha256:'+'d' * 64+'\n')

    def test_a_push_by_digest_uses_the_output_as_given(self):
        value = 'type=image,name=r/valhalla,push-by-digest=true,name-canonical=true,push=true'
        out, log, output = self.run_push(OUTPUTS=value)
        self.assertEqual(out.returncode, 0, out.stdout+out.stderr)
        self.assertIn(f'--output {value} --metadata-file', log)
        self.assertNotIn('--tag', log)

    def test_no_digest_or_unclear_inputs_fail(self):
        for label, arguments in (('no digest', {'digest': '', 'TAGS': 't'}), ('neither', {}),
                                 ('both', {'TAGS': 't', 'OUTPUTS': 'o'}), ('minutes', {'TAGS': 't', 'PUSH_MINUTES': '0'})):
            with self.subTest(label):
                out, _, output = self.run_push(**arguments)
                self.assertNotEqual(out.returncode, 0)
                self.assertEqual(output, '')


if __name__ == '__main__':
    unittest.main()
