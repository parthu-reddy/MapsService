#!/usr/bin/env python3
"""Two counts for config/design-budget.json, as one JSON object. Run from the repository root.

  python   identical function bodies in the live Python tools (LIVE); the finished one-time recorders are not counted
  silent   Go handlers whose failure helper can answer 5xx and records no cause. A text rule and a hint: confirm each by reading it; only helpers named `fail` are seen
"""
import ast
import collections
import json
import os
from pathlib import Path
import re
import subprocess

LIVE = ('scripts/deploy', 'scripts/dev', 'scripts/performance', 'scripts/maintenance', 'scripts/security', 'scripts/testing', 'scripts/e2e', 'scripts/national')
HELPER = re.compile(r'fail\s*:=\s*func\([^)]*\)\s*\{|func fail\([^)]*\)[^{\n]*\{')
RECORDS = re.compile(r'\blog(ger)?\.|slog\.|DependencyFailure\(|ServerFault\(|httpapi\.Fail\(|transportFailure\(|failures\.observe\(')
CALL = re.compile(r'\bfail\((?!(w, )?(issue\()?4\d\d\b)(?!w http)')  # any call but one with a plain 4xx
CAN_BE_5XX = re.compile(r'\b50[0-9]\b|status int')


def files(*paths):
    listed = subprocess.run(['git', 'ls-files', '--cached', '--others', '--exclude-standard', *paths], capture_output=True, text=True, check=True).stdout.splitlines()
    return [path for path in listed if os.path.isfile(path)]  # a file deleted in the working tree is still listed


def parts(function):
    """How large a function is. Not the length of its dump: Python 3.14 and 3.15 write the same function at different lengths."""
    return sum(not isinstance(node, ast.expr_context) for part in (function.args, *function.body) for node in ast.walk(part))


def duplicates():
    bodies = collections.defaultdict(list)
    for path in files(*LIVE):
        if path.endswith('.py'):
            for node in ast.walk(ast.parse(Path(path).read_text())):
                if isinstance(node, ast.FunctionDef):
                    text = ast.dump(node.args) + ''.join(map(ast.dump, node.body))
                    if parts(node) > 10:
                        bodies[text].append(f'{path} {node.name}')
    return sorted(sorted(v) for v in bodies.values() if len(v) > 1)


def silent():
    """Failure helpers that log nothing themselves, and are called for a possible 5xx with no record in the lines just before."""
    out = []
    for path in files('internal', 'cmd'):
        if not path.endswith('.go') or path.endswith('_test.go'):
            continue
        source = Path(path).read_text()
        for match in HELPER.finditer(source):
            depth = 0
            for end in range(match.end() - 1, len(source)):
                depth += (source[end] == '{') - (source[end] == '}')
                if depth == 0:
                    break
            if not CAN_BE_5XX.search(source[match.start():end]) or RECORDS.search(source[match.start():end]):
                continue
            calls = [call.start() for call in CALL.finditer(source) if not match.start() <= call.start() <= end]
            if any(not RECORDS.search('\n'.join(source[:call].split('\n')[-5:])) for call in calls):
                out.append(f'{path}:{source[:match.start()].count(chr(10)) + 1}')
    return out


if __name__ == '__main__':
    same = duplicates()
    print(json.dumps({'python': {'groups': len(same), 'extra_copies': sum(len(v) - 1 for v in same), 'identical': same}, 'silent': silent()}, indent=1))
