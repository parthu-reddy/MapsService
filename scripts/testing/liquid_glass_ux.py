#!/usr/bin/env python3
"""The Liquid Glass phase gates. Each phase is one command that runs all of its checks and exits 1 if any fails.

  python3 scripts/testing/liquid_glass_ux.py phase1

phase1: every UI element and unmatched spec selector has a decided home (inventory_complete), the interaction map is
current (inventory_current), no control an acceptance scenario owns is removed without quoting its procedure
(acceptance_rows_guarded), and a clean baseline of the live site exists (baseline_present).

The hand-made fields this gate defines go on ui rows and on selectors that match no ui row:
  target  "kept", "removed", "outside" (selectors only: not the Maps web app) or {"component","accessible_name"}
  reason  {"text", "quotes": [{"scenario","pointer","quote"}]}; required for "removed" and "outside"
Later phases add their own checks to PHASES. Standard library only; node is run for the map and baseline checks.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PHASE1 = 'docs/implementation-plan/LiquidGlassMapsUX/Phase1_Inventory'
MAP = f'{PHASE1}/interaction-map.json'
BASELINE = f'{PHASE1}/baseline.json'
SCENARIOS = 'docs/implementation-plan'
ORIGIN = 'https://maps.labouffe.in'
# The generated fields of ui_inventory.mjs (its FIELDS; the tests compare the two). Anything else on a row is hand-made.
FIELDS = {
    'ui': ('key', 'file', 'component', 'element', 'role', 'input_type', 'aria_role', 'name_source', 'name', 'literal',
           'patterns', 'label_props', 'owners', 'owners_by_file'),
    'selectors': ('key', 'kind', 'role', 'name', 'literal', 'exact', 'files', 'ui', 'match', 'owners', 'owners_by_file'),
    'acceptance': ('key', 'scenario', 'manifest', 'status', 'basis', 'ui_files', 'spec_files', 'titles'),
}
HAND_MADE = ('target', 'reason')
QUOTABLE = ('steps', 'expected', 'preconditions', 'title')
MINIMUM_QUOTE = 15
# ux_baseline.mjs owns the schema: the document goes in on stdin and its validate() answers with a list of errors.
VALIDATE = ("import {readFileSync} from 'node:fs';"
            "import {validate} from './scripts/testing/ux_baseline.mjs';"
            "process.stdout.write(JSON.stringify(validate(JSON.parse(readFileSync(0,'utf8')))));")
# A problem is (what is wrong, the row or None). One output line shows this many kinds of problem.
SHOWN_KINDS = 6


def run_command(argv, cwd, stdin=None):
    return subprocess.run(argv, cwd=cwd, input=stdin, capture_output=True, text=True, timeout=120)


def clip(text, limit):
    text = ' '.join(str(text).split())
    return text if len(text) <= limit else text[:limit - 3] + '...'


def filled(value):
    return isinstance(value, str) and bool(value.strip())


def rows_of(document, group):
    """([(subject, row)], problems) for one row group of the map."""
    rows = document.get(group) if isinstance(document, dict) else None
    if not isinstance(rows, list):
        return [], [(f'the map has no {group} row list', None)]
    if not rows:
        return [], [(f'the {group} group is empty', None)]
    found, problems = [], []
    for number, row in enumerate(rows):
        if isinstance(row, dict):
            found.append((f"{group} {row['key'] if filled(row.get('key')) else f'row {number}'}", row))
        else:
            problems.append((f'a {group} row is not an object', f'{group} row {number}'))
    return found, problems


def target_problem(target, group):
    if target in ('kept', 'removed'):
        return None
    if target == 'outside':
        return None if group == 'selectors' else 'target "outside" is only for selectors'
    if isinstance(target, dict) and set(target) == {'component', 'accessible_name'} and all(map(filled, target.values())):
        return None
    return 'target is not "kept", "removed", "outside" or {component, accessible_name}'


def reason_problem(reason):
    if not isinstance(reason, dict) or not set(reason) <= {'text', 'quotes'} or not filled(reason.get('text')):
        return 'reason is not {text, quotes} with a non-empty text'
    quotes = reason.get('quotes', [])
    if not isinstance(quotes, list) or not all(
            isinstance(q, dict) and set(q) == {'scenario', 'pointer', 'quote'} and all(map(filled, q.values())) for q in quotes):
        return 'reason.quotes is not a list of {scenario, pointer, quote} strings'
    return None


def check_inventory_complete(document):
    problems, counts = [], {'ui': 0, 'selectors': 0}
    for group, fields in FIELDS.items():
        rows, bad = rows_of(document, group)
        problems += bad
        for subject, row in rows:
            matched = False
            if group == 'selectors':
                if not isinstance(row.get('ui'), list):
                    problems.append(('the selector has no ui list', subject))
                    continue
                matched = bool(row['ui'])
            hand_made = group != 'acceptance' and not matched
            for field in row:
                if field in fields or hand_made and field in HAND_MADE:
                    continue
                if matched and field == 'target':
                    problems.append(('a selector that matches a ui row has its own target', subject))
                else:
                    problems.append((f'unknown hand-made field {clip(field, 40)!r}', subject))
            if not hand_made:
                continue
            counts[group] += 1
            if 'target' not in row:
                problems.append((f'{group} row without a target', subject))
                wrong = None
            else:
                wrong = target_problem(row['target'], group)
            if wrong:
                problems.append((wrong, subject))
            if 'reason' in row:
                bad_reason = reason_problem(row['reason'])
                if bad_reason:
                    problems.append((bad_reason, subject))
            elif row.get('target') in ('removed', 'outside'):
                problems.append((f'target "{row["target"]}" without a reason', subject))
    return problems, f"{counts['ui']} ui rows and {counts['selectors']} unmatched selectors have a target"


def check_inventory_current(map_path, run, root):
    try:
        result = run(['node', 'scripts/testing/ui_inventory.mjs', '--check', str(map_path)], root)
    except FileNotFoundError:
        return [('node was not found', None)], ''
    except (OSError, subprocess.SubprocessError) as error:
        return [(f'ui_inventory.mjs could not run: {clip(error, 200)}', None)], ''
    if result.returncode == 0:
        return [], clip(result.stdout, 200)
    return [(f'ui_inventory.mjs --check exited {result.returncode}: '
             f'{clip(result.stderr or result.stdout or "no output", 400)}', None)], ''


def load_cases(root):
    """({scenario id: case}, problems) from every SCENARIOS-*.json."""
    cases, problems = {}, []
    files = sorted((root / SCENARIOS).glob('SCENARIOS-*.json'))
    if not files:
        problems.append((f'no SCENARIOS-*.json under {SCENARIOS}', None))
    for file in files:
        document, wrong = read_json(file)
        found = document.get('cases') if isinstance(document, dict) else None
        if wrong or not isinstance(found, list):
            problems.append((wrong or 'no case list', file.name))
            continue
        for case in found:
            if not isinstance(case, dict) or not filled(case.get('id')):
                problems.append(('a case has no id', file.name))
            elif case['id'] in cases:
                problems.append((f"scenario {case['id']} is defined twice", file.name))
            else:
                cases[case['id']] = case
    return cases, problems


def resolve(case, pointer):
    """The string at an RFC 6901 pointer inside a case's quotable fields, or None."""
    if not pointer.startswith('/') or re.search(r'~(?![01])', pointer):
        return None
    tokens = [t.replace('~1', '/').replace('~0', '~') for t in pointer[1:].split('/')]
    if tokens[0] not in QUOTABLE:
        return None
    value = case
    for token in tokens:
        if isinstance(value, dict) and token in value:
            value = value[token]
        elif isinstance(value, list) and re.fullmatch(r'0|[1-9][0-9]{0,6}', token) and int(token) < len(value):
            value = value[int(token)]
        else:
            return None
    return value if isinstance(value, str) else None


def quote_problem(entry, cases):
    if not isinstance(entry, dict) or not all(filled(entry.get(k)) for k in ('scenario', 'pointer', 'quote')):
        return 'a quote is not {scenario, pointer, quote} strings'
    name = f"{clip(entry['scenario'], 40)} {clip(entry['pointer'], 60)}"
    if len(entry['quote'].strip()) < MINIMUM_QUOTE:
        return f'quote of {name} is shorter than {MINIMUM_QUOTE} characters'
    if entry['scenario'] not in cases:
        return f'quote names {clip(entry["scenario"], 40)}, which has no scenario case'
    text = resolve(cases[entry['scenario']], entry['pointer'])
    if text is None:
        return f'quote pointer {name} is not a string in {", ".join(QUOTABLE)}'
    if entry['quote'] not in text:
        return f'quote is not verbatim text of {name}'
    return None


def check_acceptance_rows_guarded(document, cases):
    problems, removed, quoted_count = [], 0, 0
    for group in ('ui', 'selectors'):
        rows, bad = rows_of(document, group)
        problems += bad
        for subject, row in rows:
            owners = {}
            for field in ('owners', 'owners_by_file'):
                value = row.get(field)
                if isinstance(value, list) and all(map(filled, value)):
                    owners[field] = value
                else:
                    owners[field] = []
                    problems.append((f'{field} is not a list of scenario ids', subject))
                problems += [(f'owner {clip(i, 40)} has no scenario case', subject) for i in owners[field] if i not in cases]
            reason = row.get('reason')
            quotes = reason.get('quotes', []) if isinstance(reason, dict) else []
            if not isinstance(quotes, list):
                problems.append(('reason.quotes is not a list', subject))
                quotes = []
            proven = set()
            for entry in quotes:
                wrong = quote_problem(entry, cases)
                if wrong:
                    problems.append((wrong, subject))
                else:
                    proven.add(entry['scenario'])
                    quoted_count += 1
            if row.get('target') != 'removed':
                continue
            removed += 1
            if owners['owners']:
                problems += [(f'removed without a quote from owner {clip(i, 40)}', subject)
                             for i in owners['owners'] if i not in proven]
            elif owners['owners_by_file'] and not proven.intersection(owners['owners_by_file']):
                problems.append(('removed without a quote from any scenario in owners_by_file', subject))
    return problems, f'{removed} removed rows, {quoted_count} verbatim quotes'


def check_baseline_present(path, run, root):
    if not path.is_file():
        return [(f'{BASELINE} does not exist', None)], ''
    document, wrong = read_json(path)
    if wrong or not isinstance(document, dict):
        return [(f'baseline.json: {wrong or "not an object"}', None)], ''
    problems = []
    try:
        result = run(['node', '--input-type=module', '-e', VALIDATE], root, stdin=json.dumps(document))
        errors = json.loads(result.stdout) if result.returncode == 0 else None
        if result.returncode != 0:
            problems.append((f'validate() exited {result.returncode}: {clip(result.stderr or "no output", 400)}', None))
        elif not isinstance(errors, list):
            problems.append(('validate() did not answer with a list', None))
        elif errors:
            problems.append((f'{len(errors)} schema errors: {clip("; ".join(map(str, errors[:3])), 400)}', None))
    except FileNotFoundError:
        problems.append(('node was not found', None))
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        problems.append((f'validate() gave no answer: {clip(error, 200)}', None))
    if document.get('origin') != ORIGIN:
        problems.append((f'origin is {clip(document.get("origin"), 80)!r}, not {ORIGIN}', None))
    provenance = document.get('provenance')
    provenance = provenance if isinstance(provenance, dict) else {}
    if provenance.get('git_dirty') is not False:
        problems.append(('provenance.git_dirty is not false: the recording tree was not clean', None))
    commit = provenance.get('git_commit')
    if not isinstance(commit, str) or not re.fullmatch(r'[0-9a-f]{40}', commit):
        problems.append(('provenance.git_commit is not a full commit id', None))
    else:
        try:
            if run(['git', 'cat-file', '-e', commit + '^{commit}'], root).returncode != 0:
                problems.append((f'provenance.git_commit {commit} is not a commit in this repository', None))
        except (OSError, subprocess.SubprocessError) as error:
            problems.append((f'git could not look up the commit: {clip(error, 200)}', None))
    return problems, f'{ORIGIN} at {str(commit)[:12]}'


def read_json(path):
    """(document, None) or (None, why not)."""
    try:
        return json.loads(path.read_text(encoding='utf-8')), None
    except (OSError, ValueError, RecursionError) as error:
        return None, clip(f'{type(error).__name__}: {error}', 200)


def phase1(root, run):
    """[(check name, function returning (problems, summary))]."""
    document, wrong = read_json(root / MAP)
    unreadable = [(f'cannot read {MAP}: {wrong}', None)] if wrong else []

    def complete():
        return (unreadable, '') if wrong else check_inventory_complete(document)

    def guarded():
        cases, problems = load_cases(root)
        if wrong:
            return unreadable + problems, ''
        found, summary = check_acceptance_rows_guarded(document, cases)
        return problems + found, summary

    return [('inventory_complete', complete),
            ('inventory_current', lambda: check_inventory_current(MAP, run, root)),
            ('acceptance_rows_guarded', guarded),
            ('baseline_present', lambda: check_baseline_present(root / BASELINE, run, root))]


PHASES = {'phase1': phase1}


def describe(problems):
    """One bounded line: each kind of problem once, with how often and the first row it was found on."""
    kinds = {}
    for kind, subject in problems:
        kinds.setdefault(kind, []).append(subject)
    parts = []
    for kind, subjects in list(kinds.items())[:SHOWN_KINDS]:
        first = subjects[0]
        times = f' x{len(subjects)}' if len(subjects) > 1 else ''
        parts.append(clip(kind, 500) + times + (f' (first: {clip(first, 160)})' if first else ''))
    if len(kinds) > SHOWN_KINDS:
        parts.append(f'and {len(kinds) - SHOWN_KINDS} more kinds')
    return f'{len(problems)} problem(s): ' + '; '.join(parts)


def main(argv=None, root=ROOT, run=run_command):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('phase')
    args = parser.parse_args(argv)
    if args.phase not in PHASES:
        print(f"FAIL: {clip(args.phase, 40)} is not implemented; implemented: {', '.join(PHASES)}")
        return 2
    failed = 0
    checks = PHASES[args.phase](root, run)
    for name, check in checks:
        try:
            problems, summary = check()
        except Exception as error:  # a defect in a check must not hide the checks after it
            problems, summary = [(f'the check crashed: {type(error).__name__}: {clip(error, 200)}', None)], ''
        failed += bool(problems)
        print(f"{'FAIL' if problems else 'PASS'} {name}: {describe(problems) if problems else summary}")
    print(f"{'FAIL' if failed else 'PASS'}: {args.phase}, {len(checks) - failed} of {len(checks)} checks passed")
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
