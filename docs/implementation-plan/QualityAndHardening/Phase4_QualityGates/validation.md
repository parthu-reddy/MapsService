# Phase 4 validation

`python3 docs/implementation-plan/QualityAndHardening/tools/validate.py 4`

### The budget holds, and matches a fresh count
```python
run(sys.executable, 'scripts/dev/design_budget.py')
python_tests('tests/testing/test_design_budget.py', 8)
```

### CI runs every gate
```python
ci = text('scripts/dev/ci.py')
missing = [stage for stage in ('design-budget', 'staticcheck', 'coverage-floor') if stage not in ci]
check(not missing, f'not in ci.py: {missing}')
run(sys.executable, 'scripts/dev/verify_groups.py', '--help')
```

### Input readers have fuzz tests
```python
found = run('git', 'grep', '--untracked', '-hoE', '^func Fuzz[A-Za-z0-9_]+', '--', 'internal', 'cmd', 'proxy', ok=(0, 1)).splitlines()
check(len(found) >= 4, f'{len(found)} fuzz tests')
```

### Receipts can be asked per file
```python
python_tests('tests/testing/test_receipts_of.py', 3)
```

### Every gate was seen to fail
```python
mutations('tests/foundation/mutations/quality_gates.json', 6)
```
