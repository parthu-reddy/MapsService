#!/usr/bin/env python3
"""Record the checks that a criterion reviewer (scripts/testing/review_*.py) passed on runs of the rebuilt page.

  python3 execution/maps-priority/ux-out-of-date/record_reviewed.py REVIEW [REVIEW ...] [--write]

REVIEW is the output folder of a reviewer. The reviewer has judged every raw file of the runs and lists each with its hash.
This script refuses a review that failed, or one whose tests, page, server code or reports changed since. It keeps the review
and the reports it read in Git. Without --write only the verdicts print.
"""
import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from record_signed_in import SECRET, readable  # noqa: E402
from rerun import LEDGER, ROOT, STATE, dump, sha  # noqa: E402

SCOPES = {
    'P12-T025': 'Touch pan, pinch, draw and edit, rotation and resize with a chosen route and an unsaved draft, high-density coordinates and label sizes, in the desktop and both emulated phone profiles.',
    'P14-T014': 'Cold and warm first views, long tasks and network time under the adopted slow profile (10/2 Mbps, 80 ms, four times slower processor), with the neighbour, route and edit journeys, at both addresses.',
    'P14-T016': 'Repeated style change, route choice, editor opening and closing, remounting and recovery from a lost graphics context, with counts of listeners, sources, layers, requests and memory, at both addresses.',
    'P15-T006': 'Injection, stored script, path traversal, compression and server-side request tests for every enabled input on the reviewed list; attachments and URL fetching stay off.',
}
LIMITS = ['Owned synthetic fixtures on one Mac, not real India data and not the live site. Emulated phones, not physical devices.']
KEPT = ('report.json', 'playwright.json')


def judge(folder, check, root=ROOT):
    """What is wrong with one check of a review; empty when it holds."""
    report, proof = json.loads((folder/'report.json').read_text()), json.loads((folder/f'{check}.json').read_text())
    wrong = []
    if report['status'] != 'passed' or report['errors'] or check not in report['scenario_ids']:
        wrong.append('the review did not pass')
    if proof['status'] != 'passed' or proof['errors'] or proof['scenario_id'] != check:
        wrong.append('the proof did not pass')
    for name, digest in [*proof['inputs_sha256'].items(), *((a['path'], a['sha256']) for a in proof['artifacts'])]:
        if not (root/name).is_file() or sha(root/name) != digest:
            wrong.append(f'changed since: {name}')
    return wrong


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('reviews', nargs='+', type=Path)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    ledger, state = json.loads((ROOT/LEDGER).read_text()), json.loads((ROOT/STATE).read_text())
    rows, now = {r['scenario_id']: r for r in ledger['rows']}, datetime.now(timezone.utc).isoformat()
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    recorded, refused = [], {}
    for review in (r.resolve() for r in args.reviews):
        report = json.loads((review/'report.json').read_text())
        for check in report.get('scenario_ids') or [None]:
            if check is None:
                refused[str(review.relative_to(ROOT))] = report['errors']
                continue
            row, wrong = rows[check], judge(review, check)
            if wrong or row['status'] != 'out_of_date':
                refused[check] = wrong or [f"its status is {row['status']}"]
                continue
            recorded.append(check)
            if not args.write:
                continue
            proof, folder = json.loads((review/f'{check}.json').read_text()), f"evidence/{check.split('-')[0]}/{check}/rebuilt-page"
            artifacts, spans, commands = [], [], []

            def keep(source, target):
                if SECRET.search(readable(source)):
                    raise SystemExit(f'{check}: {source} holds something secret; nothing is recorded')
                (ROOT/target).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, ROOT/target)
                artifacts.append({'path': target, 'sha256': sha(ROOT/target)})

            keep(review/f'{check}.json', f'{folder}/review.json')
            for name in sorted(a['path'] for a in proof['artifacts'] if a['path'].endswith(KEPT)):
                run = Path(name).parent
                keep(ROOT/name, f'{folder}/runs/{run.parent.name}-{run.name}-{Path(name).name}')
                if name.endswith('/report.json'):
                    data = json.loads((ROOT/name).read_text())
                    if data.get('started_at_utc') and data.get('finished_at_utc'):
                        spans += [data['started_at_utc'], data['finished_at_utc']]
                        commands.append(f"{run.parent}/{run.name}, selection {json.dumps(data.get('selection'), sort_keys=True)}")
            limits = [*LIMITS, 'The reviewer read every raw file of the runs; review.json lists each with its hash. The reports are kept in Git, the larger raw files on the Mac that ran them.']
            if check == 'P14-T014':
                views = [(base, kind, v) for base, both in report['numerical_budget_comparisons'].items() for kind, v in both.items()]
                missed = [f"{kind} view at {base}: {v['p75_ms'] / 1000:.2f} s against {v['p75_target_ms'] / 1000:.0f} s" for base, kind, v in views if not v['p75_met']]
                missed += [f"{kind} view at {base}, slowest: {v['p95_ms'] / 1000:.2f} s against {v['p95_target_ms'] / 1000:.0f} s" for base, kind, v in views if not v['p95_met']]
                limits.append('This pass is for the complete measurement, as the original was, not for reaching every target. '
                              + ('Targets missed: ' + '; '.join(missed) + '.' if missed else 'Every target was met.'))
            manifest = {'schema_version': 1, 'id': check, 'status': 'passed', 'scope': SCOPES[check], 'command': [report['operation'], *commands],
                        'started_at_utc': min(spans, key=datetime.fromisoformat), 'finished_at_utc': max(spans, key=datetime.fromisoformat),
                        'inputs_sha256': proof['inputs_sha256'], 'artifacts': artifacts, 'limitations': limits}
            path = f'{folder}/manifest.json'
            dump(ROOT/path, manifest)
            sys.path.insert(0, str(ROOT/'scripts/implementation'))
            from review_maps_core import Files, audit_manifest
            problems = audit_manifest(Files(ROOT), manifest)
            if problems:
                raise SystemExit(f'{check}: {problems}')
            row.update(status='passed', verified_receipt=path, blocked_by=None, next_action=None,
                       decision=f'Passed again on the rebuilt page, {now[:10]}, at {commit[:9]}. {SCOPES[check]} ' + ' '.join(limits))
            entry = state['scenarios'].get(check) or {}
            state['scenarios'][check] = {'status': 'passed', 'evidence_path': path, 'scope': SCOPES[check], 'run_id': review.name, 'previous_state': {k: v for k, v in entry.items() if k != 'previous_state'}}
            ledger['new_passed'] += 1
            ledger['current_passed'] += 1
            ledger['remaining'] -= 1
    if args.write and recorded:
        ledger['updated_at_utc'] = state['updated_at_utc'] = now
        dump(ROOT/LEDGER, ledger)
        dump(ROOT/STATE, state)
    print(json.dumps({'recorded' if args.write else 'would_record': recorded, 'refused': refused, 'current_passed': ledger['current_passed'], 'remaining': ledger['remaining']}, indent=1))


if __name__ == '__main__':
    main()
