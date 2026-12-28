# Phase 6 validation

`python3 docs/implementation-plan/QualityAndHardening/tools/validate.py 6`

A unit that the user leaves as it is under decision D, or that keeps its size for a reason, is named with that reason under `kept_large` in `config/design-budget.json`.

### No function over complexity 60 without a reason
```python
found = tool('analyse_go.go')
kept = json.loads(text('config/design-budget.json')).get('kept_large', {}) if (ROOT/'config/design-budget.json').is_file() else {}
large = [f'{f["where"]} ({f["complexity"]})' for f in found['worst'] if f['complexity'] > 60 and f['where'].split()[-1] not in kept]
check(found['over_60'] <= len(kept) and not large, f'{found["over_60"]} over 60, {len(kept)} with a reason; largest: {large[:6]}')
```

### Behaviour is fixed by tests, and coverage rose where code moved
```python
wrong = []
for package, floor in {'metadata': 65, 'releasestartup': 65, 'savedplaces': 65, 'areas': 65, 'ingestion': 75}.items():
    found = re.search(r'coverage: ([\d.]+)%', run(GO, 'test', '-cover', './internal/' + package))
    if not found or float(found[1]) < floor: wrong.append(f'{package}: {found and found[1]} %, at least {floor}')
check(not wrong, '; '.join(wrong))
```

### Import did not get slower
```python
before, after = (json.loads(text(f'docs/implementation-plan/QualityAndHardening/Phase6_SplitLargeUnits/import-{when}.json')) for when in ('before', 'after'))
for name in ('ns_per_op', 'bytes_per_op'):
    a, b = (sorted(run[name]) for run in (before, after))
    check(len(a) >= 5 and len(b) >= 5 and b[len(b)//2] <= a[len(a)//2] * 1.05, f'{name}: {a} before, {b} after')
```

### Every fixed behaviour was seen to fail
```python
mutations('tests/foundation/mutations/split_units.json', 10)
```
