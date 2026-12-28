# Phase 7 validation

`python3 docs/implementation-plan/QualityAndHardening/tools/validate.py 7`

`measured.json` in this folder: `questions` (`id`, `cause`, `source`) and `changes` (`name`, `before`, `after`, `kept`), times in milliseconds, one entry per run.

### Every question has an answer with a source
```python
found = json.loads(text('docs/implementation-plan/QualityAndHardening/Phase7_MeasuredSpeed/measured.json'))
open_ = [n for n in (1, 2, 3, 4) if not any(q['id'] == n and q['cause'] and q['source'] for q in found['questions'])]
check(not open_, f'questions without an answer: {open_}')
```

### Only changes that helped were kept
```python
found = json.loads(text('docs/implementation-plan/QualityAndHardening/Phase7_MeasuredSpeed/measured.json'))
wrong = []
for change in found['changes']:
    a, b = sorted(change['before']), sorted(change['after'])
    if len(a) < 5 or len(b) < 5 or change['kept'] != (b[len(b)//2] <= a[len(a)//2] * .9): wrong.append(change['name'])
check(not wrong, f'too few runs, or kept without a 10 % gain: {wrong}')
```

### Request paths have benchmarks, and allocations a limit
```python
found = run('git', 'grep', '--untracked', '-lE', '^func Benchmark[A-Za-z0-9_]+', '--', 'internal', 'proxy', ok=(0, 1)).split()
check(len(found) >= 5, f'benchmarks in {len(found)} files')
limits = run('git', 'grep', '--untracked', '-lF', 'testing.AllocsPerRun', '--', 'internal', 'proxy', ok=(0, 1)).split()
check(len(limits) >= 3, f'allocation limits in {len(limits)} files')
```

### Live tiles stay quick (live)
```python
sample = live_tiles()
check(not sample['bad'] and sample['p95_s'] < 1, f'{sample["bad"]}, 95 of 100 tiles within {sample["p95_s"]} s')
```

Measured on 28 December 2026 with the large tiles, from this Mac: 95 of 100 tiles within 1.51 s. Under 1 s is a target that the smaller tiles should reach; it also depends on the line, so repeat a miss before believing it.
