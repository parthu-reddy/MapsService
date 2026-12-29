# Phase 2 validation

`python3 docs/implementation-plan/QualityAndHardening/tools/validate.py 2`

It audits the newest finished build under `.tools/national/india-basemap`.

### The newest archive is whole and small
The limits are in `config/basemap-audit.json`; the audit judges them itself.
```python
builds = sorted((ROOT/'.tools/national/india-basemap').glob('*/verified.json'))  # written last
check(builds, 'no finished build on this Mac')
wrong = json.loads(run(sys.executable, 'scripts/national/basemap_audit.py', builds[-1].with_name('basemap.mbtiles'), ok=(0, 1)))['broken']
check(not wrong, '\n        '.join(wrong))
```

### Profile, schema and styles agree
```python
python_tests('tests/foundation/test_profile_schema_styles.py', 3)
```

### A broken archive is refused before it can ship
```python
check('basemap_audit' in text('scripts/deploy/national_basemap.py'), 'prepare does not run the audit')
python_tests('tests/foundation/test_basemap_audit.py', 5)
mutations('tests/foundation/mutations/basemap_audit.json', 5)
```

### Live tiles are the small ones (live)
```python
sample = live_tiles()
check(not sample['bad'], f'failed: {sample["bad"]}')
check(max(sample['largest_kb'].values()) <= 700, f'largest by zoom: {sample["largest_kb"]}')
```
