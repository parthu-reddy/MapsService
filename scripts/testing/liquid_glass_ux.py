#!/usr/bin/env python3
"""The Liquid Glass phase gates. Each phase is one command that runs all of its checks and exits 1 if any fails.

  python3 scripts/testing/liquid_glass_ux.py phase1
  python3 scripts/testing/liquid_glass_ux.py phase2 [--package DIR] [--labouffe DIR]
  python3 scripts/testing/liquid_glass_ux.py phase3 --report FILE [--web DIR]
  python3 scripts/testing/liquid_glass_ux.py phase4 --report FILE --evidence DIR
  python3 scripts/testing/liquid_glass_ux.py phase8 [--bundle DIR]

phase1: every UI element and unmatched spec selector has a decided home (inventory_complete), the interaction map is
current (inventory_current), no control an acceptance scenario owns is removed without quoting its procedure
(acceptance_rows_guarded), and a clean baseline of the live site exists (baseline_present).

phase2: reads the built @labouffe/ui package (apps/web/.labouffe-ui, or --package DIR while it is being developed).
Both stylesheets declare every new glass token for both themes and turn all glass opaque in the three fallbacks
(tokens_declared), the package exports every component Maps needs (exports_present), the installed package is the
pinned build (pin_matches; with --labouffe DIR, the pin is also the reviewed branch head there), and text on glass that
floats over the map stays readable over every fill and line colour of the map (glass_contrast).

phase3: reads the report.json that ux_baseline.mjs recorded on staging and the built web output (apps/web/dist, or
--web DIR). Each metric of budgets.json is judged and printed by one check. Only release/bootstrap starts before the
style is fetched, besides an account check that overlaps it (single_round_trip); no release asset is downloaded twice
and a warm load fetches nothing immutable again (no_double_download); text responses over 1 KiB are compressed or have
a reason in budgets.json (compressed); the tile and map-load times of every run are within budgets.json (budgets); the
initial JavaScript (the entry and its static imports) and the startup JavaScript (that plus what index.html preloads)
are each within budget and hold no Studio or private module (bundle_budget); and the contract has one bootstrap document
and keeps v1/context and v1/sets/ (contract_in_place). That all three servers answer with that one schema is held by the
Go tests in internal/releasebootstrap, which this check only requires to exist.

phase4: the sources are parsed (liquid_glass_source.mjs; CSS by the tokenizer here) and the browser tests' evidence is
judged. Every phase 4 target of the interaction map is built and no removed name remains (targets_realised); the old
layout is gone (old_layout_gone); Maps CSS takes colour, shadow, blur, radius and duration from package tokens
(tokens_only_from_package); glass is only on the shell's floating parts (glass_roles) and at most four surfaces at once
(glass_budget); a theme change builds no second map (no_rebuild_on_theme); a desktop pan keeps max(55, baseline - 3)
fps in the --report ux_baseline report (frame_floor); "Atlas" is gone (brand_renamed); axe-core finds nothing serious
(a11y_clean); the panels of phases 5 to 7 are mounted in the sheet (panels_rehoused); and the page never scrolls
(no_page_scroll). --evidence is one map run directory: its report.json must say passed and hold today's hash of every
file under apps/web/src and of shell.spec.ts, and it is searched for phase4-evidence*.json (format: load_evidence()).
The frame report must come from a clean tree whose apps/web is today's.

phase8: the map style's checks, map_style.py, on the national layers scripts/mapassets/build.py makes or on an asset
bundle's styles (--bundle DIR): every label is readable (style_contrast) and no road or fill competes with a route
(no_saturated_conflict).

The hand-made fields this gate defines go on ui rows and on selectors that match no ui row:
  target  "kept", "removed", "outside" (selectors only: not the Maps web app) or {"component","accessible_name"}
  reason  {"text", "quotes": [{"scenario","pointer","quote"}]}; required for "removed" and "outside"
Later phases add their own checks to PHASES. Standard library only; node is run for the map, report and export checks.
"""
import argparse
import gzip
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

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
    problems += origin_problem(document)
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


def origin_problem(document):
    if document.get('origin') == ORIGIN:
        return []
    return [(f'origin is {clip(document.get("origin"), 80)!r}, not {ORIGIN}', None)]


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


PACKAGE = 'apps/web/.labouffe-ui'
# Fallback conditions, as (at-rule, text its condition must contain, text it must not contain).
FALLBACKS = {
    'no backdrop-filter': ('@supports', 'not', 'backdrop-filter'),
    'reduced transparency': ('@media', 'prefers-reduced-transparency', 'reduce'),
    'more contrast': ('@media', 'prefers-contrast', 'more'),
}
# Which colours may be text on which ground, and the least WCAG 2.2 contrast each needs. glass-float is the only glass
# made for the map; toasts use glass-overlay with ink. ink-3 is absent on purpose: it does not reach 3:1 on plain paper.
ON_MAP_GLASS = (
    ('--glass-float-bg', ('--color-ink', '--color-ink-2', '--color-action-ink', '--color-danger',
                          '--color-maps-accent-ink'), 4.5),
    ('--glass-overlay-bg', ('--color-ink',), 4.5),
)
ON_SOLID = (
    ('--color-paper', ('--color-maps-accent-ink',), 4.5),
    ('--color-paper-sunken', ('--color-maps-accent-ink',), 4.5),
    ('--color-maps-accent', ('#ffffff',), 4.5),
)
MAP_PAINT = ('background-color', 'fill-color', 'fill-outline-color', 'line-color')


def css_declarations(text):
    """[(at-rules, selectors, property, value)] in source order. A tokenizer, not a regex: comments, strings, escapes and
    parentheses are honoured, and blocks may nest. Raises ValueError on unbalanced input."""
    found, stack, start, depth, i = [], [], 0, 0, 0
    text = blank_comments(text)

    def declaration(end):
        name, colon, value = text[start:end].partition(':')
        if colon and stack and filled(name):
            at_rules = tuple(' '.join(p.split()) for p in stack if p.startswith('@'))
            selectors = next((p for p in reversed(stack) if not p.startswith('@')), '')
            found.append((at_rules, tuple(' '.join(s.split()) for s in selectors.split(',') if s.strip()),
                          name.strip(), ' '.join(value.split())))

    while i < len(text):
        c = text[i]
        if c == '\\':
            i += 2
            continue
        if c in '"\'':
            close = i + 1
            while close < len(text) and text[close] != c:
                close += 2 if text[close] == '\\' else 1
            if close >= len(text):
                raise ValueError('unterminated string')
            i = close
        elif c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if depth < 0:
                raise ValueError('unbalanced parentheses')
        elif depth == 0 and c == '{':
            stack.append(text[start:i].strip())
            start = i + 1
        elif depth == 0 and c == '}':
            if not stack:
                raise ValueError('unbalanced braces')
            declaration(i)
            stack.pop()
            start = i + 1
        elif depth == 0 and c == ';':
            declaration(i)
            start = i + 1
        i += 1
    if stack or depth:
        raise ValueError('unbalanced braces or parentheses')
    return found


def blank_comments(text):
    """Comments become one space; a comment opener inside a string is left alone."""
    return re.sub(r'("(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\')|/\*.*?\*/', lambda m: m[1] or ' ', text, flags=re.S)


def fallback_of(at_rules):
    """The name of the one fallback these at-rules describe, None for unconditional rules, or 'other'."""
    conditions = [r for r in at_rules if r.startswith(('@media', '@supports', '@container'))]
    if not conditions:
        return None
    if len(conditions) == 1:
        for name, (rule, *words) in FALLBACKS.items():
            if conditions[0].startswith(rule) and all(w in conditions[0] for w in words):
                return name
    return 'other'


def token_values(declarations, dark, fallback=None):
    """{custom property: value with every var() substituted} on <html>, with or without .dark, in one fallback."""
    raw = {}
    # A layered declaration (Tailwind's @theme and @layer) loses to every unlayered one, whatever the source order.
    layered = [d for d in declarations if any(r.startswith(('@theme', '@layer')) for r in d[0])]
    for at_rules, selectors, name, value in layered + [d for d in declarations if d not in layered]:
        condition = fallback_of(at_rules)
        on_root = ':root' in selectors or not selectors and any(r.startswith('@theme') for r in at_rules)
        if name.startswith('--') and condition in (None, fallback) and (on_root or dark and '.dark' in selectors):
            raw[name] = value

    def substitute(value, seen):
        def replace(match):
            name, alternative = match[1], match[2]
            if name in seen:
                raise ValueError(f'{name} refers to itself')
            if name in raw:
                return substitute(raw[name], seen | {name})
            if alternative is None:
                raise ValueError(f'{name} is not declared')
            return substitute(alternative.strip(), seen)
        return re.sub(r'var\(\s*(--[\w-]+)\s*(?:,([^()]*))?\)', replace, value)

    return raw, lambda name: substitute(raw[name], {name}) if name in raw else None


COLOUR = re.compile(r'#[0-9a-fA-F]{3,8}\b|rgba?\([^()]*\)|\btransparent\b')


def colour(text):
    """(r, g, b, alpha) for a hex, rgb() or rgba() colour."""
    text = text.strip()
    if text == 'transparent':
        return 0.0, 0.0, 0.0, 0.0
    if re.fullmatch(r'#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})', text):
        digits = text[1:] if len(text) > 5 else ''.join(c * 2 for c in text[1:])
        parts = [int(digits[i:i + 2], 16) for i in range(0, len(digits), 2)]
        return (*map(float, parts[:3]), parts[3] / 255 if len(parts) == 4 else 1.0)
    match = re.fullmatch(r'rgba?\(([^()]*)\)', text)
    parts = re.split(r'[\s,/]+', match[1].strip()) if match else []
    if len(parts) not in (3, 4):
        raise ValueError(f'not a colour this gate can read: {clip(text, 60)}')
    alpha = 1.0 if len(parts) == 3 else float(parts[3][:-1]) / 100 if parts[3].endswith('%') else float(parts[3])
    return (*map(float, parts[:3]), alpha)


def over(top, ground):
    return tuple(t * top[3] + g * (1 - top[3]) for t, g in zip(top[:3], ground[:3])) + (1.0,)


def contrast(one, two):
    def luminance(rgb):
        linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in (c / 255 for c in rgb[:3])]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]
    high, low = sorted((luminance(one), luminance(two)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def saturated(rgb, amount):
    """The CSS saturate() filter, which the glass applies to the map behind it."""
    r, g, b = rgb[:3]
    rows = ((.213 + .787 * amount, .715 - .715 * amount, .072 - .072 * amount),
            (.213 - .213 * amount, .715 + .285 * amount, .072 - .072 * amount),
            (.213 - .213 * amount, .715 - .715 * amount, .072 + .928 * amount))
    return tuple(min(255.0, max(0.0, x * r + y * g + z * b)) for x, y, z in rows) + (1.0,)


def map_colours(root):
    """{colour: where it is painted} for every fill and line in the national streets and dark styles, built from source."""
    module = importlib.util.spec_from_file_location('mapassets_build', root / 'scripts/mapassets/build.py')
    build = importlib.util.module_from_spec(module)
    module.loader.exec_module(build)
    build.glyphs.load = dict  # the glyph files are a local cache and do not change a colour
    found = {}
    with tempfile.TemporaryDirectory(prefix='liquid-glass-') as folder:
        build.build(Path(folder) / 'bundle', '0' * 64)
        for theme in ('streets', 'dark'):
            style = json.loads((Path(folder) / f'bundle/styles/{theme}.json').read_text(encoding='utf-8'))
            for layer in style['layers']:
                for name in MAP_PAINT:
                    for text in COLOUR.findall(json.dumps(layer.get('paint', {}).get(name, ''))):
                        found.setdefault(text.lower(), f"{theme} {layer['id']}")
    return found


def check_glass_contrast(css, backdrops):
    declarations = css_declarations(css)
    problems, pairs, lowest = [], 0, None
    if not backdrops:
        return [('the map styles have no fill or line colour', None)], ''
    for theme in ('light', 'dark'):
        _, value = token_values(declarations, theme == 'dark')

        def shade(name):
            text = name if name.startswith('#') else value(name)
            if text is None:
                raise ValueError(f'{name} is not declared')
            return colour(text)

        for ground, texts, least in ON_MAP_GLASS + ON_SOLID:
            try:
                surface = shade(ground)
                grounds = [(surface, ground)]
                if (ground, texts, least) in ON_MAP_GLASS:
                    blur = value('--blur-chrome' if 'float' in ground else '--blur-overlay') or ''
                    amount = re.search(r'saturate\(([\d.]+)(%?)\)', blur)
                    amount = float(amount[1]) / (100 if amount[2] else 1) if amount else 1.0
                    sheen = value('--glass-sheen') if 'float' in ground else 'none'
                    if sheen is None:
                        raise ValueError('--glass-sheen is not declared')
                    lights = [colour(c) for c in COLOUR.findall(sheen)] + [(0.0, 0.0, 0.0, 0.0)]
                    grounds = [(over(light, over(surface, seen)), f'{where} {text}') for text, where in backdrops.items()
                               for seen in (colour(text), saturated(colour(text), amount)) for light in lights]
                elif surface[3] != 1:
                    raise ValueError(f'{ground} is not opaque')
                for name in texts:
                    pairs += 1
                    ratio, where = min((contrast(over(shade(name), g), g), w) for g, w in grounds)
                    lowest = min(lowest or (99, ''), (ratio, f'{name} on {ground}, {theme}'))
                    if ratio < least:
                        problems.append((f'{theme}: {name} on {ground} is {ratio:.2f}:1 over {where}, needs {least}', None))
            except ValueError as error:
                problems.append((f'{theme}: {error}', None))
    return problems, f'{pairs} pairs over {len(backdrops)} map colours; lowest {lowest[0]:.2f}:1, {lowest[1]}' if lowest else ''


STYLESHEETS = ('src/theme.css', 'dist/labouffe-ui.css')
GLASS_BACKGROUNDS = ('--glass-chrome-bg', '--glass-overlay-bg', '--glass-float-bg')
GLASS_LINES = ('--glass-chrome-line', '--glass-overlay-line', '--glass-float-line')
GLASS_LIGHT = ('--glass-rim', '--glass-sheen')
NEW_TOKENS = ('--glass-float-bg', '--glass-float-line', *GLASS_LIGHT, '--glass-press-scale', '--color-maps-accent',
              '--color-maps-accent-ink')


def declared_for(declarations, fallback, selector):
    """The custom properties declared for one selector, unconditionally (fallback None) or inside one fallback."""
    return {name for at_rules, selectors, name, _ in declarations
            if fallback_of(at_rules) == fallback
            and (selector in selectors
                 or selector == ':root' and not selectors and any(r.startswith('@theme') for r in at_rules))}


def token_problems(declarations):
    problems = []
    for selector in (':root', '.dark'):
        found = declared_for(declarations, None, selector)
        problems += [f'{name} is not declared under {selector}' for name in NEW_TOKENS if name not in found]
    for fallback in FALLBACKS:
        wanted = {**dict.fromkeys(GLASS_BACKGROUNDS, '--color-paper'), **dict.fromkeys(GLASS_LIGHT, 'none')}
        if fallback == 'more contrast':
            wanted.update(dict.fromkeys(GLASS_LINES, '--color-ink'))
        # Both selectors must be in the block itself: a .dark subtree takes .dark's own values, never :root's.
        for selector in (':root', '.dark'):
            found = declared_for(declarations, fallback, selector)
            problems += [f'{fallback}: {name} is not declared for {selector}' for name in wanted if name not in found]
        for theme in ('light', 'dark'):
            _, value = token_values(declarations, theme == 'dark', fallback)
            for name, want in wanted.items():
                got = None
                try:
                    got = value(name)
                    if want == 'none':
                        right = got == 'none'
                    else:
                        target = value(want)
                        right = None not in (got, target) and colour(got) == colour(target) and colour(got)[3] == 1
                except ValueError:
                    right = False
                if not right:
                    expected = want if want == 'none' else f'the opaque {want}'
                    problems.append(f'{fallback}, {theme}: {name} resolves to {clip(got, 60)}, not {expected}')
    return problems


def check_tokens_declared(package):
    problems = []
    for file in STYLESHEETS:
        try:
            declarations = css_declarations((package / file).read_text(encoding='utf-8'))
        except (OSError, ValueError) as error:
            problems.append((f'{file} cannot be read: {type(error).__name__}', None))
            continue
        problems += [(f'{file}: {wrong}', None) for wrong in token_problems(declarations)]
    return problems, (f'{len(NEW_TOKENS)} new tokens and {len(FALLBACKS)} opaque fallbacks in both themes, in '
                      f'{" and ".join(STYLESHEETS)}')


REQUIRED_EXPORTS = (
    'Sheet', 'IconButton', 'SegmentedControl', 'SearchField', 'Chip', 'ChipRow', 'ContextMenu', 'Switch', 'Tabs',
    'ToastRegion', 'Skeleton', 'ThemeToggle', 'StatusPill', 'createMapPin', 'createMapCallout', 'createMapPopupContent',
    'Surface', 'surfaceStyle', 'Button', 'Overlay', 'AppSwitcher')
DECLARATIONS = 'dist/index.d.ts'


def check_exports_present(package, run, root):
    index = package / DECLARATIONS
    if not index.is_file():
        return [(f'{DECLARATIONS} does not exist', None)], ''
    try:
        result = run(['node', 'scripts/testing/package_exports.mjs', str(index)], root)
    except FileNotFoundError:
        return [('node was not found', None)], ''
    except (OSError, subprocess.SubprocessError) as error:
        return [(f'package_exports.mjs could not run: {clip(error, 200)}', None)], ''
    if result.returncode != 0:
        return [(f'package_exports.mjs exited {result.returncode}: '
                 f'{clip(result.stderr or result.stdout or "no output", 400)}', None)], ''
    try:
        found = json.loads(result.stdout)
        values, types = set(found['values']), set(found['types'])
    except (ValueError, KeyError, TypeError):
        return [('package_exports.mjs did not answer with {values, types}', None)], ''
    problems = [(f'{name} is exported only as a type' if name in types else f'{name} is not exported', None)
                for name in REQUIRED_EXPORTS if name not in values]
    return problems, f'all {len(REQUIRED_EXPORTS)} required values are exported'


REVIEWED = 'origin/codex/maps-production-integration'


def labouffe_ui():
    """scripts/dev/labouffe_ui.py, which owns the pin's rules and the tree digest."""
    module = importlib.util.spec_from_file_location('labouffe_ui', ROOT / 'scripts/dev/labouffe_ui.py')
    tool = importlib.util.module_from_spec(module)
    module.loader.exec_module(tool)
    return tool


def check_pin_matches(root, run, labouffe=None):
    tool = labouffe_ui()
    pin_path, build, installed = (root / path.relative_to(tool.ROOT) for path in (tool.PIN, tool.TARGET, tool.INSTALLED))
    pin, wrong = read_json(pin_path)
    if wrong or not isinstance(pin, dict):
        return [(f'cannot read {pin_path.name}: {wrong or "not an object"}', None)], ''
    try:
        tool.valid(pin)
    except tool.Refusal as refusal:
        return [(f'{pin_path.name} is not valid: {refusal.kind}', None)], ''
    problems = []
    for tree in (build, installed):
        name = tree.relative_to(root).as_posix()
        if tree.is_symlink():
            problems.append((f'{name} is a link, not a directory', None))
        elif not tree.is_dir():
            problems.append((f'{name} is not a directory', None))
        else:
            if tool.tree_sha256(tree) != pin.get('tree_sha256'):
                problems.append((f'{name} differs from the pinned tree digest', None))
            package, wrong = read_json(tree / 'package.json')
            if not isinstance(package, dict) or package.get('labouffeUiCommit') != pin['commit']:
                problems.append((f'{name}/package.json is not stamped with the pinned commit', None))
    if labouffe:
        try:
            result = run(['git', '-C', str(Path(labouffe).resolve()), 'rev-parse', REVIEWED], root)
            if result.returncode != 0:
                problems.append((f'git rev-parse {REVIEWED} exited {result.returncode}: '
                                 f'{clip(result.stderr or "no output", 200)}', None))
            elif result.stdout.strip() != pin['commit']:
                problems.append((f'the pin is {pin["commit"][:12]} but the reviewed head {REVIEWED} is '
                                 f'{clip(result.stdout, 12)}', None))
        except (OSError, subprocess.SubprocessError) as error:
            problems.append((f'git could not look up the reviewed head: {clip(error, 200)}', None))
    head = ', the reviewed head' if labouffe else '; the reviewed head was not checked (no --labouffe)'
    return problems, f'build and installed copy are the pinned {pin["commit"][:12]}{head}'


def phase2(root, run, package=None, labouffe=None):
    directory = Path(package).resolve() if package else root / PACKAGE

    def stylesheet():
        return (directory / 'src/theme.css').read_text(encoding='utf-8')

    def pinned():
        if package:
            return [], 'skipped: --package is a development build'
        return check_pin_matches(root, run, labouffe)

    return [('tokens_declared', lambda: check_tokens_declared(directory)),
            ('exports_present', lambda: check_exports_present(directory, run, root)),
            ('pin_matches', pinned),
            ('glass_contrast', lambda: check_glass_contrast(stylesheet(), map_colours(root)))]


PHASE3 = 'docs/implementation-plan/LiquidGlassMapsUX/Phase3_FastStartAndServing'
BUDGETS = f'{PHASE3}/budgets.json'
WEB = 'apps/web/dist'
ENTRY_SOURCE = 'apps/web/src/main.tsx'
WORKSPACE = 'shell/Shell.tsx'
WORKER = 'maplibre-gl-worker.mjs'
CONTRACT = 'contracts/openapi/maps-v1.json'
BROWSERS = ('chromium-desktop', 'webkit-ios-emulated')
BOOTSTRAP_PATH = '/api/v1/release/bootstrap'
# The account check runs beside startup and nothing on the map path waits for it (validation.md).
BESIDE_STARTUP = '/api/v1/maps-session/session'
STYLE = re.compile(r'/styles/(?:streets|dark)\.json$')
RELEASE_ASSET = re.compile(r'/assets/[0-9a-f]{64}/')
# The web files Caddy serves as immutable (deploy/Caddyfile.cloudflare): Vite's content-named files and the MapLibre
# worker, whose version is in its query.
IMMUTABLE_WEB = re.compile(r'/assets/(?:[^/]+-[A-Za-z0-9_-]{8}\.[a-z0-9]+|maplibre-gl-worker\.mjs)$')
# The budgets of plan.md 3.4 (and startup_js, see budgets.json) and the unit each limit is written in. A missing or an unknown one fails.
BUDGET_UNITS = {'first_tile_request_cold': 's', 'first_tile_request_warm': 's', 'map_load_cold': 's',
                'serial_requests_before_map': 'requests', 'initial_js_compressed': 'KiB', 'startup_js_compressed': 'KiB',
                'asset_bytes_downloaded_twice': 'assets'}
# Code that loads only when a signed-in user opens it (plan.md 3.3), as paths under apps/web/src and chunk names.
PRIVATE_SOURCE = re.compile(r'areas/AreaStudio\.tsx|roads/RoadPanel\.tsx|metadata/.+|map/AnalysisPanel\.tsx|'
                            r'map/RelationsPanel\.tsx')
PRIVATE_CHUNK = re.compile(r'AreaStudio|RoadPanel|AnalysisPanel|RelationsPanel|terra-draw|(?:^|/)metadata/')
# Static import and re-export statements; `import type` is erased and `import(` is not matched.
IMPORT = re.compile(r'(?:^|[;}])[ \t]*(?:import|export)(?![\w(])(?!\s+type\b)\s*([^;\'"()=]*?\bfrom\s*)?[\'"]([^\'"\n]+)[\'"]',
                    re.M)
GO_GUARDS = ('func TestDocumentMatchesTheContract(', 'func TestEveryReleaseServerMountsThisHandler(')


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0


def load_budgets(root):
    """({id: limit}, [compression exception], problems)."""
    document, wrong = read_json(root / BUDGETS)
    if wrong or not isinstance(document, dict):
        return {}, [], [(f'budgets.json: {wrong or "not an object"}', None)]
    limits, problems = {}, []
    rows = document.get('metrics')
    for row in rows if isinstance(rows, list) else []:
        name = row.get('id') if isinstance(row, dict) else None
        if name not in BUDGET_UNITS or name in limits:
            problems.append((f'budgets.json has an unknown or repeated metric {clip(name, 60)}', None))
        elif not number(row.get('limit')) or row.get('unit') != BUDGET_UNITS[name]:
            problems.append((f'budgets.json {name} is not a limit in {BUDGET_UNITS[name]}', None))
        else:
            limits[name] = row['limit']
    problems += [(f'budgets.json has no usable {name}', None) for name in BUDGET_UNITS if name not in limits]
    exceptions = document.get('compression_exceptions', [])
    if not isinstance(exceptions, list) or not all(
            isinstance(e, dict) and filled(e.get('path_suffix')) and filled(e.get('reason')) for e in exceptions):
        problems.append(('budgets.json compression_exceptions is not a list of {path_suffix, reason}', None))
        exceptions = []
    return limits, exceptions, problems


def load_report(path, run, root):
    """([(run label, phase, load)], problems). Any problem leaves no runs, so nothing is judged on a bad report."""
    if path is None:
        return [], [('--report is required', None)]
    document, wrong = read_json(Path(path))
    if wrong or not isinstance(document, dict):
        return [], [(f'cannot read the report: {wrong or "not an object"}', None)]
    try:
        result = run(['node', '--input-type=module', '-e', VALIDATE], root, stdin=json.dumps(document))
        errors = json.loads(result.stdout) if result.returncode == 0 else None
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        return [], [(f'validate() gave no answer: {clip(error, 200)}', None)]
    if not isinstance(errors, list):
        return [], [(f'validate() did not answer with a list: {clip(result.stderr or "no output", 300)}', None)]
    if errors:
        return [], [(f'the report has {len(errors)} schema errors: {clip("; ".join(map(str, errors[:3])), 400)}', None)]
    if origin_problem(document):
        return [], origin_problem(document)
    runs = []
    for browser in BROWSERS:
        for phase in ('cold', 'warm'):
            try:
                loads = document['browsers'][browser]['startup'][phase]
                found = [(f'{browser} {phase} {i + 1}', phase, load) for i, load in enumerate(loads)]
                if not found or not all(isinstance(load['requests'], list) and load['requests']
                                        for _, _, load in found):
                    raise KeyError
            except (KeyError, TypeError):
                return [], [(f'the report has no {phase} requests for {browser}', None)]
            runs += found
    return runs, []


def before_style(load):
    """(same-origin API requests that started before the first style fetch, or None without a style fetch)."""
    rows = load['requests']
    starts = [r['start_ms'] for r in rows if STYLE.search(r['path'])]
    if not starts:
        return None
    api = [r for r in rows if r['same_origin'] and '/api/' in r['path'] and r['start_ms'] < min(starts)]
    # Only while the bootstrap is still unanswered does the account check overlap it, so that it cannot be serial.
    answered = [r['end_ms'] for r in api if r['path'].endswith(BOOTSTRAP_PATH) and number(r.get('end_ms'))]
    return [r for r in api if not (answered and r['path'].endswith(BESIDE_STARTUP) and r['start_ms'] < min(answered))]


def check_single_round_trip(runs, limit):
    problems, lines = [], []
    for label, _, load in runs:
        found = before_style(load)
        if found is None:
            problems.append(('no style fetch in the run', label))
            continue
        lines.append(f'serial_requests_before_map: measured {len(found)} requests, budget {limit} requests, run {label}')
        if len(found) > limit or [r['path'].endswith(BOOTSTRAP_PATH) for r in found] != [True]:
            names = ', '.join(r['path'] for r in found) or 'none'
            problems.append((f'API requests before the style fetch are {clip(names, 300)}, not only release/bootstrap',
                             label))
    return problems, f'only release/bootstrap starts before the style fetch in {len(runs)} runs', *lines


def check_no_double_download(runs, limit):
    problems, lines = [], []
    for label, phase, load in runs:
        assets = [r for r in load['requests'] if r['same_origin'] and RELEASE_ASSET.search(r['path'])]
        if not assets:
            problems.append(('the run has no release asset request, so nothing can be judged', label))
            continue
        if phase == 'cold':
            paths = [r['path'] for r in assets]
            twice = sorted({p for p in paths if paths.count(p) > 1})
            what = 'requested more than once'
        else:
            twice = [r['path'] for r in load['requests'] if r['same_origin'] and r['from_cache'] is not True
                     and (RELEASE_ASSET.search(r['path']) or IMMUTABLE_WEB.search(r['path']))]
            what = 'fetched over the network when warm'
        if len(twice) > limit:
            problems.append((f'{len(twice)} assets {what} (first: {clip(twice[0].rsplit("/", 1)[-1], 80)})', label))
        lines.append(f'asset_bytes_downloaded_twice: measured {len(twice)} assets, budget {limit}, run {label}')
    return problems, f'{len(runs)} runs', *lines


def text_kind(row):
    """js, css, json, pbf or font for a response the plan wants compressed, else None."""
    path, kind = row['path'].lower(), row.get('content_type') or ''
    for name, suffixes, types in (('js', ('.js', '.mjs'), ('javascript',)), ('css', ('.css',), ('text/css',)),
                                  ('json', ('.json',), ('application/json', '+json')),
                                  ('pbf', ('.pbf', '.mvt'), ('protobuf', 'vector-tile')),
                                  ('font', ('.ttf', '.otf', '.woff', '.woff2'), ('font/', 'application/font'))):
        if path.endswith(suffixes) or any(t in kind for t in types):
            return name
    return None


def check_compressed(runs, exceptions):
    problems, judged, excused = [], 0, set()
    for label, _, load in runs:
        for row in load['requests']:
            status = row.get('status')
            if not row['same_origin'] or row.get('failure') or row.get('from_cache') is True \
                    or not isinstance(status, int) or not 200 <= status < 300 or status == 204:
                continue
            if not {'content_type', 'content_encoding', 'body_bytes'} <= set(row) or row['body_bytes'] is None:
                problems.append((f'the report has no size or encoding for {clip(row["path"], 100)}', label))
                continue
            if not text_kind(row):
                continue
            judged += 1
            if row['body_bytes'] <= 1024 or row['content_encoding'] not in (None, '', 'identity'):
                continue
            reason = next((e for e in exceptions if row['path'].endswith(e['path_suffix'])), None)
            if reason:
                excused.add(reason['path_suffix'])
            else:
                problems.append((f'{clip(row["path"], 100)} is {row["body_bytes"]} bytes without Content-Encoding', label))
    if not judged and not problems:
        problems.append(('no text response was recorded', None))
    used = f'; recorded reasons used for {", ".join(sorted(excused))}' if excused else ''
    return problems, f'{judged} text responses over {len(runs)} runs are compressed or small{used}'


def check_budgets(runs, limits):
    problems, lines = [], []

    def judge(name, label, measured, unit):
        if measured is None:
            problems.append((f'{name} was not measured', label))
            lines.append(f'{name}: measured nothing, budget {limits[name]} {unit}, run {label}')
            return
        lines.append(f'{name}: measured {measured:g} {unit}, budget {limits[name]} {unit}, run {label}')
        if measured > limits[name]:
            problems.append((f'{name} is {measured:g} {unit}, over {limits[name]} {unit}', label))

    for label, phase, load in runs:
        for name, field, only in (('first_tile_request_cold', 'first_tile_request_ms', 'cold'),
                                  ('first_tile_request_warm', 'first_tile_request_ms', 'warm'),
                                  ('map_load_cold', 'maplibre_load_ms', 'cold')):
            if phase == only:
                value = load.get(field)
                judge(name, label, value / 1000 if number(value) else None, 's')
    return problems, f'{len(lines)} measurements within budget', *lines


def static_sources(root, roots):
    """(the source files and packages `roots` import statically, directly or not; problems)."""
    base = (root / ENTRY_SOURCE).parent
    pending, seen, packages, problems = list(roots), set(), set(), []
    while pending:
        file = pending.pop().resolve()
        if file in seen:
            continue
        seen.add(file)
        try:
            source = blank_comments(file.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            problems.append((f'cannot read the source {file.name}', None))
            continue
        for clause, name in IMPORT.findall(source):
            members = re.fullmatch(r'\{(.*)\}\s*from\s*', clause or '', re.S)
            if members and all(m.strip().startswith('type ') for m in members[1].split(',') if m.strip()):
                continue
            name = name.split('?')[0]
            if not name.startswith('.'):
                packages.add(name)
                continue
            target = file.parent / name
            found = next((c for c in (target, *(Path(f'{target}{e}') for e in ('.ts', '.tsx', '.js', '.mjs')),
                                      target / 'index.ts', target / 'index.tsx') if c.is_file()), None)
            if found is None:
                problems.append((f'{file.name} imports {name}, which is not a file', None))
            elif found.suffix in ('.ts', '.tsx', '.js', '.mjs'):
                pending.append(found)
    base = base.resolve()
    return {f.relative_to(base).as_posix() for f in seen if f.is_relative_to(base)}, packages, problems


class Preloads(HTMLParser):
    """The hrefs index.html asks the browser to preload as modules."""
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == 'link' and 'modulepreload' in (values.get('rel') or '').split():
            self.hrefs.append(values.get('href') or '')


def gzipped(path):
    return len(gzip.compress(path.read_bytes(), 9, mtime=0))


def check_bundle_budget(root, web, initial_limit, startup_limit):
    directory = Path(web).resolve() if web else root / WEB
    manifest, wrong = read_json(directory / '.vite/manifest.json')
    if wrong or not isinstance(manifest, dict):
        return [(f'no Vite manifest at {directory / ".vite/manifest.json"} (build with build.manifest): '
                 f'{wrong or "not an object"}', None)], ''
    if not all(isinstance(c, dict) and isinstance(c.get('file'), str) and isinstance(c.get('imports', []), list)
               for c in manifest.values()):
        return [('the Vite manifest has a chunk without a file or with imports that are not a list', None)], ''
    entries = [key for key, chunk in manifest.items() if chunk.get('isEntry')]
    if not entries:
        return [('the Vite manifest names no entry chunk', None)], ''
    page = Preloads()
    try:
        page.feed((directory / 'index.html').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return [('the built index.html cannot be read', None)], ''
    problems, lines, seen, totals = [], [], set(), {'entry': 0, 'preloaded': 0}
    # The entry's closure is walked first, so a file the entry imports counts as initial even when it is preloaded too.
    pending = [(key, 'entry') for key in entries]
    for href in page.hrefs:
        path = urlsplit(href).path
        # The 478 KiB baseline is the entry script as transferred; MapLibre's worker file was not in it, so it is
        # listed here and left out of the total.
        if path.rsplit('/', 1)[-1] == WORKER:
            try:
                size = gzipped(directory / 'assets' / WORKER)
                lines.append(f'js_file not counted, as in the baseline: assets/{WORKER}, {size} bytes gzip')
            except OSError:
                problems.append((f'preloaded file assets/{WORKER} cannot be read', None))
            continue
        key = next((k for k, c in manifest.items() if path == c['file'] or path.endswith('/' + c['file'])), None)
        if key is None:
            problems.append((f'index.html preloads {clip(href, 100)}, which the manifest does not describe', None))
        else:
            pending.append((key, 'preloaded'))
    while pending:
        key, why = pending.pop(0)
        if key in seen:
            continue
        seen.add(key)
        chunk = manifest.get(key)
        if chunk is None:
            problems.append((f'the manifest imports {clip(key, 100)}, which it does not describe', None))
            continue
        imports = [(name, why) for name in chunk.get('imports', [])]
        pending = imports + pending if why == 'entry' else pending + imports
        named = ' '.join(str(v) for v in (key, chunk.get('src', ''), chunk.get('name', '')))
        if PRIVATE_CHUNK.search(named):
            problems.append((f'private chunk {clip(key, 100)} is downloaded at startup', None))
        if chunk['file'].endswith(('.js', '.mjs')):
            try:
                size = gzipped(directory / chunk['file'])
            except OSError:
                problems.append((f'built file {clip(chunk["file"], 100)} cannot be read', None))
                continue
            totals[why] += size
            lines.append(f'js_file counted ({why}): {chunk["file"]}, {size} bytes gzip')
    if not totals['entry']:
        problems.append(('the entry has no JavaScript', None))
    # A module bundled into a chunk has no manifest row of its own, so the sources say what each chunk holds.
    web_source = (root / ENTRY_SOURCE).parent.parent
    roots = [root / ENTRY_SOURCE] + [web_source / str(manifest[k]['src']) for k in sorted(seen)
                                     if k in manifest and str(manifest[k].get('src', '')).startswith('src/')]
    sources, packages, unreadable = static_sources(root, roots)
    problems += unreadable
    problems += [(f'startup code imports private {name} statically', None) for name in sorted(sources)
                 if PRIVATE_SOURCE.fullmatch(name)]
    problems += [(f'startup code imports {name} statically', None) for name in sorted(packages)
                 if name.startswith('terra-draw')]
    # The workspace (and MapLibre with it) is asked for at once; leaving its preload out must not hide its size.
    if WORKSPACE not in sources and not any(manifest.get(k, {}).get('src') == f'src/{WORKSPACE}' for k in seen):
        problems.append((f'{WORKSPACE} is neither imported by the entry nor preloaded, so it is not counted', None))
    for name, size, limit in (('initial_js_compressed', totals['entry'], initial_limit),
                              ('startup_js_compressed', totals['entry'] + totals['preloaded'], startup_limit)):
        measured = size / 1024
        if measured > limit:
            problems.append((f'{name} is {measured:.1f} KiB, over {limit} KiB', None))
        lines.append(f'{name}: measured {measured:.1f} KiB, budget {limit} KiB, run {directory.name} build')
    return problems, f'{len(seen)} chunks downloaded at startup, no private module', *lines


def check_contract_in_place(root):
    document, wrong = read_json(root / CONTRACT)
    try:
        paths, schemas = document['paths'], document['components']['schemas']
        bootstrap = schemas['ReleaseBootstrap']
        answered = paths[BOOTSTRAP_PATH]['get']['responses']['200']['content']['application/json']['schema']
        shape = set(bootstrap['properties'])
    except (KeyError, TypeError):
        return [(f'{CONTRACT} has no {BOOTSTRAP_PATH} answered by ReleaseBootstrap'
                 f'{": " + wrong if wrong else ""}', None)], ''
    problems = [(f'the contract has a v2 path {clip(p, 100)}', None) for p in paths if re.search(r'/v2(?:/|$)', p)]
    if answered != {'$ref': '#/components/schemas/ReleaseBootstrap'}:
        problems.append(('the bootstrap path does not answer with ReleaseBootstrap', None))
    problems += [(f'second bootstrap path {clip(p, 100)}', None) for p in paths
                 if p.endswith('bootstrap') and p != BOOTSTRAP_PATH]
    problems += [(f'second bootstrap shape {clip(n, 100)}', None) for n, s in schemas.items()
                 if n != 'ReleaseBootstrap' and (re.search('bootstrap|startup', n, re.I)
                                                 or isinstance(s, dict) and set(s.get('properties', {})) == shape)]

    def source(path):
        try:
            return re.sub(r'(?m)^\s*//.*$', '', (root / path).read_text(encoding='utf-8'))
        except OSError:
            problems.append((f'{path} cannot be read', None))
            return None

    pool = source('internal/releasepool/http.go')
    for name, mark in (('v1/context', 'protocol+"/context"'), ('v1/sets/', 'parts[1] != "sets"')):
        if pool is not None and mark not in pool:
            problems.append((f'{name} is no longer served by internal/releasepool/http.go', None))
    for path in ('internal/nationalrelease/server.go', 'internal/regionalmap/regional.go',
                 'internal/releasestartup/start.go'):
        server = source(path)
        if server is not None and '"v1/", public)' not in server:
            problems.append((f'{path} no longer mounts v1/', None))
    guards = source('internal/releasebootstrap/bootstrap_test.go')
    problems += [(f'the Go guard {g[5:-1]} is gone', None) for g in GO_GUARDS if guards is not None and g not in guards]
    return problems, ('one bootstrap schema, no v2 path, v1/context and v1/sets/ served; the three servers are held to '
                      'the schema by the Go tests in internal/releasebootstrap')


def phase3(root, run, report=None, web=None):
    loaded = []
    limits, exceptions, bad_budgets = load_budgets(root)

    def runs():
        if not loaded:
            loaded.append(load_report(report, run, root))
        return loaded[0]

    def on_report(check, *needed):
        def checked():
            found, problems = runs()
            if problems or bad_budgets and needed:
                return problems + (bad_budgets if needed else []), ''
            return check(found, *(value() for value in needed))
        return checked

    def bundle():
        names = ('initial_js_compressed', 'startup_js_compressed')
        if any(name not in limits for name in names):
            return bad_budgets, ''
        return check_bundle_budget(root, web, *(limits[name] for name in names))

    return [('single_round_trip', on_report(check_single_round_trip, lambda: limits['serial_requests_before_map'])),
            ('no_double_download', on_report(check_no_double_download,
                                             lambda: limits['asset_bytes_downloaded_twice'])),
            ('compressed', on_report(check_compressed, lambda: exceptions)),
            ('budgets', on_report(check_budgets, lambda: limits)),
            ('bundle_budget', bundle),
            ('contract_in_place', lambda: check_contract_in_place(root))]


PHASE4_WEB = 'apps/web'
PHASE4_SOURCE = 'apps/web/src'
READER = ROOT / 'scripts/testing/liquid_glass_source.mjs'
# Which phase builds each component the interaction map names (Phase4_MapShell/plan.md section 2; phases 5 to 7).
THIS_PHASE = ('Shell', 'ControlCluster', 'KeyboardHelp', 'LayersSheet', 'WhatsHere', 'PlaceCard', 'InThisView')
LATER_PHASES = {'Omnibox': 5, 'PinCard': 5, 'Directions': 6, 'Studio': 7, 'AccountMenu': 7}
# A component may take a name from its own file and what that file imports, or from those that hold the shell,
# its sheet and its keyboard dialog, where the list of what is in view and the pin at the centre are.
SHELL_FILES = ('shell/Shell.tsx', 'shell/Levels.tsx', 'shell/KeyboardHelp.tsx')
# A target the plan replaced: (component, name) -> (the name that must be there instead, why). Stale once it is built.
TARGET_EXCEPTIONS = {
    ('Shell', 'Skip to details'): ('Skip to panel', 'plan.md section 5 names the skip link to the sheet "Skip to panel"'),
    ('Shell', 'Skip to map controls'): ('Skip to search', 'plan.md section 5 has three skip links, none to the controls'),
}
# (file, property, value) -> why. Stale once no declaration matches.
TOKEN_EXCEPTIONS = {
    ('apps/web/src/shell/shell.css', 'animation', 'location-pulse 2s var(--ease-out) infinite'):
        'the package has no token for the period of a repeating pulse',
}
# The floating parts of the shell that may be glass, as (file under src, class). A sheet header is inside the package.
GLASS_PLACES = (('search/BarFrame.tsx', 'search-bar'), ('shell/Shell.tsx', 'map-toast'),
                ('shell/ControlCluster.tsx', 'map-controls'),
                ('studio/StudioRail.tsx', 'studio-rail'))
GLASS_LIMIT = 4
COPY = 'A good map starts'
OLD_FILES = ('Workspace.tsx', 'style.css', 'workspace.css')
TITLE = 'labouffe Maps'
MOUNTED = {  # sheet level -> panels of phases 5 to 7. Search is no level of the sheet: the bar over the map holds it.
    'place': ('FoundPlaceCard',), 'pin-code': ('PinLevel',),
    'directions': ('DirectionsLevel',), 'account': ('Account', 'YourPlaces', 'SavedRoutes'),
    'studio': ('RoadPanel', 'AreaStudio', 'RelationsPanel', 'AnalysisPanel')}
EVIDENCE = 'phase4-evidence*.json'
EVIDENCE_FORMAT = 'maps-phase4-evidence-v1'
# What a run's report.json must have hashed, as it is today, for its evidence to be about this build.
BOUND_TREE, BOUND_FILES = 'apps/web/src/', ('tests/e2e/mapexperience/shell.spec.ts',)
NAMED_FILES = 3
STATES = ('home', 'place', 'pin', 'layers')
THEMES = ('light', 'dark')
FRAME_FLOOR, FRAME_MARGIN = 55, 3
NAMED_COLOURS = frozenset('''aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue
blueviolet brown burlywood cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan
darkgoldenrod darkgray darkgreen darkgrey darkkhaki darkmagenta darkolivegreen darkorange darkorchid darkred darksalmon
darkseagreen darkslateblue darkslategray darkslategrey darkturquoise darkviolet deeppink deepskyblue dimgray dimgrey
dodgerblue firebrick floralwhite forestgreen fuchsia gainsboro ghostwhite gold goldenrod gray green greenyellow grey
honeydew hotpink indianred indigo ivory khaki lavender lavenderblush lawngreen lemonchiffon lightblue lightcoral
lightcyan lightgoldenrodyellow lightgray lightgreen lightgrey lightpink lightsalmon lightseagreen lightskyblue
lightslategray lightslategrey lightsteelblue lightyellow lime limegreen linen magenta maroon mediumaquamarine mediumblue
mediumorchid mediumpurple mediumseagreen mediumslateblue mediumspringgreen mediumturquoise mediumvioletred midnightblue
mintcream mistyrose moccasin navajowhite navy oldlace olive olivedrab orange orangered orchid palegoldenrod palegreen
paleturquoise palevioletred papayawhip peachpuff peru pink plum powderblue purple rebeccapurple red rosybrown royalblue
saddlebrown salmon sandybrown seagreen seashell sienna silver skyblue slateblue slategray slategrey snow springgreen
steelblue tan teal thistle tomato turquoise violet wheat white whitesmoke yellow yellowgreen'''.split())
COLOUR_PROPERTY = re.compile(r'--.+|color|background(-color|-image)?|border(-(top|right|bottom|left|block|inline)'
                             r'(-(start|end))?)?(-color)?|outline(-color)?|box-shadow|text-shadow|fill|stroke|'
                             r'caret-color|accent-color|column-rule(-color)?|text-decoration(-color)?|scrollbar-color')
RADIUS_PROPERTY = re.compile(r'border(-[a-z]+){0,2}-radius')
TOKEN_PROPERTY = re.compile(f'{COLOUR_PROPERTY.pattern}|{RADIUS_PROPERTY.pattern}|(-webkit-)?backdrop-filter|filter|'
                            r'(transition|animation)(-.+)?')


def split_top(value, separator):
    """`value` cut at `separator` (a space or a comma) outside every parenthesis and bracket."""
    parts, depth, current = [], 0, ''
    for c in value:
        depth += (c in '([') - (c in ')]')
        if depth == 0 and (c == separator or separator == ' ' and c.isspace()):
            parts.append(current)
            current = ''
        else:
            current += c
    return [p.strip() for p in parts + [current] if p.strip()]


def track_count(value):
    count = 0
    for part in split_top(value, ' '):
        repeat = re.fullmatch(r'repeat\(\s*([^,]+?)\s*,(.*)\)', part, re.S)
        if repeat:
            count += int(repeat[1]) * track_count(repeat[2]) if repeat[1].isdigit() else 0
        elif not part.startswith('[') and part != 'none':
            count += 1
    return count


def columns_of(name, value):
    """The column track list a grid declaration gives, or ''."""
    if name == 'grid-template-columns':
        return value
    if name in ('grid-template', 'grid'):
        sides = split_top(value, '/')
        return sides[1] if len(sides) == 2 else ''
    return ''


def maps_css(root):
    """([(path, declarations)], problems) for every stylesheet of Maps."""
    found, problems = [], []
    for file in sorted((root / PHASE4_SOURCE).rglob('*.css')):
        name = file.relative_to(root).as_posix()
        try:
            found.append((name, css_declarations(file.read_text(encoding='utf-8'))))
        except (OSError, ValueError) as error:
            problems.append((f'cannot read the stylesheet: {type(error).__name__}', name))
    if not found and not problems:
        problems.append((f'there is no stylesheet under {PHASE4_SOURCE}', None))
    return found, problems


def read_sources(root, run):
    """({path under src: facts}, problems) from liquid_glass_source.mjs."""
    try:
        result = run(['node', str(READER), str(root)], root)
        if result.returncode != 0:
            return {}, [(f'liquid_glass_source.mjs exited {result.returncode}: {clip(result.stderr, 300)}', None)]
        return json.loads(result.stdout), []
    except FileNotFoundError:
        return {}, [('node was not found', None)]
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        return {}, [(f'liquid_glass_source.mjs gave no answer: {clip(error, 200)}', None)]


def fixed_part(pattern):
    return ''.join(part for part in pattern if part is not None).strip()


def has_name(facts, files, wanted):
    """Whether one of `files` has an element named `wanted`; a computed name counts by its written-out part."""
    return any(row['literal'] == wanted or any(fixed_part(p) == wanted for p in row['patterns'])
               for file in files for row in facts.get(file, {}).get('names', []))


def component_targets(document):
    """[(component, accessible name, row)] for every map row that names a new home, and the rows that are removed."""
    moved, removed, problems = [], [], []
    for group in ('ui', 'selectors'):
        rows, bad = rows_of(document, group)
        problems += bad
        for subject, row in rows:
            target = row.get('target')
            if target == 'removed':
                removed.append((subject, row))
            elif isinstance(target, dict):
                if target_problem(target, group):
                    problems.append(('a target is not {component, accessible_name}', subject))
                else:
                    moved.append((target['component'], target['accessible_name'], subject))
    return moved, removed, problems


def check_targets_realised(document, facts):
    moved, removed, problems = component_targets(document)
    everywhere, pending, built, excepted = list(facts), {}, 0, set()
    for component, name, subject in moved:
        if component in LATER_PHASES:
            pending.setdefault(component, set()).add(name)
            continue
        if component not in THIS_PHASE:
            problems.append((f'{clip(component, 40)} belongs to no known phase', subject))
            continue
        own = f'shell/{component}.tsx'
        if own not in facts:
            problems.append((f'{component} is not built: no {own}', name))
            continue
        files = (own, *facts[own]['imports'], *SHELL_FILES)
        found = has_name(facts, files, name)
        if (component, name) in TARGET_EXCEPTIONS:
            excepted.add((component, name))
            instead = TARGET_EXCEPTIONS[component, name][0]
            if found:
                problems.append((f'the exception for {component} "{name}" no longer applies: the name is built', None))
            elif not has_name(facts, files, instead):
                problems.append((f'{component} has neither "{name}" nor its replacement "{instead}"', subject))
        elif found:
            built += 1
        else:
            problems.append((f'{component} has no element named "{name}"', subject))
    problems += [(f'the exception for {c} "{n}" no longer applies: the map has no such target', None)
                 for c, n in TARGET_EXCEPTIONS if (c, n) not in excepted and f'shell/{c}.tsx' in facts]
    for subject, row in removed:
        literal = row.get('literal')
        if not filled(literal):
            problems.append(('a removed row has no written-out name to look for', subject))
        elif has_name(facts, everywhere, literal) or any(literal in s for f in facts.values() for s in f['strings']):
            problems.append((f'the removed name "{clip(literal, 80)}" is still in the source', subject))
    lines = [f'pending, phase {LATER_PHASES[c]}: {c}, {len(n)} names, not checked' for c, n in sorted(pending.items())]
    lines += [f'exception: {c} "{n}" is "{i}": {why}' for (c, n), (i, why) in TARGET_EXCEPTIONS.items()
              if (c, n) in excepted]
    return problems, f'{built} targets built, {len(removed)} removed names gone', *lines


def check_old_layout_gone(root, facts):
    problems = [(f'{file.relative_to(root).as_posix()} still exists', None)
                for name in OLD_FILES for file in sorted((root / PHASE4_SOURCE).rglob(name))]
    problems += [(f'the placeholder copy "{COPY}" is still written', name)
                 for name, found in facts.items() if any(COPY in s for s in found['strings'])]
    sheets, bad = maps_css(root)
    for name, declarations in sheets:
        for _, selectors, prop, value in declarations:
            if track_count(columns_of(prop, value)) >= 3:
                problems.append((f'a grid with three or more columns: {clip(value, 80)}',
                                 f'{name} {clip(",".join(selectors), 60)}'))
    return problems + bad, f'no old layout file, no placeholder copy, no three-column grid in {len(sheets)} stylesheets'


def token_violations(prop, value, tokens):
    """What one declaration writes out itself instead of naming a package token."""
    bare = re.sub(r'url\([^)]*\)|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', ' ', value)
    bare = re.sub(r'\s*!important$', '', bare.strip())
    words = re.sub(r'--[\w-]+', ' ', bare)
    found = []
    if re.search(r'#[0-9a-fA-F]{3,8}\b|(?<![\w-])(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(', words) or (
            COLOUR_PROPERTY.fullmatch(prop)
            and any(w.lower() in NAMED_COLOURS for w in re.findall(r'(?<![\w-])[a-zA-Z]+(?![\w(-])', words))):
        found.append('literal colour')
    plain = re.compile(r'var\(\s*--[\w-]+\s*\)|none|inherit|initial|unset')
    if prop == 'box-shadow' and not all(plain.fullmatch(p) for p in split_top(bare, ',')):
        found.append('literal box-shadow')
    if prop.endswith('backdrop-filter') and not plain.fullmatch(bare):
        found.append('literal backdrop-filter')
    if RADIUS_PROPERTY.fullmatch(prop) and not all(plain.fullmatch(p) or p in ('0', '50%')
                                                   for p in split_top(bare.replace('/', ' '), ' ')):
        found.append('literal border-radius')
    if any(float(n) for n in re.findall(r'(?<![\w.-])(\d*\.?\d+)m?s(?![\w-])', words)):
        found.append('literal duration')
    if TOKEN_PROPERTY.fullmatch(prop):
        found += [f'{n} is not a package token' for n in re.findall(r'var\(\s*(--[\w-]+)', bare) if n not in tokens]
    return found


def package_tokens(root):
    tokens, problems = set(), []
    for file in STYLESHEETS:
        try:
            tokens |= {d[2] for d in css_declarations((root / PACKAGE / file).read_text(encoding='utf-8'))
                       if d[2].startswith('--')}
        except (OSError, ValueError) as error:
            problems.append((f'{PACKAGE}/{file} cannot be read: {type(error).__name__}', None))
    return tokens, problems


def check_tokens_only_from_package(root):
    tokens, problems = package_tokens(root)
    sheets, bad = maps_css(root)
    problems += bad
    used, judged = set(), 0
    for name, declarations in sheets:
        for _, selectors, prop, value in declarations:
            judged += 1
            wrong = token_violations(prop.lower(), value, tokens)
            if not wrong:
                continue
            if (name, prop, value) in TOKEN_EXCEPTIONS:
                used.add((name, prop, value))
            else:
                problems += [(w, f'{name} {clip(",".join(selectors), 60)} {{{prop}:{clip(value, 60)}}}') for w in wrong]
    problems += [(f'the exception for {name} {prop}:{value} no longer applies', None)
                 for name, prop, value in TOKEN_EXCEPTIONS if (name, prop, value) not in used]
    lines = [f'exception: {name} {prop}: {why}' for (name, prop, _), why in TOKEN_EXCEPTIONS.items()]
    return problems, f'{judged} declarations in {len(sheets)} stylesheets name package tokens', *lines


def check_glass_roles(root, facts):
    problems, placed = [], set()
    for name, found in facts.items():
        for use in found['glass']:
            variants = use['variants']
            if variants and not any(v.startswith('glass') for v in variants):
                continue
            place = next((p for p in GLASS_PLACES if p[0] == name and p[1] in use['classes']), None)
            if not variants:
                problems.append((f'{use["what"]} has a variant that is not written out', name))
            elif place:
                placed.add(place)
            elif not (use['what'] in ('ContextMenu', 'ToastRegion') and name.startswith('shell/')):
                problems.append((f'{use["what"]} is glass outside the shell\'s floating parts',
                                 f'{name} {" ".join(use["classes"])}'.strip()))
    sheets, bad = maps_css(root)
    problems += bad
    problems += [('Maps CSS makes its own glass with backdrop-filter', f'{name} {clip(",".join(selectors), 60)}')
                 for name, declarations in sheets for _, selectors, prop, value in declarations
                 if prop.lower().endswith('backdrop-filter') and not re.fullmatch(r'none(\s*!important)?', value)]
    return problems, f'glass only on {", ".join(sorted(p[1] for p in placed)) or "nothing"} (and the package\'s sheet)'


def check_rebuild_in_source(facts):
    effects = facts.get('map/useMapInstance.ts', {}).get('map_effects', [])
    if not effects:
        return [('map/useMapInstance.ts has no effect that constructs the map', None)]
    return [('theme is a dependency of the effect that constructs the map, so a theme change rebuilds it', None)
            for names in effects if 'theme' in names or '(no dependency list)' in names]


class Titles(HTMLParser):
    """The <title> of a page, and every text and attribute value in it."""
    def __init__(self):
        super().__init__()
        self.title, self.texts, self.inside = '', [], False

    def handle_starttag(self, tag, attrs):
        self.inside = tag == 'title'
        self.texts += [value for _, value in attrs if value]

    def handle_endtag(self, tag):
        self.inside = False

    def handle_data(self, data):
        self.texts.append(data)
        if self.inside:
            self.title += data


def check_brand_renamed(root, facts):
    problems, pages = [], sorted((root / PHASE4_WEB).glob('*.html'))
    index = root / PHASE4_WEB / 'index.html'
    if index not in pages:
        problems.append((f'{PHASE4_WEB}/index.html does not exist', None))
    for page in pages:
        parsed = Titles()
        try:
            parsed.feed(page.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            problems.append(('the page cannot be read', page.name))
            continue
        if page == index and parsed.title.strip() != TITLE:
            problems.append((f'the title of index.html is "{clip(parsed.title, 60)}", not "{TITLE}"', None))
        problems += [('the page still says "Atlas"', f'{page.name}: {clip(t, 60)}')
                     for t in parsed.texts if 'atlas' in t.lower()]
    problems += [('the source still says "Atlas"', f'{name}: {clip(s, 60)}')
                 for name, found in facts.items() for s in found['strings'] if 'atlas' in s.lower()]
    return problems, f'the title is {TITLE} and no page or JSX text says Atlas'


def check_panels_rehoused(facts):
    levels = facts.get('shell/Levels.tsx')
    if not levels:
        return [('shell/Levels.tsx does not exist', None)], ''
    problems = []
    if not any('Levels' in found['tags'] for name, found in facts.items() if name == 'shell/Shell.tsx'):
        problems.append(('the shell does not render the sheet levels', None))
    if 'Sheet' not in levels['tags']:
        problems.append(('shell/Levels.tsx renders no Sheet', None))
    for level, panels in MOUNTED.items():
        inside = {tag for p in levels['panels'] if p['level'] == level for tag in p['renders']}
        problems += [(f'{panel} is not mounted in the {level} level', None) for panel in panels if panel not in inside]
    return problems, f'{sum(map(len, MOUNTED.values()))} panels of phases 5 to 7 are mounted in sheet levels'


def count(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def bound_hashes(root):
    """{path: sha256} of every source file evidence depends on. Hidden files are the desktop's, not the build's."""
    files = [f for f in (root / BOUND_TREE).rglob('*') if f.is_file() and not f.name.startswith('.')]
    files += [root / name for name in BOUND_FILES if (root / name).is_file()]
    return {f.relative_to(root).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest() for f in files}


def run_problems(root, directory):
    """Why the run in `directory` does not speak for today's source."""
    report, wrong = read_json(Path(directory) / 'report.json')
    if wrong or not isinstance(report, dict):
        return [(f'--evidence is not a map run directory with a report.json: {wrong or "not an object"}', None)]
    problems = []
    if report.get('status') != 'passed':
        problems.append((f'the run did not pass: its status is {clip(report.get("status"), 40)}', None))
    inputs = report.get('inputs_sha256')
    if not isinstance(inputs, dict):
        return problems + [('report.json has no inputs_sha256', None)]
    listed = {name: digest for name, digest in inputs.items()
              if (name.startswith(BOUND_TREE) or name in BOUND_FILES) and not Path(name).name.startswith('.')}
    today = bound_hashes(root)
    for what, names in (('are not among the run\'s inputs', set(today) - set(listed)),
                        ('were in the run and are gone', set(listed) - set(today)),
                        ('changed since the run', {n for n in set(today) & set(listed) if today[n] != listed[n]})):
        if names:
            more = f' and {len(names) - NAMED_FILES} more' if len(names) > NAMED_FILES else ''
            problems.append((f'source files {what}: {", ".join(sorted(names)[:NAMED_FILES])}{more}', None))
    problems += [(f'{name} does not exist', None) for name in BOUND_FILES if name not in today]
    return problems


def load_evidence(root, directory):
    """({(project, state, theme): record}, {project: [theme switch]}, problems) from the browser tests' files under one
    passed run of the current source."""
    needed = f'{EVIDENCE} written by tests/e2e/mapexperience/shell.spec.ts (--evidence DIR)'
    files = sorted(Path(directory).rglob(EVIDENCE)) if directory else []
    bound = run_problems(root, directory) if directory else []
    if not files:
        return {}, {}, bound + [(f'missing evidence: needs {needed}', None)]
    records, switches, problems = {}, {}, bound
    for file in files:
        document, wrong = read_json(file)
        if wrong or not isinstance(document, dict) or document.get('format') != EVIDENCE_FORMAT \
                or document.get('project') not in BROWSERS or not isinstance(document.get('states', []), list):
            problems.append((wrong or f'not a {EVIDENCE_FORMAT} file of a known project', file.name))
            continue
        project = document['project']
        if 'theme_switch' in document:
            switches.setdefault(project, []).append(document['theme_switch'])
        for record in document.get('states', []):
            key = (project, record.get('state'), record.get('theme')) if isinstance(record, dict) else None
            if not key or key[1] not in STATES or key[2] not in THEMES:
                problems.append(('a record is not of a known state and theme', file.name))
            elif key in records:
                problems.append(('a state is recorded twice: give the gate one run', ' '.join(key)))
            else:
                records[key] = record
    problems += [(f'missing evidence: no record of this state in {needed}', f'{p} {s} {t}')
                 for p in BROWSERS for s in STATES for t in THEMES if (p, s, t) not in records]
    return records, switches, problems


def check_glass_budget(records):
    problems = []
    for key, record in records.items():
        glass = record.get('glass')
        if not count(glass) or not glass:
            problems.append(('no glass surface was counted, so nothing was measured', ' '.join(key)))
        elif glass > GLASS_LIMIT:
            problems.append((f'{glass} elements have a backdrop-filter, over {GLASS_LIMIT}', ' '.join(key)))
    highest = max((r.get('glass') for r in records.values() if count(r.get('glass'))), default=0)
    return problems, f'at most {highest} glass surfaces in {len(records)} captured states'


def check_theme_switches(switches):
    problems = []
    for project in BROWSERS:
        found = switches.get(project, [])
        if not found:
            problems.append(('missing evidence: no theme_switch record', project))
        for switch in found:
            before = switch.get('contexts_before') if isinstance(switch, dict) else None
            after = switch.get('contexts_after') if isinstance(switch, dict) else None
            if not count(before) or not before or not count(after):
                problems.append(('the theme_switch record counts no WebGL context', project))
            elif after != before:
                problems.append((f'a theme switch took the WebGL contexts from {before} to {after}', project))
    return problems


def check_a11y_clean(records):
    problems = []
    for key, record in records.items():
        axe = record.get('axe')
        if not isinstance(axe, dict) or not filled(axe.get('version')) or not isinstance(axe.get('violations'), list):
            problems.append(('axe-core was not run', ' '.join(key)))
            continue
        for found in axe['violations']:
            impact = found.get('impact') if isinstance(found, dict) else None
            if impact not in ('minor', 'moderate'):
                problems.append((f'{clip(impact, 20)} axe violation '
                                 f'{clip(found.get("rule") if isinstance(found, dict) else found, 60)}', ' '.join(key)))
    return problems, f'no serious or critical axe-core violation in {len(records)} captured states'


def check_no_page_scroll(records):
    problems = []
    for key, record in records.items():
        scroll = record.get('scroll')
        names = ('scroll_width', 'scroll_height', 'inner_width', 'inner_height')
        if not isinstance(scroll, dict) or not all(count(scroll.get(n)) and scroll[n] for n in names):
            problems.append(('the scroll sizes were not recorded', ' '.join(key)))
            continue
        for side, size in (('width', 'inner_width'), ('height', 'inner_height')):
            over_by = scroll[f'scroll_{side}'] - scroll[size]
            if over_by > 0:
                problems.append((f'the page scrolls {over_by} px in {side}', ' '.join(key)))
    return problems, f'no page scroll in {len(records)} captured states on {len(BROWSERS)} browsers'


def frame_build_problems(root, run, measured):
    """ux_baseline records the commit of the tree it ran from: apps/web must be that commit's, and it must have been clean."""
    provenance = measured['provenance'] if isinstance(measured.get('provenance'), dict) else {}
    commit = provenance.get('git_commit')
    if not isinstance(commit, str) or not re.fullmatch(r'[0-9a-f]{40}', commit):
        return [('the frame report names no commit', None)]
    clean = provenance.get('git_dirty') is False
    if not clean:
        return [('the frame report was recorded from a tree with uncommitted changes', None)]
    try:
        changed = run(['git', 'diff', '--quiet', commit, '--', PHASE4_WEB], root)
        added = run(['git', 'ls-files', '--others', '--exclude-standard', '--', PHASE4_WEB], root)
    except (OSError, subprocess.SubprocessError) as error:
        return [(f'git could not compare the frame report\'s commit: {clip(error, 200)}', None)]
    if changed.returncode or added.returncode or added.stdout.strip():
        return [(f'{PHASE4_WEB} is not what it was at the frame report\'s commit {commit[:12]}', None)]
    return []


def check_frame_floor(root, run, report):
    needed = 'needs the report.json ux_baseline.mjs recorded for this build (--report FILE)'
    if report is None:
        return [(f'missing evidence: {needed}', None)], ''
    _, problems = load_report(report, run, root)
    if problems:
        return [(f'{kind}; {needed}', subject) for kind, subject in problems], ''
    measured, _ = read_json(Path(report))
    baseline, wrong = read_json(root / BASELINE)

    def pan(document):
        found = document['frame_rate']
        gesture = found['gestures']['pan']
        if found['browser'] != BROWSERS[0] or gesture['ok'] is not True or not number(gesture['fps']) \
                or re.search(r'swiftshader|llvmpipe|software|unavailable|not measured', found['renderer'], re.I):
            raise KeyError
        return gesture['fps']

    values = []
    for name, document in ((BASELINE, baseline), ('the report', measured)):
        try:
            values.append(pan(document))
        except (KeyError, TypeError):
            return [(f'{name} has no hardware {BROWSERS[0]} pan frame rate{": " + wrong if wrong else ""}', None)], ''
    if measured == baseline:
        return [(f'the report is the phase 1 baseline, not a new measurement; {needed}', None)], ''
    unbound = frame_build_problems(root, run, measured)
    if unbound:
        return unbound, ''
    before, now = values
    floor = max(FRAME_FLOOR, before - FRAME_MARGIN)
    line = f'frame_floor: desktop pan {now:.1f} fps, floor {floor:.1f} fps (baseline {before:.1f})'
    tied = (f'frame report: recorded from commit {measured["provenance"]["git_commit"][:12]}, whose apps/web is today\'s; '
            'it does not record what the site served')
    return ([] if now >= floor else [(f'the pan runs at {now:.1f} fps, under {floor:.1f}', None)]), line, tied


def phase4(root, run, report=None, evidence=None):
    document, wrong = read_json(root / MAP)
    cache = {}

    def once(name, make):
        if name not in cache:
            cache[name] = make()
        return cache[name]

    def on_source(check, *needs):
        def checked():
            facts, problems = once('facts', lambda: read_sources(root, run))
            return (problems, '') if problems else check(*needs, facts)
        return checked

    def on_evidence(check, pick=0):
        def checked():
            found = once('evidence', lambda: load_evidence(root, evidence))
            problems, summary, *lines = check(found[pick])
            return found[2] + problems, summary, *lines
        return checked

    def targets():
        if wrong:
            return [(f'cannot read {MAP}: {wrong}', None)], ''
        return on_source(check_targets_realised, document)()

    def rebuild():
        facts, unread = once('facts', lambda: read_sources(root, run))
        _, switches, missing = once('evidence', lambda: load_evidence(root, evidence))
        problems = unread or check_rebuild_in_source(facts)
        # A missing state is not this check's matter; an unreadable or absent file is.
        problems += [m for m in missing if not m[0].startswith('missing evidence: no record')]
        return problems + check_theme_switches(switches), 'theme is not a construction dependency and no switch made a context'

    return [('targets_realised', targets),
            ('old_layout_gone', on_source(check_old_layout_gone, root)),
            ('tokens_only_from_package', lambda: check_tokens_only_from_package(root)),
            ('glass_roles', on_source(check_glass_roles, root)),
            ('glass_budget', on_evidence(check_glass_budget)),
            ('no_rebuild_on_theme', rebuild),
            ('frame_floor', lambda: check_frame_floor(root, run, report)),
            ('brand_renamed', on_source(check_brand_renamed, root)),
            ('a11y_clean', on_evidence(check_a11y_clean)),
            ('panels_rehoused', on_source(check_panels_rehoused)),
            ('no_page_scroll', on_evidence(check_no_page_scroll))]


def phase8(root, run, bundle=None):
    """The checks of the map's look (map_style.py)."""
    spec = importlib.util.spec_from_file_location('map_style', Path(__file__).with_name('map_style.py'))
    map_style = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(map_style)
    return map_style.checks(root, bundle)


PHASES = {'phase1': phase1, 'phase2': phase2, 'phase3': phase3, 'phase4': phase4, 'phase8': phase8}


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
    parser.add_argument('--package', help='phase2: a built packages/labouffe-ui directory instead of the pinned one')
    parser.add_argument('--labouffe', help=f'phase2: a FoodDeliveryAppUI checkout whose {REVIEWED} must be the pin')
    parser.add_argument('--report', help='phase3, phase4: the report.json ux_baseline.mjs wrote on staging')
    parser.add_argument('--evidence', help=f'phase4: a passed map run directory (report.json) holding the {EVIDENCE} files')
    parser.add_argument('--web', help=f'phase3: the built web output, default {WEB}')
    parser.add_argument('--bundle', help='phase8: an asset bundle directory instead of the layers of build.py')
    args = parser.parse_args(argv)
    if args.phase not in PHASES:
        print(f"FAIL: {clip(args.phase, 40)} is not implemented; implemented: {', '.join(PHASES)}")
        return 2
    failed = 0
    options = {'phase2': (args.package, args.labouffe), 'phase3': (args.report, args.web),
               'phase4': (args.report, args.evidence),
               'phase8': (args.bundle,)}.get(args.phase, ())
    checks = PHASES[args.phase](root, run, *options)
    for name, check in checks:
        try:
            problems, summary, *lines = check()
        except Exception as error:  # a defect in a check must not hide the checks after it
            problems, summary = [(f'the check crashed: {type(error).__name__}: {clip(error, 200)}', None)], ''
            lines = []
        failed += bool(problems)
        print(f"{'FAIL' if problems else 'PASS'} {name}: {describe(problems) if problems else summary}")
        for line in lines:
            print(f'  {line}')
    print(f"{'FAIL' if failed else 'PASS'}: {args.phase}, {len(checks) - failed} of {len(checks)} checks passed")
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
