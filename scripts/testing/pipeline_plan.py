#!/usr/bin/env python3
"""Check that docs/implementation-plan/FasterPipeline can still be carried out as written.

  python3 scripts/testing/pipeline_plan.py            # prints FAIL lines and exits 1 on any
  python3 scripts/testing/pipeline_plan.py --next     # also lists the packages that are ready to start

The rules (package format, order, EXECUTION.md's table and counts, cited files) are liquid_glass_plan.py's own functions.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import liquid_glass_plan as rules  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PLAN = 'docs/implementation-plan/FasterPipeline'
PHASES = 7
FILES = ('plan.md', 'checklist.md', 'validation.md')
CREATES = {
    'scripts/deploy/pipeline_report.py': 'P1.1', 'tests/deploy/test_pipeline_report.py': 'P1.1',
    'config/deploy/images.json': 'P3.2', 'scripts/testing/pipeline_checks.py': 'P1.4', 'scripts/deploy/image_inputs.py': 'P3.2',
    'tests/deploy/test_image_inputs.py': 'P3.2', 'scripts/deploy/preflight.py': 'P6.1',
    'tests/deploy/test_preflight.py': 'P6.1', 'config/deploy/pipeline-budgets.json': 'P7.1',
    'tests/performance/p14-fixture.mjs': 'P2.3',
}
DELETES = {'tests/performance/p14-load.test.mjs': 'P2.3'}


def check(root, plan=None):
    """Errors and packages of the plan folder (default: the one in `root`); cited files are looked up in `root`."""
    plan = plan or root / PLAN
    errors, checklists, texts = [], {}, {}
    for phase in range(1, PHASES + 1):
        folders = list(plan.glob(f'Phase{phase}_*'))
        if len(folders) != 1:
            return [f'phase {phase}: {len(folders)} folders'], {}
        for name in FILES:
            file = folders[0] / name
            if file.is_file():
                texts[f'{folders[0].name}/{name}'] = file.read_text()
            else:
                errors.append(f'phase {phase}: {name} is missing')
        checklists[phase] = texts.get(f'{folders[0].name}/checklist.md', '')
    for name in ('README.md', 'EXECUTION.md'):
        texts[name] = (plan / name).read_text()
    found, bad = rules.packages(checklists)
    errors += bad + rules.order_errors(found) + rules.table_errors(found, texts['EXECUTION.md'])
    errors += rules.citation_errors(texts, found, root, CREATES, DELETES)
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
