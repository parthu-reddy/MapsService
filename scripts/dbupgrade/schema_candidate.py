"""Confined incompatible candidate recipe for the existing owned upgrade runner.

This copies current Go application sources, appends one fixture-only forward
migration and updates the actual release store's SQL. It never edits installed
migrations or application source in the workspace.
"""
from pathlib import Path
import re
import shutil


def prepare(root, runtime, evidence, sha):
    candidate = runtime / 'candidate-source'
    candidate.mkdir()
    for name in ['go.mod', 'go.sum']:
        shutil.copyfile(root / name, candidate / name)
    for name in ['internal', 'cmd']:
        shutil.copytree(root / name, candidate / name)
    sql = ('-- Owned incompatible candidate only; no down migration.\n'
           'ALTER TABLE platform.release_active RENAME COLUMN revision TO generation_v2;\n')
    migrations = candidate / 'internal/platform/database/sql/migrations'
    version = len(list(migrations.glob('*.sql'))) + 1
    (migrations / (f'{version:04d}_incompatible_candidate.sql')).write_text(sql)
    replacements = []
    for path in (candidate / 'internal/releases').glob('*.go'):
        if path.name.endswith('_test.go'):
            continue
        original = path.read_text()
        def replace(match):
            body = match.group()
            return re.sub(r'\brevision\b', 'generation_v2', body) if 'platform.release_active' in body else body
        updated = re.sub(r'`[^`]*`', replace, original)
        if updated != original:
            path.write_text(updated)
            replacements.append(str(path.relative_to(candidate)))
    if not replacements:
        raise ValueError('incompatible candidate did not change a real application reader')
    inventory = {}
    for path in candidate.rglob('*'):
        if not path.is_file():
            continue
        name = str(path.relative_to(candidate))
        target = evidence / 'candidate-source' / (name + '.snapshot')
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        inventory[name] = sha(path)
        if sha(target) != inventory[name]:
            raise ValueError('candidate source snapshot mismatch')
    return candidate, dict(version=version, migration_sql_sha256=sha(migrations / f'{version:04d}_incompatible_candidate.sql'),
                          application_sql_changes=replacements, source_sha256=inventory,
                          scope='Derived current application with one incompatible real release-pointer column rename. Fixed fixture only; no historical product version or deployed migration claim.')
