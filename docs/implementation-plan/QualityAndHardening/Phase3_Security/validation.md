# Phase 3 validation

`python3 docs/implementation-plan/QualityAndHardening/tools/validate.py 3`

### The proxy sets the headers
```python
source = text('deploy/Caddyfile.cloudflare')
missing = [h for h in ('Content-Security-Policy', 'Strict-Transport-Security', 'Referrer-Policy', 'Permissions-Policy') if h not in source]
check(not missing, f'not set: {missing}')
python_tests('tests/deploy/test_security_headers.py', 4)
```

### Every container runs with least rights
```python
wrong = []
for name, service in json.loads(text('deploy/compose.production.json'))['services'].items():
    if service.get('cap_drop') != ['ALL']: wrong.append(f'{name}: capabilities')
    if 'no-new-privileges:true' not in (service.get('security_opt') or []): wrong.append(f'{name}: no-new-privileges')
    if service.get('read_only') is not True: wrong.append(f'{name}: writable root')
check(not wrong, '; '.join(wrong))
```

### No known high or critical fault in the npm packages
```python
wrong = []
for folder in ('apps/web', 'tests/e2e', 'tools/api-types'):
    count = json.loads(run('npm', 'audit', '--json', cwd=ROOT/folder, ok=(0, 1)))['metadata']['vulnerabilities']
    if count['high'] or count['critical']: wrong.append(f'{folder}: {count["high"]} high, {count["critical"]} critical')
check(not wrong, '; '.join(wrong))
```

### CI scans dependencies and secrets, and the images every week
```python
ci = text('scripts/dev/ci.py')
missing = [name for name in ('govulncheck', 'npm-audit', 'gitleaks') if name not in ci]
check(not missing, f'not in ci.py: {missing}')
check('schedule:' in text('.github/workflows/supply-chain.yml'), 'the image scan has no schedule')
```

### Every guard was seen to fail
```python
mutations('tests/foundation/mutations/security_hardening.json', 5)
```

### The live page sends them (live)
```python
sent = headers('/')
missing = [h for h in ('content-security-policy', 'strict-transport-security', 'referrer-policy', 'permissions-policy') if h not in sent]
check(not missing, f'not sent: {missing}')
check("'unsafe-eval'" not in sent['content-security-policy'] and "frame-ancestors 'none'" in sent['content-security-policy'], 'the policy is too wide')
```

### The certificates are renewed (live)
```python
run(sys.executable, 'scripts/deploy/certificate_alert.py')
```
