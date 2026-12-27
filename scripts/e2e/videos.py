#!/usr/bin/env python3
"""Film the P15-T025 browser suites and build one offline page to watch them.

  record  run each suite with video on (tests/e2e/recording.ts) and copy the videos to --out; continues where it stopped
  index   check that every video plays and write index.html

The runs are the ordinary runs with their ordinary assertions. A cell is one suite, base path and browser profile; one that
already ran is not repeated unless named with --again, and then both attempts stay. Videos go to the git-ignored evidence
folder of the main checkout, so they outlive a worktree. The real-account suite is filmed only on an owned review stack.
"""
import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROFILES = ('chromium-desktop', 'firefox-desktop', 'webkit-desktop', 'chromium-android-emulated', 'webkit-ios-emulated')
FIXTURES = {'compatibility': (['scripts/compatibility/probe.py'], 'evidence/P12/compatibility-browser'),
            'workflows': (['scripts/implementation/probe_metadata_browser.py', '--workflows'], 'evidence/P12/workflow-browser'),
            'independent': (['scripts/independentmaps/probe.py'], 'evidence/P06/independent-runs')}
SUITES = {'compatibility': 'Compatibility: keyboard, touch, location, slow network, contrast and scripts',
          'workflows': 'Workflows: links, reloads, saved paths and long sessions',
          'independent': 'Independent client: a separate site using the public map',
          'maps-live': 'Real accounts: private data, access and sign-in on the local stack'}
LEAST_FREE = 15*2**30
# Start of the test title -> what a viewer should look for.
LOOK = {
    'compatibility': {
        'keyboard public selection': 'Only the keyboard is used: focus should always be visible, and return to the right place when a panel closes.',
        'high DPR viewport': 'Resize and rotate by touch: the selection and the unsaved drawing should stay, with nothing cut off.',
        'location stale': 'An old location fix is refused in plain words, and the map stays usable.',
        'location future': 'A location fix dated in the future is refused in plain words, and the map stays usable.',
        'location inaccurate': 'A very rough location fix is refused in plain words, and the map stays usable.',
        'location invalid': 'An impossible location is refused in plain words, and the map stays usable.',
        'location clear': 'After Clear, a late location must not come back; an accepted one shows how uncertain it is.',
        'permission revocation': 'When location permission is taken away, the marker disappears and does not return.',
        'real graphics context loss': 'The map drawing is lost and restored: the route and the drawn area should still be there.',
        'unsupported graphics': 'With no map drawing available, search, import and save should still work as text.',
        'reduced motion': 'Forced colours and large text: labels, focus outlines and buttons should stay readable.',
        'slow network': 'Everything arrives late: look for clear waiting messages and no broken or half-filled panels.',
        'dropped and stalled': 'Requests fail on purpose: errors should be in plain words, and retry should recover.',
        'controls, status regions': 'Panels open one by one while names are checked: look for buttons or fields without a clear label.',
        'text meets contrast': 'Both themes: look for text that is hard to read against its background.',
        'Devanagari and Kannada': 'Hindi and Kannada words: look for boxes, missing marks or badly joined letters.'},
    'workflows': {
        'cold warm viewports': 'The same journeys repeat on a slowed connection: look at how soon the map becomes usable.',
        'long session': 'Many repeated style changes: the saved route and the draft should never disappear.',
        'public selection filters': 'A shared link opened in a second window should show the same place, filters and style.',
        'PIN boundary': 'The PIN area and its corner filter should stay after a style change and after opening the link.',
        'selected public tile': 'The selected place should return after a style change and after opening its link.',
        'private saved path': 'The private path stays after a style change and reload, and never appears in the shared link.',
        'denied and late': 'When access is refused, the private path must vanish and must not flash back.',
        'hostile oversized': 'Broken links are opened on purpose: each should show a plain message and a usable map.',
        'saved area restoration': 'Reload restores the saved area without overwriting a new drawing.',
        'restored search missing': 'The remembered search result is gone: it should clear quietly, and a new search should work.',
        'restored search changed': 'The remembered search result has changed: it should clear quietly, and a new search should work.',
        'restored search malformed': 'The remembered search result is damaged: it should clear quietly, and a new search should work.',
        'repeated saved route': 'Switching between saved routes: only the current one should be drawn.'},
    'independent': {
        'independent complete': 'Streets and dark styles and the public filters should change the map as named.',
        'UI zoom zero': 'Zooming from the whole world to street level: look for blank or misplaced map.',
        'empty viewport': 'An empty area and invalid coordinates: the page should explain itself and stay usable.',
        'dense source': 'A very dense map: look for gaps or missing outlines.',
        'bounded viewport stress': 'Fast repeated moves: the map should settle on the last place.',
        'missing style': 'The style is missing at first: a plain message, then Retry shows the map.',
        'unsupported WebGL': 'No map drawing available: guidance should appear, and coordinates can still be typed.',
        'native WebGL context': 'The map drawing is lost: Retry brings it back with the same view and form.',
        'decoded four-tile': 'Where four map squares meet: the road should be unbroken, with one label.',
        'dense sparse zoom': 'Busy and empty places at several zooms: look for blank or slow areas.'},
    'maps-live': {
        'original P12-T003': 'Layer choices and filters should stay through editing, saving and returning to the map.',
        'original P12-T004': 'Copied links open the same view; a private area must not appear to an account without access.',
        'original P06-T018': 'The owner sees the private area; the second account and public view must not.',
        'original P06-T027': 'Two accounts side by side: an edit or loss of access should show at once, only where allowed.',
        'original P12-T002': 'The chosen area, PIN, route or road should still be selected after style changes and reloads.',
        'real Java sign-in saves': 'Sign in, save an area, reload, sign out: private content must disappear in every tab.',
        'real native directions': 'A route and a road note are saved, reloaded and stay private.',
        'original P11-T007': 'A point on a shared border offers every allowed area; the other account sees fewer.',
        'original P07-T034': 'Asking about private neighbours must reveal nothing to the other account.',
        'original P15-T004': 'Requests from a foreign page and replays after sign-out must be refused.',
        'real sign-in and sign-out': 'Sign-out in one tab should sign out the other tab too.',
        'a signed-in visitor saves Home': 'Home is saved, found again in the search bar after a reload, used for directions, removed, and gone after sign-out.',
        'original P15-T016': 'The account service stops: private content hides with a plain message, then returns.'}}


def look_for(suite, title):
    found = [text for start, text in LOOK[suite].items() if title.startswith(start)]
    if len(found) != 1:
        raise SystemExit(f'say what to look for in LOOK: {suite}: {title}')
    return found[0]


def main_checkout():
    common = subprocess.run(['git', 'rev-parse', '--path-format=absolute', '--git-common-dir'], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()
    return Path(common).parent


def destination(text):
    """Only the ignored evidence folder: these files may show codes and must never reach a commit."""
    out = Path(text).resolve()
    allowed = main_checkout()/'evidence/P15/P15-T025/videos'
    if out.parent != allowed.resolve():
        raise SystemExit(f'videos go directly under {allowed}')
    if subprocess.run(['git', 'check-ignore', '-q', str(out/'x.webm')], cwd=main_checkout()).returncode:
        raise SystemExit('the video folder is not git-ignored')
    return out


def instant(text):
    return datetime.fromisoformat(text.replace('Z', '+00:00')).timestamp()


def born(path):
    """When a video file was created, which is when its window opened. Only macOS, where filming runs, gives this."""
    return path.stat().st_birthtime


def slug(title):
    return re.sub(r'\s+', ' ', re.sub(r'[^\w ,.-]', ' ', title.removeprefix('original '))).strip()[:140]


def collect(evidence, suite, folder):
    """Copy one run's videos under readable names; return one row for every planned test, filmed or not."""
    raw = evidence/'playwright.json'
    if not raw.is_file():
        return []
    rows, windows = [], []

    def walk(node):
        for spec in node.get('specs', []):
            for test in spec['tests']:
                rows.append((spec['title'], test))
        for child in node.get('suites', []):
            walk(child)
    walk(json.loads(raw.read_text()))
    others = sorted((evidence/'videos').glob('*.webm'), key=born)
    done = []
    for title, test in rows:
        ran = [result for result in test['results'] if result['status'] != 'skipped']
        row = {'title': title, 'look_for': look_for(suite, title), 'evidence': str(evidence.relative_to(ROOT)), 'videos': []}
        if not ran:
            done.append(row | {'result': 'not run', 'why_no_video': 'not run: the suite stops at its first failure'})
            continue
        result = ran[-1]
        begin = instant(result['startTime'])
        row |= {'result': 'passed' if test['status'] == 'expected' and result['status'] == 'passed' else 'failed', 'seconds': round(result['duration']/1000, 1)}
        if row['result'] == 'failed':
            row['error'] = re.sub(r'\x1b\[[0-9;]*m', '', (result.get('error') or {}).get('message', '')).strip()[:300]
        own = [Path(note['path']) for note in result['attachments'] if note['name'] == 'video' and note.get('path')]
        extra = [path for path in others if begin-1 <= born(path) <= begin+result['duration']/1000+1]
        others = [path for path in others if path not in extra]
        for number, source in enumerate(own+extra, 1):
            name = slug(title)+('' if number == 1 else f' - window {number}')+'.webm'
            folder.mkdir(parents=True, exist_ok=True)
            # A clone on the same disk: no second copy of the bytes.
            subprocess.run(['cp', '-c' if sys.platform == 'darwin' else '--reflink=auto', str(source), str(folder/name)], check=True)
            row['videos'].append({'file': name, 'bytes': source.stat().st_size})
        if not row['videos']:
            row['why_no_video'] = 'the test opened no browser window'
        done.append(row)
    if others:
        raise SystemExit(f'{len(others)} videos in {evidence} belong to no test')
    return done


def cells(args):
    for suite in args.suite or SUITES:
        for base in ['/'] if suite == 'maps-live' else args.base or ['/', '/maps-service/']:
            for profile in args.profile or PROFILES:
                yield suite, base, profile


def run_cell(suite, base, profile, archive, journeys=()):
    """Run one cell with video on; return the evidence folders it wrote."""
    env = dict(os.environ, MAPS_E2E_VIDEO='on')
    if suite == 'maps-live':
        before = set((ROOT/'evidence/P12/review-stack').glob('*-journeys/summary.json'))
        code = subprocess.run([sys.executable, 'scripts/e2e/review_stack.py', 'run', '--profile', profile, *(part for name in journeys for part in ('--journey', name))], cwd=ROOT, env=env, stdout=subprocess.DEVNULL).returncode
        written = set((ROOT/'evidence/P12/review-stack').glob('*-journeys/summary.json'))-before
        return code, [ROOT/row['evidence'] for path in written for row in json.loads(path.read_text())['rows'] if 'evidence' in row]
    command, folder = FIXTURES[suite]
    before = set((ROOT/folder).glob('*'))
    code = subprocess.run([sys.executable, *command, '--base', base, '--project', profile, '--archive-report', archive], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
    return code, sorted(set((ROOT/folder).glob('*'))-before)


def record(args):
    out = destination(args.out)
    out.mkdir(parents=True, exist_ok=True)
    book = out/'runs.json'
    runs = json.loads(book.read_text()) if book.is_file() else []
    good = True
    for suite, base, profile in cells(args):
        earlier = [run for run in runs if (run['suite'], run['base'], run['profile']) == (suite, base, profile)]
        if earlier and not args.again:
            continue
        if shutil.disk_usage(out).free < LEAST_FREE:
            raise SystemExit('less than 15 GB free; nothing more is recorded')
        stamp = datetime.now(timezone.utc).isoformat(timespec='seconds')
        code, evidence = run_cell(suite, base, profile, args.archive_report, args.journey or ())
        folder = Path(suite)/(base.strip('/') or 'root')/profile
        if earlier:
            folder /= f'attempt {len(earlier)+1}'
        tests = [row for path in evidence for row in collect(path, suite, out/folder)]
        runs.append({'suite': suite, 'base': base, 'profile': profile, 'attempt': len(earlier)+1, 'started_at_utc': stamp, 'exit_code': code, 'folder': str(folder), 'tests': tests})
        book.write_text(json.dumps(runs, indent=1)+'\n')
        passed = sum(row['result'] == 'passed' for row in tests)
        good &= bool(tests) and passed == len(tests) and code == 0
        print(f'{suite} {base} {profile}: {passed}/{len(tests)} passed, {sum(len(row["videos"]) for row in tests)} videos, exit {code}', flush=True)
    return good


def play(out, files):
    """Open every video in a browser and move through it. Returns {file: {seconds, width, height}}; any that will not play is an error."""
    env = dict(os.environ, PLAYWRIGHT_BROWSERS_PATH=os.environ.get('PLAYWRIGHT_BROWSERS_PATH', str(ROOT/'.tools/playwright-browsers')))
    result = subprocess.run(['node', str(ROOT/'tests/e2e/play-videos.mjs'), str(out)], input=json.dumps(files), cwd=ROOT/'tests/e2e', env=env, capture_output=True, text=True)
    if result.returncode:
        raise SystemExit('videos could not be checked: '+result.stderr.strip()[-600:])
    seen = json.loads(result.stdout)
    broken = [name for name in files if not seen.get(name, {}).get('seconds')]
    if broken:
        raise SystemExit('these videos do not play: '+', '.join(broken))
    return seen


def index(args):
    out = destination(args.out)
    runs = json.loads((out/'runs.json').read_text())
    files = [f'{run["folder"]}/{video["file"]}' for run in runs for row in run['tests'] for video in row['videos']]
    if sorted(files) != sorted(str(path.relative_to(out)) for path in out.rglob('*.webm')):
        raise SystemExit('the videos on disk are not the videos that were recorded')
    seen = play(out, files)
    for run in runs:
        for row in run['tests']:
            if not row['videos'] and not row.get('why_no_video'):
                raise SystemExit(f'no video and no reason: {row["title"]}')
            for video in row['videos']:
                video |= seen[f'{run["folder"]}/{video["file"]}']
    (out/'index.html').write_text(page(runs, out.name))
    count = {}
    for run in runs:
        count.setdefault(run['suite'], {}).setdefault(run['profile'], 0)
        count[run['suite']][run['profile']] += sum(len(row['videos']) for row in run['tests'])
    print(json.dumps({'index': str(out/'index.html'), 'videos': len(files), 'videos_by_suite_and_profile': count,
                      'without_video': [[run['suite'], run['base'], run['profile'], row['title'], row['why_no_video']] for run in runs for row in run['tests'] if not row['videos']],
                      'failed': [[run['suite'], run['base'], run['profile'], run['attempt'], row['title']] for run in runs for row in run['tests'] if row['result'] == 'failed'],
                      'bytes': sum(path.stat().st_size for path in out.rglob('*') if path.is_file())}, indent=1))
    return True


STYLE = '''body{font:16px/1.5 system-ui,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;color:#1c2430;background:#fff}
h1{font-size:1.6rem}h2{margin-top:2.5rem;font-size:1.25rem}summary{cursor:pointer;padding:.35rem 0}details details{margin-left:1.25rem}
.test{border-top:1px solid #d5dae1;padding:.6rem 0}.passed{color:#17683a}.failed,.not{color:#a3211b}b.r{display:inline-block;min-width:4.5rem}
.look{margin:.1rem 0 .3rem;color:#46505e}video{display:block;max-width:100%;max-height:80vh;margin:.5rem 0;background:#e6e9ed}
table{border-collapse:collapse}td,th{border:1px solid #d5dae1;padding:.3rem .6rem;text-align:left}pre{white-space:pre-wrap;background:#f3f5f7;padding:.6rem}
.bar{position:sticky;top:0;background:#fff;border-bottom:1px solid #d5dae1;padding:.6rem 0;z-index:1}'''
SCRIPT = '''const speed=document.getElementById('speed');
const apply=()=>document.querySelectorAll('video').forEach(v=>{v.defaultPlaybackRate=v.playbackRate=Number(speed.value);});
speed.addEventListener('change',apply);apply();
document.getElementById('bad').addEventListener('change',e=>{document.querySelectorAll('.test').forEach(t=>{t.hidden=e.target.checked&&t.dataset.result==='passed';});
 document.querySelectorAll('details.run').forEach(d=>{d.hidden=e.target.checked&&!d.querySelector('.test:not([hidden])');});});'''


def latest(runs):
    """The last attempt that ran each test; a repeat of some tests keeps the others' earlier result."""
    last = {}
    for run in runs:
        for row in run['tests']:
            if row['result'] != 'not run' or row['title'] not in last:
                last[row['title']] = row
    return list(last.values())


def page(runs, name):
    e = html.escape
    total = [row for run in runs for row in run['tests']]
    failed = sum(row['result'] == 'failed' for row in total)
    parts = [f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>P15-T025 test videos</title><style>{STYLE}</style>',
             f'<h1>P15-T025 test videos</h1><p>Run {e(name)}. {len(total)} test runs, {failed} failed; failed attempts stay on this page. Everything here ran on this Mac against local test data and throwaway accounts.</p>',
             '<p>Tests move fast, so videos start at half speed. Some videos sit still while a test checks things that are not visible. '
             'A test that uses a second account or a signed-out visitor has one video for each window; on the phone profiles the extra windows show the phone screen in the top left corner of a grey frame. Recording can slow a browser, so do not judge speed from these videos.</p>'
             '<p>These videos have no sound. They do not replace the screen-reader checklist, which a person still has to do.</p>']
    parts.append('<table><tr><th>Suite<th>Address<th>'+'<th>'.join(e(p) for p in PROFILES)+'</tr>')
    for suite in SUITES:
        for base in dict.fromkeys(run['base'] for run in runs if run['suite'] == suite):
            row = []
            for profile in PROFILES:
                tests = latest([run for run in runs if (run['suite'], run['base'], run['profile']) == (suite, base, profile)])
                row.append(f'{sum(t["result"] == "passed" for t in tests)} of {len(tests)} passed' if tests else 'not recorded')
            parts.append(f'<tr><td>{e(suite)}<td>{e(base)}<td>'+'<td>'.join(row)+'</tr>')
    parts.append('</table><p>The table counts the latest attempt of each test.</p><p class="bar"><label>Speed <select id="speed"><option value="0.25">quarter</option><option value="0.5" selected>half</option><option value="1">normal</option></select></label> '
                 '<label><input type="checkbox" id="bad"> Show only tests that did not pass</label></p>')
    for suite, label in SUITES.items():
        mine = [run for run in runs if run['suite'] == suite]
        if not mine:
            continue
        parts.append(f'<h2>{e(label)}</h2>')
        for run in mine:
            passed = sum(row['result'] == 'passed' for row in run['tests'])
            again = f', attempt {run["attempt"]}' if run['attempt'] > 1 else ''
            parts.append(f'<details class="run"><summary>{e(run["profile"])} at {e(run["base"])}{again}: {passed} of {len(run["tests"])} passed</summary>')
            for row in run['tests']:
                took = f' ({row["seconds"]:g} s)' if 'seconds' in row else ''
                parts.append(f'<div class="test" data-result="{e(row["result"])}"><b class="r {e(row["result"].split()[0])}">{e(row["result"])}</b> {e(row["title"].removeprefix("original "))}{took}<p class="look">Look for: {e(row["look_for"])}</p>')
                if row.get('error'):
                    parts.append(f'<pre>{e(row["error"])}</pre>')
                if not row['videos']:
                    parts.append(f'<p>No video: {e(row["why_no_video"])}.</p>')
                for number, video in enumerate(row['videos'], 1):
                    source = e(f'{run["folder"]}/{video["file"]}'.replace('%', '%25').replace('#', '%23').replace('?', '%3F'), quote=True)
                    which = f'window {number} of {len(row["videos"])}' if len(row['videos']) > 1 else 'video'
                    parts.append(f'<details><summary>Watch {which} ({video["seconds"]:.0f} s)</summary><video controls muted preload="none" src="{source}" width="{video["width"]}" height="{video["height"]}" style="height:auto"></video></details>')
                parts.append('</div>')
            parts.append('</details>')
    parts.append(f'<script>{SCRIPT}</script></html>\n')
    return '\n'.join(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=['record', 'index'])
    parser.add_argument('--out', required=True, help='<main checkout>/evidence/P15/P15-T025/videos/<run id>')
    parser.add_argument('--suite', action='append', choices=list(SUITES))
    parser.add_argument('--base', action='append', choices=['/', '/maps-service/'])
    parser.add_argument('--profile', action='append', choices=PROFILES)
    parser.add_argument('--again', action='store_true', help='run the chosen cells once more and keep the earlier attempt')
    parser.add_argument('--journey', action='append', help='real-account journeys to film, by their review_stack.py name; default all')
    parser.add_argument('--archive-report', help='absolute path of a current W01 build-a/report.json')
    args = parser.parse_args()
    if args.journey and set(args.suite or SUITES) != {'maps-live'}:
        parser.error('--journey is for --suite maps-live')
    if args.action == 'record' and not args.archive_report and set(args.suite or SUITES) != {'maps-live'}:
        parser.error('--archive-report is required for the fixture suites')
    return 0 if {'record': record, 'index': index}[args.action](args) else 1


if __name__ == '__main__':
    sys.exit(main())
