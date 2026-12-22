#!/usr/bin/env python3
"""P15-T025: four real VoiceOver journeys in the real Safari and Chrome on this Mac. They speak aloud and take the keyboard.

  check            the fixture and page text in headless engines; no VoiceOver, no sound
  run              the journeys; needs --user-agreed-to-this-time, because the Mac cannot be used meanwhile
  approve RUN      make the phrases of one finished run the approved wording, after the user has read them
  stop             turn VoiceOver off, if a run could not

A journey without approved wording ends as "awaiting approval" (exit 3), never as passed. NVDA is not tested.
"""
from pathlib import Path
import argparse, datetime, json, os, signal, subprocess, sys, tempfile, time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/dev'))
import owned_process
sys.path.insert(0, str(ROOT/'scripts/basemap'))
import archive_run

APPROVED = ROOT/'tests/e2e/voiceover/approved.json'
RUNS = ROOT/'evidence/P15/P15-T025/voiceover'
JOURNEYS = ['page-load', 'search', 'directions', 'area-studio']
BROWSERS = ['safari', 'chrome']


def running():
    return subprocess.run(['pgrep', '-x', 'VoiceOver'], capture_output=True).returncode == 0


def keys_allowed():
    """Whether macOS lets this program press keys. Asking shows no pop-up and changes nothing."""
    asked = subprocess.run(['osascript', '-l', 'JavaScript', '-e', 'ObjC.import("ApplicationServices"); String($.AXIsProcessTrusted())'], capture_output=True, text=True, timeout=15)
    return asked.stdout.strip() == 'true'


def stop():
    """Ask VoiceOver to quit, then end its process. True when it is off."""
    for command in (['osascript', '-e', 'tell application "VoiceOver" to quit'], ['pkill', '-TERM', '-x', 'VoiceOver'], ['pkill', '-KILL', '-x', 'VoiceOver']):
        if not running():
            return True
        try:
            subprocess.run(command, capture_output=True, timeout=10)
        except subprocess.TimeoutExpired:
            pass
        for _ in range(20):
            if not running():
                return True
            time.sleep(.25)
    return not running()


def archive():
    """The test map to serve. What is missing is found out here, not minutes later while the user keeps off the keys."""
    pins = json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']
    images = [pins['valhalla']['platforms']['linux/arm64'], pins['martin']['platforms']['linux/arm64'], json.loads((ROOT/'config/toolchain/stack-images.json').read_text())['postgis']]
    missing = [image for image in images if subprocess.run(['docker', 'image', 'inspect', image], capture_output=True).returncode]
    if missing:
        # `docker run` would download them, a gigabyte or more, without asking.
        raise SystemExit('Nothing was started: Docker is off, or these images must be pulled first: '+', '.join(missing))
    try:
        return archive_run.resolve()
    except ValueError as cause:
        raise SystemExit(f'Nothing was started: {cause}')


def summarize(folder, browsers=BROWSERS, journeys=JOURNEYS):
    """(status, rows) for one run. A journey that left no result is a failure, not a gap."""
    rows = []
    for browser in browsers:
        for name in journeys:
            path = folder/f'{browser}-{name}.json'
            row = json.loads(path.read_text()) if path.is_file() else dict(outcome='failed', failure='no result was written', phrases=[])
            rows.append(dict(row, key=f'{browser}/{name}'))
    outcomes = {row['outcome'] for row in rows}
    if not outcomes <= {'matches approval', 'awaiting approval'}:
        return 'failed', rows
    if set(journeys) != set(JOURNEYS):
        return 'short test', rows  # proves that the set-up works; it can be neither passed nor approved
    return ('awaiting approval' if 'awaiting approval' in outcomes else 'passed'), rows


def fixture(mode, projects, folder, journeys=JOURNEYS):
    """Run the compatibility fixture over plain HTTP with the VoiceOver specs. True when every one of them ended well."""
    # Under the user's folder: a VoiceOver run's Chrome profile and offline flag, removed with it.
    with tempfile.TemporaryDirectory(prefix='maps-voiceover-') as scratch:
        env = dict(os.environ, MAPS_VOICEOVER=mode, MAPS_VOICEOVER_OUT=str(folder), MAPS_VOICEOVER_OFFLINE_FLAG=scratch+'/offline')
        argv = [sys.executable, str(ROOT/'scripts/implementation/probe_metadata_browser.py'), '--voiceover', '--archive-report', str(archive())]
        for project in projects:
            argv += ['--project', project]
        if set(journeys) != set(JOURNEYS):
            argv += ['--grep', '|'.join(name+':' for name in journeys)]
        with (folder/'fixture.log').open('w') as log:
            return owned_process.run(argv, cwd=ROOT, env=env, timeout=2100, stdout=log, stderr=log, grace=90).returncode == 0


def run(browsers, journeys=JOURNEYS):
    if os.environ.get('CI'):
        raise SystemExit('VoiceOver journeys never run in CI.')
    if running():
        raise SystemExit('VoiceOver is already on. Nothing was started. Turn it off with Command-F5, then run this again.')
    if not keys_allowed():
        raise SystemExit('Nothing was started: macOS does not let the app that runs this command press keys. The user can allow it in System Settings, '
                         'Privacy & Security, Accessibility, and turn it off again afterwards.')
    archive()
    folder = RUNS/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    folder.mkdir(parents=True)
    owned_process.install_cancellation()
    ended, off = False, False
    try:
        ended = fixture('agreed', browsers, folder, journeys)
    finally:
        # A second Ctrl-C must not leave the Mac speaking.
        for item in (signal.SIGINT, signal.SIGTERM):
            signal.signal(item, signal.SIG_IGN)
        off = stop()
        status, rows = summarize(folder, browsers, journeys)
        if not off or not ended:
            status = 'failed'
        report = dict(status=status, voiceover_off=off, fixture_ended_well=ended, nvda='not tested', browsers=browsers, journeys=rows)
        (folder/'report.json').write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n')
        show(report, folder)
    return {'passed': 0, 'short test': 0, 'awaiting approval': 3}.get(status, 1)


def show(report, folder):
    for row in report['journeys']:
        print(f"\n{row['key']}: {row['outcome']}")
        for phrase in row['phrases']:
            print(f"  {phrase['step']}: \"{phrase['spoken']}\"")
        if row.get('failure'):
            print('  '+row['failure'][:600])
    print(f"\n{report['status']}. NVDA: not tested. Report: {folder/'report.json'}")
    if not report['voiceover_off']:
        print('VoiceOver is STILL ON. Turn it off with Command-F5.')
    if report['status'] == 'awaiting approval':
        print(f'After the user has read and accepted the phrases: python3 scripts/compatibility/voiceover.py approve {folder.name}')


def approve(name, runs=RUNS, approved=APPROVED):
    """Record a run's phrases as the wording to hold. Only a complete run that heard everything can be approved."""
    folder = runs/name
    report = json.loads((folder/'report.json').read_text())
    unheard = [row['key'] for row in report['journeys'] if not row['phrases'] or row['outcome'] not in ('awaiting approval', 'matches approval')]
    if unheard or report['status'] not in ('awaiting approval', 'passed'):
        raise SystemExit('Not approved: this run failed'+(' in '+', '.join(unheard) if unheard else '')+'.')
    wording = json.loads(approved.read_text())
    wording.update({row['key']: row['phrases'] for row in report['journeys']})
    approved.write_text(json.dumps(wording, indent=1, ensure_ascii=False, sort_keys=True)+'\n')
    return sorted(row['key'] for row in report['journeys'])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('check')
    start = commands.add_parser('run')
    start.add_argument('--user-agreed-to-this-time', action='store_true', required=True)
    start.add_argument('--browser', action='append', choices=BROWSERS)
    start.add_argument('--journey', action='append', choices=JOURNEYS, help='a short test of the set-up; its result can be neither passed nor approved')
    commands.add_parser('approve').add_argument('run')
    commands.add_parser('stop')
    args = parser.parse_args()
    if args.command == 'check':
        archive()
        folder = RUNS/(datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-check')
        folder.mkdir(parents=True)
        owned_process.install_cancellation()
        good = fixture('silent', [], folder)
        print(f"Fixture check {'passed' if good else 'FAILED'}; no speech was tested. Log: {folder/'fixture.log'}")
        return 0 if good else 1
    if args.command == 'run':
        return run(args.browser or BROWSERS, args.journey or JOURNEYS)
    if args.command == 'approve':
        print('Approved wording for '+', '.join(approve(args.run))+f'. Commit {APPROVED.relative_to(ROOT)}.')
        return 0
    off = stop()
    print('VoiceOver is off.' if off else 'VoiceOver is STILL ON. Turn it off with Command-F5.')
    return 0 if off else 1


if __name__ == '__main__':
    raise SystemExit(main())
