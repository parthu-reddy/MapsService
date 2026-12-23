#!/usr/bin/env python3
"""Check that docs/implementation-plan/LiquidGlassMapsUX can still be carried out as written.

  python3 scripts/testing/liquid_glass_plan.py            # prints FAIL lines and exits 1 on any
  python3 scripts/testing/liquid_glass_plan.py --next     # also lists the packages that are ready to start

It checks the work packages (ID, model, order), that EXECUTION.md's table and counts match the checklists, and that each
repository file the plan names exists. A file a package creates may be missing until that package is ticked, and a file a
package deletes may be missing only afterwards. It says nothing about whether the product works: liquid_glass_ux.py does.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAN = 'docs/implementation-plan/LiquidGlassMapsUX'
PHASES = 9
MODELS = ('Sonnet', 'Opus')
PACKAGE = re.compile(r'- \[([ x])\] \*\*(P(\d+)\.(\d+)) · (\w+)\*\* \((ready|after ([^)]+))\): \S')
CITED = re.compile(r'`((?:apps|cmd|config|contracts|deploy|docs|execution|internal|pipelines|scripts|tests)/[\w./@-]*\.'
                   r'(?:ts|tsx|css|html|json|mjs|go|py|md|sql|yaml|yml|cloudflare|example))(?![\w.])(?::(\d+)(?:-(\d+))?)?')
CREATES = {
    'scripts/testing/ui_inventory.mjs': 'P1.1', 'tests/map/ui-inventory.test.mjs': 'P1.1', 'tests/map/ux-baseline.test.mjs': 'P1.5',
    'tests/foundation/test_liquid_glass_ux.py': 'P1.4',
    'scripts/testing/liquid_glass_ux.py': 'P1.4', 'scripts/testing/ux_baseline.mjs': 'P1.5',
    'tests/map/navigation.test.mjs': 'P4.2', 'tests/fixtures/suggest/queries.json': 'P5.1',
    'scripts/testing/goenum.go': 'P6.8', 'tests/deploy/test_mapassets_build.py': 'P8.2',
}
DELETES = {
    'apps/web/src/map/Workspace.tsx': 'P4.2', 'apps/web/src/map/national.ts': 'P3.4',
    'apps/web/src/countryStyle.ts': 'P8.2', 'scripts/mapassets/samples.py': 'P8.2',
}


def packages(texts):
    """{ID: (done, phase, number, model, [IDs it waits for])} from {phase: checklist text}, and the format errors."""
    found, errors = {}, []
    for phase, text in texts.items():
        joined = re.sub(r'\n {6}', ' ', text)
        for line in joined.splitlines():
            if not line.lstrip().startswith('- ['):
                continue
            m = PACKAGE.match(line)
            if not m or int(m[3]) != phase:
                errors.append(f'phase {phase}: not a work package line: {line[:70]}')
            elif m[2] in found:
                errors.append(f'{m[2]}: defined twice')
            else:
                found[m[2]] = (m[1] == 'x', phase, int(m[4]), m[5], [d.strip() for d in (m[7] or '').split(',') if d.strip()])
    return found, errors


def order_errors(found):
    errors = []
    for phase in sorted({p[1] for p in found.values()}):
        rows = [(p[2], p[3]) for p in found.values() if p[1] == phase]
        if [n for n, _ in rows] != list(range(1, len(rows) + 1)):
            errors.append(f'phase {phase}: package numbers are not 1..{len(rows)} in order')
        if rows[-1][1] != 'Opus' and phase != 2:  # phase 2 ends with the pin bump, after Opus's review of the package
            errors.append(f'phase {phase}: the last package is not an Opus review')
    for name, (done, _, _, model, needs) in found.items():
        if model not in MODELS:
            errors.append(f'{name}: unknown model {model}')
        for need in needs:
            if need not in found:
                errors.append(f'{name}: waits for unknown package {need}')
            elif done and not found[need][0]:
                errors.append(f'{name}: ticked before {need}')
    settled = set()
    while True:
        ready = {n for n, p in found.items() if n not in settled and all(d in settled or d not in found for d in p[4])}
        if not ready:
            break
        settled |= ready
    if set(found) - settled:
        errors.append('packages wait for each other: ' + ', '.join(sorted(set(found) - settled)))
    return errors


def table_errors(found, execution):
    errors = []
    for phase in sorted({p[1] for p in found.values()}):
        row = re.search(rf'^\| {phase} \| ([^|]*) \| ([^|]*) \|$', execution, re.M)
        for column, model in enumerate(MODELS, 1):
            want = [n for n, p in found.items() if p[1] == phase and p[3] == model]
            got = re.findall(r'P\d+\.\d+', row[column]) if row else []
            if got != want:
                errors.append(f'EXECUTION.md phase {phase} {model}: table has {got}, checklist has {want}')
    count = {m: sum(p[3] == m for p in found.values()) for m in MODELS}
    if f"Sonnet does {count['Sonnet']} of the {len(found)} work packages. Opus does {count['Opus']}" not in execution:
        errors.append(f'EXECUTION.md counts differ from the checklists: {count}, {len(found)} in all')
    return errors


def citation_errors(texts, found, root, creates=CREATES, deletes=DELETES):
    errors = []
    done = {n for n, p in found.items() if p[0]}
    for owner in sorted(set(creates.values()) | set(deletes.values())):
        if owner not in found:
            errors.append(f'{owner}: owns a created or deleted file but is not a package')
    for source, text in texts.items():
        for m in CITED.finditer(text):
            path, last = m[1], int(m[3] or m[2] or 0)
            file = root / path
            if file.is_file():
                if last > len(file.read_text(errors='replace').splitlines()):
                    errors.append(f'{source}: {path} has no line {last}')
            elif not (path in creates and creates[path] not in done or path in deletes and deletes[path] in done):
                errors.append(f'{source}: {path} does not exist')
    return errors


def check(root):
    plan = root / PLAN
    errors, checklists, texts = [], {}, {}
    for phase in range(1, PHASES + 1):
        folders = list(plan.glob(f'Phase{phase}_*'))
        if len(folders) != 1:
            return [f'phase {phase}: {len(folders)} folders'], {}
        for name in ('plan.md', 'checklist.md', 'validation.md'):
            file = folders[0] / name
            if not file.is_file():
                errors.append(f'phase {phase}: {name} is missing')
                continue
            texts[f'{folders[0].name}/{name}'] = file.read_text()
        checklists[phase] = texts.get(f'{folders[0].name}/checklist.md', '')
    for name in ('README.md', 'EXECUTION.md'):
        texts[name] = (plan / name).read_text()
    found, bad = packages(checklists)
    errors += bad + order_errors(found) + table_errors(found, texts['EXECUTION.md']) + citation_errors(texts, found, root)
    return errors, found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--next', action='store_true')
    args = parser.parse_args(argv)
    errors, found = check(ROOT)
    for error in errors:
        print('FAIL', error)
    print(f"{'FAIL' if errors else 'PASS'}: {len(found)} packages, {sum(p[0] for p in found.values())} done, {len(errors)} errors")
    if args.next:
        for name, (done, _, _, model, needs) in found.items():
            if not done and all(d in found and found[d][0] for d in needs):
                print('ready:', name, model)
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
