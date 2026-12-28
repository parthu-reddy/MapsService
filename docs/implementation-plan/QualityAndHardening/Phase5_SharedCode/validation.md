# Phase 5 validation

`python3 docs/implementation-plan/QualityAndHardening/tools/validate.py 5`

### No handler answers 5xx in silence
```python
silent = tool('code_audit.py')['silent']
check(not silent, f'{len(silent)} without a log: {silent}')
```

### Copies are gone
```python
go, python = tool('analyse_go.go')['identical_groups'], tool('code_audit.py')['python']['extra_copies']
check(go <= 4 and python <= 5, f'{go} groups of identical Go functions (limit 4), {python} extra Python copies (limit 5)')
```

### The shared units exist and import no domain code
```python
wrong = []
for package in ('digest', 'geodesy', 'command'):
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
mutations('tests/foundation/mutations/shared_code.json', 8)
```
