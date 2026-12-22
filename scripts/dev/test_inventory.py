#!/usr/bin/env python3
"""List every test scripts/dev/ci.py runs, without running one, so that a later split cannot lose a test.

usage: test_inventory.py write OUTPUT [--ref COMMIT] [--node-modules DIRECTORY]
       test_inventory.py check RECORDED [--node-modules DIRECTORY]

Python ids come from unittest discovery. Node titles come from loading each test file with a stand-in node:test that
collects the titles and never calls a test body, so tests made in a loop are listed; subtests would not be, and a file
that has one is refused. `write --ref` reads the files of that commit; otherwise the working tree is read, which is
also what `check` does. node_modules (apps/web) is needed: one map test reads maplibre when it loads.
`check` exits 1 and names each recorded test that is gone. Node tests are matched by title, so one may change file.
"""
import argparse
import base64
import collections
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PYTHON_SUITES = ('foundation', 'maintenance', 'deploy', 'performance')
NODE_FILES = ('tests/map/*.test.mjs', 'tests/performance/*.test.mjs', 'scripts/testing/browser_scopes.mjs')
GO_STAGES = ('go-modules', 'go-vet', 'integration-compile', 'go-race', 'proxy-module')

LIST_PYTHON = """
import json, sys, unittest
def ids(suite):
    for item in suite:
        yield from ids(item) if isinstance(item, unittest.TestSuite) else [item]
found = list(ids(unittest.TestLoader().discover(sys.argv[1], top_level_dir=sys.argv[1])))
broken = [test.id() for test in found if type(test).__module__ == 'unittest.loader']
if broken:
    raise SystemExit('did not load: ' + ', '.join(broken))
print(json.dumps(sorted(test.id() for test in found)))
"""

STAND_IN = """
import {realpathSync,writeFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
const titles=[];
// The line of the test() call in the file being listed, as node:test reports it; 0 when another module made the call.
const own=pathToFileURL(realpathSync(process.argv[1])).href+':';
function place(){const at=new Error().stack.split('\\n').map(frame=>frame.split(own)[1]).find(Boolean);return at?Number(at.split(':')[0]):0;}
function test(name){if(typeof name!=='string')throw new Error('a test without a title cannot be listed');titles.push([place(),name]);}
test.skip=test.todo=test.only=test;
function unsupported(){throw new Error('describe and suite are not listed: extend scripts/dev/test_inventory.py');}
export {test,test as it,unsupported as describe,unsupported as suite};
export function before(){} export function after(){} export function beforeEach(){} export function afterEach(){}
export default test;
process.on('exit',()=>writeFileSync(process.env.TEST_TITLES,JSON.stringify(titles)));
"""


def data_url(source):
    return 'data:text/javascript;base64,' + base64.b64encode(source.encode()).decode()


def python_tests(root, suite):
    done = subprocess.run([sys.executable, '-B', '-c', LIST_PYTHON, 'tests/' + suite], cwd=root, capture_output=True,
                          text=True, timeout=120)
    if done.returncode:
        raise SystemExit(f'tests/{suite}: {done.stderr.strip()}')
    return json.loads(done.stdout.splitlines()[-1])


def node_titles(root, file):
    return sorted(title for _, title in node_places(root, file))


def node_places(root, file):
    """[(line of its test() call, title)] of every test the file makes."""
    if re.search(r'\b(?:t|tc|ctx|context)\.test\(', (root / file).read_text()):
        raise SystemExit(f'{file}: subtests are not listed; extend scripts/dev/test_inventory.py')
    hook = ("import {registerHooks} from 'node:module';registerHooks({resolve(s,c,next){return s==='node:test'?"
            f"{{url:{json.dumps(data_url(STAND_IN))},shortCircuit:true}}:next(s,c);}}}});")
    with tempfile.TemporaryDirectory() as folder:
        titles = Path(folder) / 'titles.json'
        done = subprocess.run(['node', '--experimental-strip-types', '--import', data_url(hook), file], cwd=root,
                              env=dict(os.environ, TEST_TITLES=str(titles)), capture_output=True, text=True, timeout=60)
        if done.returncode:
            raise SystemExit(f'{file} did not load: {done.stderr.strip()[-2000:]}')
        found = json.loads(titles.read_text()) if titles.is_file() else []
    if not found:
        raise SystemExit(f'{file}: no tests found')
    return [(line, title) for line, title in found]


def inventory(root):
    files = sorted({path.relative_to(root).as_posix() for pattern in NODE_FILES for path in root.glob(pattern)})
    return {'python': {suite: python_tests(root, suite) for suite in PYTHON_SUITES},
            'node': {file: node_titles(root, file) for file in files},
            'go_stages': list(GO_STAGES)}


def missing(recorded, current):
    """Each recorded test that current lacks: Python by id, Node by title and how often it occurs, Go by stage name."""
    def names(listing):
        found = collections.Counter('python ' + test for tests in listing['python'].values() for test in tests)
        found.update('node ' + title for titles in listing['node'].values() for title in titles)
        found.update('go ' + stage for stage in listing['go_stages'])
        return found
    return sorted((names(recorded) - names(current)).elements())


def link_modules(root, node_modules):
    target = root / 'apps/web/node_modules'
    if node_modules and not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.symlink_to(Path(node_modules).resolve(), target_is_directory=True)
        return target


def exported(ref, folder):
    """One commit checked out under folder; returns the commit's full id. A real checkout, because a test file may ask
    git about its tree while it loads."""
    def git(*args, cwd=ROOT):
        return subprocess.run(['git', *args], cwd=cwd, capture_output=True, check=True, timeout=120).stdout
    commit = git('rev-parse', ref + '^{commit}').decode().strip()
    tree = Path(folder) / 'tree'
    git('clone', '--quiet', '--shared', '--no-checkout', str(ROOT), str(tree))
    git('checkout', '--quiet', '--detach', commit, cwd=tree)
    return commit


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=('write', 'check'))
    parser.add_argument('file', type=Path)
    parser.add_argument('--ref')
    parser.add_argument('--node-modules')
    args = parser.parse_args(argv)
    if args.action == 'check' and args.ref:
        parser.error('check reads the working tree')
    with tempfile.TemporaryDirectory() as folder:
        root, taken = ROOT, {}
        if args.ref:
            taken = {'commit': exported(args.ref, folder)}
            root = Path(folder) / 'tree'
        link = link_modules(root, args.node_modules)
        try:
            current = inventory(root)
        finally:
            if link:
                link.unlink()
    if args.action == 'write':
        args.file.write_text(json.dumps({**taken, **current}, indent=1, sort_keys=True, ensure_ascii=False) + '\n')
        return 0
    lost = missing(json.loads(args.file.read_text()), current)
    print('\n'.join('missing: ' + name for name in lost) or 'every recorded test is present')
    return 1 if lost else 0


if __name__ == '__main__':
    raise SystemExit(main())
