#!/usr/bin/env python3
"""The Liquid Glass phase gates. Each phase is one command that runs all of its checks and exits 1 if any fails.

  python3 scripts/testing/liquid_glass_ux.py phase1
  python3 scripts/testing/liquid_glass_ux.py phase2 [--package DIR] [--labouffe DIR]

phase1: every UI element and unmatched spec selector has a decided home (inventory_complete), the interaction map is
current (inventory_current), no control an acceptance scenario owns is removed without quoting its procedure
(acceptance_rows_guarded), and a clean baseline of the live site exists (baseline_present).

phase2: reads the built @labouffe/ui package (apps/web/.labouffe-ui, or --package DIR while it is being developed).
Both stylesheets declare every new glass token for both themes and turn all glass opaque in the three fallbacks
(tokens_declared), the package exports every component Maps needs (exports_present), the installed package is the
pinned build (pin_matches; with --labouffe DIR, the pin is also the reviewed branch head there), and text on glass that
floats over the map stays readable over every fill and line colour of the map (glass_contrast).

The hand-made fields this gate defines go on ui rows and on selectors that match no ui row:
  target  "kept", "removed", "outside" (selectors only: not the Maps web app) or {"component","accessible_name"}
  reason  {"text", "quotes": [{"scenario","pointer","quote"}]}; required for "removed" and "outside"
Later phases add their own checks to PHASES. Standard library only; node is run for the map, baseline and export checks.
"""
import argparse
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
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
    'Surface', 'surfaceStyle', 'Button', 'Overlay', 'SignInSheet')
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


PHASES = {'phase1': phase1, 'phase2': phase2}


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
    args = parser.parse_args(argv)
    if args.phase not in PHASES:
        print(f"FAIL: {clip(args.phase, 40)} is not implemented; implemented: {', '.join(PHASES)}")
        return 2
    failed = 0
    options = (args.package, args.labouffe) if args.phase == 'phase2' else ()
    checks = PHASES[args.phase](root, run, *options)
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
