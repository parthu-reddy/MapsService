#!/usr/bin/env python3
"""Programmatic validation for docs/implementation-plan/SharedSignInUI.

  python3 scripts/testing/shared_signin_ui.py phase1 --labouffe PATH   # the FoodDeliveryAppUI checkout
  python3 scripts/testing/shared_signin_ui.py phase2                   # Maps pins and installs the package
  python3 scripts/testing/shared_signin_ui.py phase3                   # Maps has no sign-in of its own

Each check prints PASS or FAIL with its evidence; any FAIL exits 1. Imports are resolved structurally
(aliases, relative paths, the @shared/ui barrel by named export), never by bare grep (CP-063).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = '@labouffe/ui'
PACKAGE_DIR = 'packages/labouffe-ui'
# What the shared presentation may depend on. Anything else (a protocol module, a store) fails.
EXTERNAL_ALLOW = {'react', 'react-dom', 'react/jsx-runtime', 'motion/react', 'lucide-react'}
# Protocol and storage modules that must never reach the package or Maps.
PROTOCOL = ('authApi', 'tokenStore', 'authFetch', 'zodios', 'useOtpLogin', 'axiosFetchAdapter', 'sessionKeepAlive')
# Presentation owned by the package: an exported declaration of any of these outside it is a duplicate.
OWNED = ('AuthForm', 'SessionManagementModal', 'OtpSignIn', 'Button', 'Spinner', 'Input', 'Surface',
         'surfaceStyle', 'SignInSheet', 'Overlay', 'Modal', 'useMotionPresets', 'formatPhone', 'Switch', 'Tabs',
         'ToastRegion', 'StatusPill', 'Skeleton', 'ThemeToggle', 'createMapPin', 'Sheet', 'IconButton',
         'SegmentedControl', 'Chip', 'ChipRow', 'SearchField', 'ContextMenu')
# Copy that only the package's sign-in renders.
LOGIN_COPY = ('Send One-Time OTP', 'ENTER SECURE CODE', 'Verify & Secure Log In', 'Session Limit Reached',
              'Resend SMS Code')
IMPORT_RE = re.compile(r'(?:^|[;\s])(?:import|export)\s+(type\s+)?(?:([\w*{}\s,$]+?)\s+from\s+)?[\'"]([^\'"]+)[\'"]', re.M)
DYNAMIC_RE = re.compile(r'import\(\s*[\'"]([^\'"]+)[\'"]\s*\)')
SOURCE_EXT = ('.ts', '.tsx', '.mts', '.mjs', '.js')

failures: list[str] = []


def check(name: str, ok: bool, detail: object = '') -> None:
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok or detail == '' else f': {detail}'))
    if not ok:
        failures.append(name)


def strip_comments(text: str) -> str:
    text = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
    return re.sub(r'(?m)(^|[^:\'"])//.*$', r'\1', text)


def sources(base: Path, exclude=('node_modules', 'dist', '.labouffe-ui')) -> list[Path]:
    out = []
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in exclude]
        out += [Path(dirpath) / f for f in filenames if f.endswith(SOURCE_EXT) and not f.endswith('.d.ts')]
    return sorted(out)


def imports(path: Path) -> list[tuple[str, str]]:
    """(specifier, imported-names clause) for every static and dynamic import/export-from."""
    text = strip_comments(path.read_text(encoding='utf-8'))
    found = [(m.group(3), m.group(2) or '') for m in IMPORT_RE.finditer(text)]
    return found + [(m.group(1), '') for m in DYNAMIC_RE.finditer(text)]


class Resolver:
    def __init__(self, root: Path, aliases: dict[str, str]):
        self.root, self.aliases = root, aliases

    def resolve(self, frm: Path, spec: str) -> Path | None:
        if spec.startswith('.'):
            base = (frm.parent / spec)
        else:
            for prefix, target in self.aliases.items():
                if spec == prefix.rstrip('/') or spec.startswith(prefix):
                    base = self.root / (target + spec[len(prefix):]) if prefix.endswith('/') else self.root / target
                    break
            else:
                return None
        base = Path(os.path.normpath(base))
        for suffix in ('', '.ts', '.tsx', '.d.ts', '/index.ts', '/index.tsx'):
            candidate = Path(str(base) + suffix)
            if candidate.is_file():
                return candidate
        return base  # unresolved: returned so the caller can report it


def closure(resolver: Resolver, entries: list[Path]) -> tuple[set[Path], dict[str, set[Path]], list[tuple[Path, str]]]:
    seen: set[Path] = set()
    external: dict[str, set[Path]] = {}
    missing: list[tuple[Path, str]] = []
    stack = list(entries)
    while stack:
        f = stack.pop()
        if f in seen:
            continue
        seen.add(f)
        if f.suffix == '.css':
            continue
        for spec, _ in imports(f):
            if spec.endswith('.css'):
                continue
            target = resolver.resolve(f, spec)
            if target is None:
                external.setdefault(spec, set()).add(f)
            elif not target.is_file():
                missing.append((f, spec))
            else:
                stack.append(target)
    return seen, external, missing


def exported_declarations(path: Path) -> set[str]:
    text = strip_comments(path.read_text(encoding='utf-8'))
    names = set(re.findall(r'export\s+(?:default\s+)?(?:async\s+)?(?:function|const|class|let)\s+([A-Za-z_$][\w$]*)', text))
    return names


def tree_sha256(base: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(p for p in base.rglob('*') if p.is_file()):
        rel = path.relative_to(base).as_posix()
        digest.update(rel.encode() + b'\0' + hashlib.sha256(path.read_bytes()).hexdigest().encode() + b'\n')
    return digest.hexdigest()


# ---------------------------------------------------------------- phase 1 ----------
def phase1(labouffe: Path) -> None:
    pkg = labouffe / PACKAGE_DIR
    src = labouffe / 'src'
    check('package directory exists', (pkg / 'src/index.ts').is_file(), pkg)
    if failures:
        return
    meta = json.loads((pkg / 'package.json').read_text())
    check('package name and version', meta.get('name') == PACKAGE and re.fullmatch(r'\d+\.\d+\.\d+', meta.get('version', '')) is not None,
          (meta.get('name'), meta.get('version')))
    check('package exports js, css and theme', {'.', './labouffe-ui.css', './theme.css'} <= set(meta.get('exports', {})),
          sorted(meta.get('exports', {})))
    check('runtime libraries are peers, not bundled dependencies', not meta.get('dependencies') and
          {'react', 'react-dom', 'motion', 'lucide-react'} <= set(meta.get('peerDependencies', {})), meta.get('peerDependencies'))

    pkg_resolver = Resolver(pkg, {})
    files, external, missing = closure(pkg_resolver, [pkg / 'src/index.ts'])
    check('package closure resolves', not missing, missing)
    outside = sorted(str(f) for f in files if pkg / 'src' not in f.parents)
    check('package closure stays inside the package', not outside, outside)
    check('package imports only react, react-dom, motion and lucide-react', set(external) <= EXTERNAL_ALLOW,
          sorted(set(external) - EXTERNAL_ALLOW))
    every_pkg_source = sources(pkg / 'src')
    protocol_hits = sorted({str(p.relative_to(labouffe)) for p in every_pkg_source
                            for spec, _ in imports(p) if any(word in spec for word in PROTOCOL)})
    check('no package file (tests included) imports a protocol module', not protocol_hits, protocol_hits)

    # labouffe: every import resolves (moved files leave no dangling path), and nothing redeclares the package.
    aliases = {'@labouffe/ui': f'{PACKAGE_DIR}/src/index.ts', '@/': 'src/', '@shared/': 'src/shared/',
               '@features/': 'src/features/', '@apps/': 'src/apps/'}
    app = Resolver(labouffe, aliases)
    dangling = []
    for f in sources(src):
        for spec, _ in imports(f):
            target = app.resolve(f, spec)
            if target is not None and not target.is_file() and not spec.endswith('.css'):
                dangling.append(f'{f.relative_to(labouffe)} -> {spec}')
    check('every labouffe import resolves', not dangling, dangling[:20])
    duplicates = sorted(f'{f.relative_to(labouffe)}:{name}' for f in sources(src) if '.test.' not in f.name
                        for name in exported_declarations(f) & set(OWNED))
    check('labouffe src declares none of the package-owned components', not duplicates, duplicates)
    copy_outside = sorted({f'{f.relative_to(labouffe)}:{c}' for f in sources(src) if '.test.' not in f.name
                           for c in LOGIN_COPY if c in strip_comments(f.read_text(encoding='utf-8'))})
    check('sign-in copy is rendered only by the package', not copy_outside, copy_outside)
    deep = sorted(f'{f.relative_to(labouffe)} -> {spec}' for f in sources(src) for spec, _ in imports(f)
                  if spec.startswith(PACKAGE + '/') or 'packages/labouffe-ui' in spec)
    check('labouffe imports the package only through its entry', not deep, deep)
    login = (src / 'features/identity/components/LoginScreen.tsx').read_text()
    check('LoginScreen renders the package OtpSignIn', re.search(r"import\s*\{[^}]*\bOtpSignIn\b[^}]*\}\s*from\s*'@labouffe/ui'", login) is not None
          and '<OtpSignIn' in login)
    index_css = strip_comments((src / 'index.css').read_text())
    theme_css = (pkg / 'src/theme.css').read_text()
    token_names = set(re.findall(r'(--[\w-]+)\s*:', theme_css))
    redeclared = sorted(t for t in token_names if re.search(re.escape(t) + r'\s*:', index_css))
    check('design tokens are declared only in the package theme', token_names and not redeclared, redeclared[:10])
    check('index.css imports the package theme and scans its source',
          'packages/labouffe-ui/src/theme.css' in index_css and '@source "../packages/labouffe-ui/src' in index_css)
    for config in ('tsconfig.json', 'vite.config.ts', 'vitest.config.ts'):
        check(f'{config} aliases {PACKAGE} to the package source', 'packages/labouffe-ui/src' in (labouffe / config).read_text())


# ---------------------------------------------------------------- phase 2 ----------
PIN = ROOT / 'apps/web/labouffe-ui.pin.json'
INSTALL = ROOT / 'apps/web/.labouffe-ui'


def workflow_jobs(path) -> dict:
    """{job: its run commands, in step order}. PyYAML is not installed; Ruby's Psych is."""
    out = subprocess.run(['ruby', '-ryaml', '-rjson', '-e', 'puts JSON.dump(YAML.load_file(ARGV[0]))', str(path)],
                         capture_output=True, text=True, check=True).stdout
    return {name: [step.get('run', '') for step in job['steps']] for name, job in json.loads(out)['jobs'].items()}


def builds_before_install(script) -> bool:
    built = script.find('scripts/dev/labouffe_ui.py build')
    return 0 <= built < script.index('npm --prefix apps/web ci')


def phase2() -> None:
    check('pin file exists', PIN.is_file(), PIN)
    if failures:
        return
    pin = json.loads(PIN.read_text())
    check('pin names the repository, package directory, version and digest',
          pin.get('repository') == 'parthu-reddy/FoodDeliveryAppUI' and pin.get('package_dir') == PACKAGE_DIR
          and re.fullmatch(r'[0-9a-f]{40}', pin.get('commit', '')) is not None
          and re.fullmatch(r'\d+\.\d+\.\d+', pin.get('version', '')) is not None
          and re.fullmatch(r'[0-9a-f]{64}', pin.get('tree_sha256', '')) is not None, pin)
    web = json.loads((ROOT / 'apps/web/package.json').read_text())
    check('apps/web depends on the built package directory', web.get('dependencies', {}).get(PACKAGE) == 'file:.labouffe-ui',
          web.get('dependencies', {}).get(PACKAGE))
    lock = json.loads((ROOT / 'apps/web/package-lock.json').read_text())
    entry = lock.get('packages', {}).get('node_modules/' + PACKAGE, {})
    check('lockfile installs the package by copy, at the pinned version',
          entry.get('resolved') == 'file:.labouffe-ui' and entry.get('version') == pin.get('version') and not entry.get('link'), entry)
    npmrc = (ROOT / 'apps/web/.npmrc').read_text() if (ROOT / 'apps/web/.npmrc').is_file() else ''
    check('apps/web/.npmrc copies file dependencies', re.search(r'(?m)^install-links\s*=\s*true\s*$', npmrc) is not None)
    ignored = (ROOT / '.gitignore').read_text()
    check('the built package directory is gitignored', '/apps/web/.labouffe-ui/' in ignored.splitlines())
    check('the built package matches the pinned tree digest', INSTALL.is_file() is False and INSTALL.is_dir()
          and tree_sha256(INSTALL) == pin.get('tree_sha256'), tree_sha256(INSTALL) if INSTALL.is_dir() else 'absent')
    installed = ROOT / 'apps/web/node_modules' / PACKAGE
    if installed.is_dir():
        meta = json.loads((installed / 'package.json').read_text())
        check('node_modules holds a copy of the pinned build, not a link', not installed.is_symlink()
              and meta.get('version') == pin['version'] and meta.get('labouffeUiCommit') == pin['commit'],
              (installed.is_symlink(), meta.get('version'), meta.get('labouffeUiCommit')))
    else:
        check('node_modules holds the package', False, 'run npm --prefix apps/web ci')
    jobs = workflow_jobs(ROOT / '.github/workflows/foundation.yml')
    installing = {name: runs for name, runs in jobs.items() if any('npm --prefix apps/web ci' in run for run in runs)}
    unbuilt = sorted(name for name, runs in installing.items() if not builds_before_install('\n'.join(runs)))
    check('foundation CI builds the pinned package before npm ci in every job that runs it', bool(installing) and not unbuilt,
          unbuilt or 'no job runs npm ci for apps/web')


# ---------------------------------------------------------------- phase 3 ----------
def css_classes(css: str) -> set[str]:
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    selectors = ' '.join(re.findall(r'([^{}]+)\{', css))
    return {c.replace('\\', '') for c in re.findall(r'\.((?:\\.|[\w-])+)', selectors)}


def phase3() -> None:
    web = ROOT / 'apps/web/src'
    maps_sources = sources(web)
    protocol = sorted(f'{f.relative_to(ROOT)} -> {spec}' for f in maps_sources for spec, _ in imports(f)
                      if any(word in spec for word in PROTOCOL))
    check('Maps imports no labouffe protocol module', not protocol, protocol)
    deep = sorted(f'{f.relative_to(ROOT)} -> {spec}' for f in maps_sources for spec, _ in imports(f)
                  if spec.startswith(PACKAGE + '/') and spec not in (PACKAGE + '/labouffe-ui.css', PACKAGE + '/services', PACKAGE + '/services.css'))
    check('Maps imports the package only through its entries and stylesheet', not deep, deep)
    users = sorted(str(f.relative_to(ROOT)) for f in maps_sources for spec, _ in imports(f) if spec == PACKAGE)
    # One code for both sites, typed at labouffe.in only. Maps leads there and asks the app who it is.
    sheet = sorted(str(f.relative_to(ROOT)) for f in maps_sources if re.search(r'\b(?:SignInSheet|OtpSignIn|AuthForm)\b', strip_comments(f.read_text())))
    check('Maps shows no sign-in form, also not that of the package', not sheet, sheet)
    leads = [f for f in maps_sources if "'https://labouffe.in'" in f.read_text() and "'/login?for=maps'" in f.read_text()]
    check('Maps leads to the sign-in page of the app, from one place', [f.name for f in leads] == ['quiet-sign-in.ts'], [f.name for f in leads])
    duplicates = sorted(f'{f.relative_to(ROOT)}:{name}' for f in maps_sources if '.test.' not in f.name
                        for name in exported_declarations(f) & set(OWNED))
    check('Maps declares none of the package-owned components', not duplicates, duplicates)
    hand_rolled = sorted(str(f.relative_to(ROOT)) for f in maps_sources
                         if re.search(r'autoComplete=["\'](?:one-time-code|tel-national)', f.read_text()))
    check('no Maps source renders its own phone or code field', not hand_rolled, hand_rolled)
    # A label is a whole string literal or JSX text; the same words inside a longer sentence (a server error the
    # controller relays) are not a sign-in form.
    copy = sorted({f'{f.relative_to(ROOT)}:{c}' for f in maps_sources for c in LOGIN_COPY + ('Session to sign out', 'Request a new code')
                   if re.search(r'([\'"`>])\s*' + re.escape(c) + r'\s*([\'"`<])', strip_comments(f.read_text()))})
    check('Maps carries no sign-in copy of its own', not copy, copy)
    installed = ROOT / 'apps/web/node_modules' / PACKAGE
    package_css = (installed / 'dist/labouffe-ui.css').read_text() if installed.is_dir() else ''
    check('the package stylesheet is installed', bool(package_css))
    maps_css = {p: p.read_text() for p in web.rglob('*.css')}
    maps_class_names: set[str] = set()
    for f in maps_sources:
        for m in re.finditer(r'className=(?:"([^"]*)"|\{`([^`]*)`\}|\{\'([^\']*)\'\})', f.read_text()):
            maps_class_names |= set(re.sub(r'\$\{[^}]*\}', ' ', next(g for g in m.groups() if g is not None)).split())
    for css in maps_css.values():
        maps_class_names |= css_classes(css)
    collisions = sorted(css_classes(package_css) & maps_class_names)
    check('no package CSS class collides with a Maps class', not collisions, collisions)
    maps_vars = {v for css in maps_css.values() for v in re.findall(r'(--[\w-]+)\s*:', css)}
    package_vars = set(re.findall(r'(--[\w-]+)\s*:', package_css))
    maps_frames = {k for css in maps_css.values() for k in re.findall(r'@keyframes\s+([\w-]+)', css)}
    package_frames = set(re.findall(r'@keyframes\s+([\w-]+)', package_css))
    check('no package @keyframes name collides with a Maps one', not (maps_frames & package_frames), sorted(maps_frames & package_frames))
    check('no package custom property collides with a Maps one', not (maps_vars & package_vars), sorted(maps_vars & package_vars))
    check('the package preflight is scoped to its own subtree', '@scope ([data-lb-ui])' in package_css
          and not re.search(r'(?m)^\s*(?:\*|html|body|button|h[1-6]|p)\s*[,{]', package_css.split('@scope ([data-lb-ui])')[0]))
    style = re.sub(r'/\*.*?\*/', '', (web / 'shell/panels.css').read_text(), flags=re.S)
    unscoped = []
    for block in re.findall(r'([^{}]+)\{', style):
        if block.strip().startswith('@'):
            continue  # an at-rule prelude (@media(...), @keyframes x), not a selector
        for selector in block.split(','):
            selector = selector.strip()
            if not selector or selector.startswith(('.', ':where(.app)', '#', '[')) or selector in (':root', '*', 'body', 'html'):
                continue
            if re.match(r'^(?:from|to|\d+%)$', selector) or selector.startswith('@'):
                continue
            unscoped.append(selector)
    check('Maps element rules are scoped under :where(.app)', not unscoped, unscoped)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('phase', choices=('phase1', 'phase2', 'phase3'))
    parser.add_argument('--labouffe', type=Path, help='FoodDeliveryAppUI checkout (phase1)')
    args = parser.parse_args()
    if args.phase == 'phase1':
        if not args.labouffe:
            parser.error('phase1 needs --labouffe')
        phase1(args.labouffe.resolve())
    elif args.phase == 'phase2':
        phase2()
    else:
        phase3()
    print(json.dumps({'phase': args.phase, 'passed': not failures, 'failures': failures}))
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
