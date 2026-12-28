# Phase 5 validation

`python3 docs/implementation-plan/QualityAndHardening/tools/validate.py 5`

### No handler answers 5xx in silence
```python
silent = [place.rsplit(':', 1)[0] for place in json.loads(run(sys.executable, 'scripts/dev/design_audit.py'))['silent']]
check(silent == ['internal/areas/editor.go'], f'without a log: {silent}')  # that one's validator logs every cause itself
mutations('tests/foundation/mutations/server_faults.json', 4)
```

### Copies are gone
```python
go = len(json.loads(run(GO, 'run', 'scripts/dev/design_audit.go'))['identical'])
python = json.loads(run(sys.executable, 'scripts/dev/design_audit.py'))['python']['extra_copies']
check(go <= 5 and python <= 11, f'{go} groups of identical Go functions (limit 5), {python} extra Python copies (limit 11)')  # each one's reason is in plan.md
```

### The shared units exist and import no domain code
```python
wrong = []
for package in ('digest', 'geodesy', 'command', 'strictjson'):
    if not (ROOT/'internal/platform'/package).is_dir():
        wrong.append(f'{package}: missing')
    elif 'mapsservice.local' in run(GO, 'list', '-f', '{{join .Imports " "}}', './internal/platform/' + package):
        wrong.append(f'{package}: imports project code')
check(not wrong, '; '.join(wrong))
```

### The page has one bounded reader
```python
found = run('git', 'grep', '--untracked', '-lE', r'\.getReader[(]', '--', 'apps/web/src', ok=(0, 1)).split()
check(found == ['apps/web/src/net/read-bounded.ts'], f'readers in {found}')
```

### Contracts and all Go tests of the changed packages
```python
run(GO, 'vet', './...')
run('make', 'contracts-check')
run(GO, 'test', './internal/...', './cmd/...')
```

### Every shared rule was seen to fail
```python
mutations('tests/foundation/mutations/shared_code.json', 28)
```

## Results, 29 December 2026

- All six checks above pass. `scripts/catalogue/probe.py` and `scripts/releases/probe.py` pass on a real throwaway PostGIS (staff rights, publisher, expiry, restart).
- The Opus review found no fault in the shared rules. One must-fix: a test file had moved, and 17 database runners still hashed it by its old name.
  Repaired, and `tests/foundation/test_probe_inputs.py` now refuses such a move.
- Not run: the other 15 runners, container builds, and the live site.
