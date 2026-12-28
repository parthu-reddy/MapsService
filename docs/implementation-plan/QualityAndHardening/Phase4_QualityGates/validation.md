# Phase 4 validation

`python3 docs/implementation-plan/QualityAndHardening/tools/validate.py 4`

### The budget holds, and matches a fresh count
```python
run(sys.executable, 'scripts/dev/design_budget.py')
python_tests('tests/foundation/test_design_budget.py', 9)
```

### CI runs every gate
```python
ci = text('scripts/dev/ci.py')
missing = [stage for stage in ('design-budget', 'coverage-floor') if stage not in ci]
check(not missing, f'not in ci.py: {missing}')
python_tests('tests/foundation/test_coverage_floor.py', 5)
python_tests('tests/deploy/test_pipeline_checks.py', 182)  # every stage is in a group, and the last job waits for every group
```

### Static analysis runs in CI
Fails until decision C: `staticcheck` is a new tool to download.
```python
check('staticcheck' in text('scripts/dev/ci.py'), 'staticcheck waits for decision C')
```

### Input readers have fuzz tests
```python
found = run('git', 'grep', '--untracked', '-hoE', '^func Fuzz[A-Za-z0-9_]+', '--', 'internal', 'cmd', 'proxy', ok=(0, 1)).splitlines()
check(len(found) >= 4, f'{len(found)} fuzz tests')
```

### Receipts can be asked per file
```python
python_tests('tests/foundation/test_receipts_of.py', 3)
```

### Every gate was seen to fail
```python
mutations('tests/foundation/mutations/quality_gates.json', 6)
```
