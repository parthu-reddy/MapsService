# Phase 8 validation

`python3 docs/implementation-plan/QualityAndHardening/tools/validate.py 8 --live`

### Every earlier phase passes
```python
import concurrent.futures
one = lambda n: subprocess.run([sys.executable, PLAN/'tools/validate.py', str(n)], capture_output=True, text=True)
# Three at a time: each starts Go tests and disposable copies of its own.
with concurrent.futures.ThreadPoolExecutor(3) as pool:
    done = dict(zip(range(1, 8), pool.map(one, range(1, 8))))
wrong = [f'phase {n}: ' + r.stdout.strip().splitlines()[-1] for n, r in done.items() if r.returncode == 1]
check(not wrong, '; '.join(wrong))
```

### The full CI passes
```python
run(sys.executable, 'scripts/dev/ci.py', timeout=3600)
run(sys.executable, 'scripts/dev/repository_guard.py')
```

### Every phase has its lessons, and no item is open
```python
wrong = [f.name for f in sorted(PLAN.glob('Phase[1-7]_*')) if not (f/'mistakes_and_improvements.md').is_file() or '[ ]' in (f/'checklist.md').read_text()]
check(not wrong, f'not closed: {wrong}')
```

### The live site passes every live check (live)
```python
wrong = [n for n in (1, 2, 3, 7) if subprocess.run([sys.executable, PLAN/'tools/validate.py', str(n), '--live'], capture_output=True).returncode]
check(not wrong, f'phases failing live: {wrong}')
```
