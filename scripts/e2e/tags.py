#!/usr/bin/env python3
"""Which browser tests a change needs: feature tags for every spec under tests/e2e.

    python3 scripts/e2e/tags.py --changed [BASE]     tests affected by the files changed since BASE (default main)
    python3 scripts/e2e/tags.py --tag postal         tests that use a feature

It prints the tests and the command that runs each suite; it starts nothing. The real-account journeys (tests/e2e/maps-live) keep their
tags in review_stack.py, which chooses with the same rules. tests/foundation/test_tags.py refuses a browser test without tags.
"""
import argparse
import re
import shlex
import subprocess
import sys
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
E2E = ROOT/'tests/e2e'
LIVE = 'maps-live'
WORKFLOWS, COMPATIBILITY = 'workflows/flows', 'compatibility/client'
# spec -> the features it exercises. The two long suites are tagged test by test: beginning of the title -> features.
SPECS = {
    'accounting/tiles': {'map'},
    'areapublication/publication': {'areas'},
    'areas/studio': {'areas', 'routes'},
    'assets/assets': {'map'},
    'city-preview/bengaluru': {'map'},
    COMPATIBILITY: {
        'keyboard public selection PIN route': {'map', 'search', 'postal', 'routes', 'areas'},
        'high DPR viewport orientation': {'map', 'routes', 'areas'},
        'location ': {'location', 'links'},
        'permission revocation removes a location': {'location'},
        'real graphics context loss': {'map', 'routes', 'areas'},
        'unsupported graphics leaves': {'map', 'search', 'areas'},
        'reduced motion forced colours': {'map', 'areas', 'location'},
        'slow network keeps': {'search', 'postal', 'routes', 'areas'},
        'dropped and stalled requests': {'search', 'postal', 'routes', 'areas'},
        'controls, status regions': {'map', 'search', 'postal', 'routes', 'areas'},
        'text meets contrast': {'map'},
        'Devanagari and Kannada': {'map'},
    },
    'directions/routes': {'routes', 'metadata'},
    'foundation/foundation': {'map', 'session', 'location'},
    'identity/login': {'session'},
    'independent/client': {'map'},
    'mapexperience/workspace': {'map', 'links', 'location', 'search'},
    'mapexperience/shell': {'map', 'search', 'postal', 'routes', 'areas', 'session', 'location', 'links'},
    'maps-session/lifecycle': {'session'},
    'metadata/metadata': {'metadata', 'areas'},
    'navigate/accessible': {'routes', 'location'},
    'navigate/trip': {'routes', 'location'},
    'postalexplorer/explorer': {'postal', 'search'},
    'private-projections/projections': {'areas', 'routes', 'roads', 'metadata', 'session', 'search'},
    'privateareas/overlays': {'map', 'areas', 'links', 'session'},
    'regional/country-workspace': {'map', 'search', 'postal', 'routes', 'links'},
    'regional/functional': {'map', 'search', 'postal', 'routes'},
    'regional/location': {'location', 'links', 'search'},
    'releasepool/pinning': {'release'},
    'releasepool/workspace': {'release', 'search', 'routes'},
    'releasepool/workspace-live': {'release', 'search', 'postal', 'routes'},
    'roads/selection': {'roads', 'metadata', 'links'},
    'savedareas/acceptance': {'areas'},
    'savedareas/saved': {'areas'},
    'search/search': {'search', 'routes', 'links', 'location'},
    'session-recovery/recovery': {'session'},
    'specs/editor': {'areas'},
    'specs/map': {'map'},
    'staging/place': {'search', 'map'},
    'staging/route': {'routes'},
    'terrain/terrain': {'terrain', 'links'},
    'voiceover/fixture': {'map', 'search', 'postal', 'routes', 'areas'},
    'voiceover/journeys': {
        'page-load: ': {'map'},
        'search: ': {'search', 'postal'},
        'directions: ': {'routes'},
        'area-studio: ': {'areas'},
    },
    'work-dashboard/dashboard': {'dashboard'},
    'work-dashboard/freshness': {'dashboard'},
    'workflows/browser-profile': {'cold warm viewports and neighbour': {'map', 'search', 'postal', 'routes', 'areas'}},
    WORKFLOWS: {
        'long session retains saved route': {'map', 'routes', 'areas', 'session'},
        'public selection filters and release pins': {'map', 'search', 'routes', 'links'},
        'PIN boundary and corner filter': {'postal', 'search', 'links'},
        'selected public tile is refetched': {'map', 'links'},
        'private saved path uses': {'routes', 'links', 'metadata'},
        'denied and late private path loads': {'routes'},
        'hostile oversized duplicate and stale public links': {'links', 'search'},
        'saved area restoration rechecks': {'areas', 'links', 'session'},
        'restored search ': {'search', 'links'},
    },
    'workflows/route-selection': {'repeated saved route selection': {'routes', 'session'}},
}
METADATA_PROBE = 'scripts/implementation/probe_metadata_browser.py'
# suite -> the command that prepares and runs it alone. A suite not listed needs inputs of its own: docs/testing/AUTOMATION.md.
RUN = {
    'areas': 'scripts/areaeditor/probe.py', 'areapublication': 'scripts/arearevisions/probe.py --browser', 'assets': 'scripts/mapassets/probe.py',
    'compatibility': METADATA_PROBE+' --compatibility', 'foundation': 'scripts/e2e/foundation.py', 'identity': 'scripts/e2e/identity.py',
    'independent': 'scripts/independentmaps/probe.py', 'mapexperience': 'scripts/mapexperience/probe.py', 'maps-session': 'scripts/e2e/maps_session.py',
    'metadata': METADATA_PROBE, 'navigate': 'scripts/e2e/navigate.py', 'postalexplorer': 'scripts/postalexplorer/probe.py', 'private-projections': 'scripts/e2e/private_projections.py',
    'privateareas': 'scripts/areasaved/probe.py --private-overlays', 'roads': 'scripts/implementation/probe_roads.py --browser',
    'savedareas': 'scripts/areasaved/probe.py', 'session-recovery': 'scripts/e2e/session_recovery.py', 'specs': 'scripts/e2e/run.py',
    'terrain': 'scripts/mapexperience/probe.py --terrain', 'voiceover': 'scripts/compatibility/voiceover.py check',
    'workflows': METADATA_PROBE+' --workflows',
}
# `check` is silent and takes no selection. The spoken journeys take over the Mac, so their command is never suggested here.
SPOKEN = 'voiceover'
# Product files that belong to one feature. Anything else that could reach a browser is shared, and shared means every test.
OWNED = [(re.compile(pattern), tag) for pattern, tag in (
    (r'apps/web/src/areas/|internal/(areas|privateareas)/|apps/web/src/map/(PrivateAreas|SaveSelection|private-areas)\.', 'areas'),
    (r'internal/(postal|postalgraph|postalgeometry|postaldirectory)/|apps/web/src/(map/postal|search/(PinLevel|PostalAtPoint|pin))\.', 'postal'),
    (r'internal/(discovery|searchindex|placeindex)/|apps/web/src/(search/|map/(CanonicalFeature|discovery)\.)', 'search'),
    (r'internal/savedroutes/|apps/web/src/(directions/|navigate/|map/(directions|saved-route)\.)', 'routes'),
    (r'internal/(roads|roadnative)/|apps/web/src/roads/', 'roads'),
    (r'internal/relations/|apps/web/src/map/(RelationsPanel|relations)\.', 'relations'),
    # The rail and its panels; each tool's own files are tagged by what they are.
    (r'apps/web/src/studio/', 'areas'), (r'apps/web/src/studio/', 'roads'),
    (r'internal/terrain/|apps/web/src/map/(TerrainControl|terrain)\.', 'terrain'),
    (r'internal/metadata/|apps/web/src/metadata/', 'metadata'),
    (r'apps/web/src/(quiet-sign-in|auth-lifecycle|Account)\.', 'session'),
    # An account's own places: shown, cleared and hidden with its session.
    (r'internal/savedplaces/|apps/web/src/places/', 'session'),
)]
UNRELATED = re.compile(r'(docs|execution|phased-plan|evidence|\.agents|\.claude)/|(.*/)?[^/]+\.md$|tests/(?!e2e/|fixtures/)|scripts/e2e/(tags|videos)\.py$|.*_test\.go$|.*\.test\.tsx?$')


def feature_tags(path):
    return {tag for pattern, tag in OWNED if pattern.match(path)}


@cache
def imports():
    """Every TypeScript file under tests/e2e -> the files there it imports."""
    found = {}
    for path in sorted(E2E.rglob('*.ts')):
        if 'node_modules' not in path.parts:
            found[path] = {(path.parent/name).with_suffix('.ts').resolve() for name in re.findall(r'''(?:from|import)\s*\(?\s*['"](\.[^'"]+)['"]''', path.read_text())}
    return found


@cache
def runner_suites(path):
    """Suites whose command is this script, or whose script starts it, directly or through another suite's script."""
    scripts = {command.split()[0] for command in RUN.values()}
    reached, before = {path} & scripts, None
    while before != reached:
        before, reached = reached, reached | {script for script in scripts if any(f"'{used}'" in (ROOT/script).read_text() for used in reached)}
    return {suite for suite, command in RUN.items() if command.split()[0] in reached}


def specs_of(path):
    """Specs that a file under tests/e2e can change, or None when that is unknown."""
    full = (ROOT/path).resolve()
    folder = re.search(r"testDir:\s*'\./([\w-]+)'", full.read_text()) if path.endswith('.config.ts') and full.is_file() else None
    data = full.parent if full.suffix != '.ts' and full.parent != E2E else None  # read by its own suite only
    if folder or data:
        reached = set((data or E2E/folder[1]).glob('*.spec.ts'))
    else:
        reached, before = {full}, None
        while before != reached:
            before, reached = reached, reached | {user for user, used in imports().items() if used & reached}
    if any(user.name.endswith('.config.ts') for user in reached-{full}):
        return None  # several suites' set-up
    specs = {str(spec.relative_to(E2E)).removesuffix('.spec.ts') for spec in reached if spec.name.endswith('.spec.ts')}
    return specs or None


def tests():
    """(spec, beginning of the title or None for the whole spec) -> features."""
    return {(spec, title): has for spec, tags in SPECS.items() for title, has in (tags.items() if isinstance(tags, dict) else [(None, tags)])}


def affected(paths):
    """Tests a set of changed files can affect, and the reason when that is all of them."""
    chosen = set()
    for path in paths:
        if UNRELATED.match(path):
            continue
        specs, tags = specs_of(path) if path.startswith('tests/e2e/') else None, feature_tags(path)
        suites = runner_suites(path)
        if path == 'scripts/e2e/review_stack.py':
            continue  # runs only the real-account journeys, and chooses them itself
        if suites:
            chosen |= {test for test in tests() if test[0].split('/')[0] in suites}
        elif specs:
            chosen |= {test for test in tests() if test[0] in specs}
        elif tags:
            chosen |= {test for test, has in tests().items() if has & tags}
        else:
            return list(tests()), path
    return [test for test in tests() if test in chosen], None


def changed_files(base):
    names = lambda *args: subprocess.run(['git', *args, '-z'], cwd=ROOT, check=True, capture_output=True, text=True).stdout.split('\0')
    return sorted(set(filter(None, names('diff', '--name-only', '--no-renames', '--merge-base', base)+names('ls-files', '--others', '--exclude-standard'))))


def commands(chosen):
    """One command per suite, narrowed to the chosen tests where only some of a suite's tests are needed; None when it needs its own inputs."""
    result = {}
    for suite in dict.fromkeys(spec.split('/')[0] for spec, _ in chosen):
        wanted, whole = ([test for test in group if test[0].split('/')[0] == suite] for group in (chosen, list(tests())))
        command = ['python3', *RUN[suite].split()] if suite in RUN else None
        if command and suite != SPOKEN and wanted != whole and all(title for _, title in wanted):
            command += ['--grep', '|'.join(re.sub(r'([.*+?^${}()|\[\]\\/])', r'\\\1', title) for _, title in wanted)]
        result[suite] = shlex.join(command) if command else None
    return result


def main(argv=None):
    features = sorted(set().union(*tests().values()))
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument('--tag', action='append', choices=features)
    choice.add_argument('--changed', nargs='?', const='main', metavar='BASE')
    args = parser.parse_args(argv)
    chosen, shared = affected(changed_files(args.changed)) if args.changed else ([test for test, has in tests().items() if has & set(args.tag)], None)
    print(f'{len(chosen)} of {len(tests())} tagged entries'+(f': all, because {shared} is shared' if shared else ''))
    for suite, command in commands(chosen).items():
        print(f'\n{suite}')
        for spec, title in chosen:
            if spec.split('/')[0] == suite:
                print(f'  {spec}: {title.strip()+" ..." if title else "every test"}')
        print('  '+(command or 'needs inputs of its own, see docs/testing/AUTOMATION.md'))
        if suite == SPOKEN:
            print('  (silent check only; the spoken journeys run only at a time the user has agreed)')
    print('\nReal-account journeys: python3 scripts/e2e/review_stack.py run '+shlex.join(['--changed', args.changed] if args.changed else [part for tag in args.tag for part in ('--tag', tag)]))


if __name__ == '__main__':
    sys.exit(main())
