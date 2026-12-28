#!/usr/bin/env python3
"""Two counts for the plan's design budget, as one JSON object. Run from the repository root.

  python   identical function bodies in the live Python tools (LIVE); the finished one-time recorders are not counted
  silent   Go handlers whose failure helper can answer 5xx and records no cause. A text rule: confirm each by reading it
"""
import ast
import collections
import json
import re
import subprocess

LIVE = ('scripts/deploy', 'scripts/dev', 'scripts/performance', 'scripts/maintenance', 'scripts/security', 'scripts/testing', 'scripts/e2e', 'scripts/national')
HELPER = re.compile(r'fail\s*:=\s*func\([^)]*\)\s*\{|func fail\([^)]*\)[^{\n]*\{')
RECORDS = re.compile(r'\blog(ger)?\.|slog\.|DependencyFailure\(|httpapi\.Fail\(')
CAN_BE_5XX = re.compile(r'\b50[0-9]\b|status int')


def files(*paths):
    return subprocess.run(['git', 'ls-files', '--cached', '--others', '--exclude-standard', *paths], capture_output=True, text=True, check=True).stdout.splitlines()


def duplicates():
    bodies = collections.defaultdict(list)
    for path in files(*LIVE):
        if path.endswith('.py'):
            for node in ast.walk(ast.parse(open(path).read())):
                if isinstance(node, ast.FunctionDef):
                    text = ast.dump(node.args) + ''.join(map(ast.dump, node.body))
                    if len(text) > 200:
                        bodies[text].append(f'{path}:{node.lineno} {node.name}')
    return sorted((v for v in bodies.values() if len(v) > 1), key=len, reverse=True)


def silent():
    out = []
    for path in files('internal', 'cmd'):
        if not path.endswith('.go') or path.endswith('_test.go'):
            continue
        source = open(path).read()
        for match in HELPER.finditer(source):
            depth = 0
            for end in range(match.end() - 1, len(source)):
                depth += (source[end] == '{') - (source[end] == '}')
                if depth == 0:
                    break
            if CAN_BE_5XX.search(source[match.start():end]) and not RECORDS.search(source[match.start():end]):
                out.append(f'{path}:{source[:match.start()].count(chr(10)) + 1}')
    return out


same, quiet = duplicates(), silent()
print(json.dumps({'python': {'groups': len(same), 'extra_copies': sum(len(v) - 1 for v in same), 'worst': same[:12]}, 'silent': quiet}, indent=1))
