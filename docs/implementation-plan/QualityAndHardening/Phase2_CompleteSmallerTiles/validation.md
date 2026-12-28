# Phase 2 validation

`python3 docs/implementation-plan/QualityAndHardening/tools/validate.py 2`

It audits the newest finished build under `.tools/national/india-basemap`.

### The newest archive is whole and small
```python
builds = sorted((ROOT/'.tools/national/india-basemap').glob('*/basemap.mbtiles'))
check(builds, 'no finished build on this Mac')
found, wrong = tool('tile_audit.py', builds[-1]), []
if found['states_missing']: wrong.append(f'states missing: {found["states_missing"]}')
if found['seams']['absent'] or found['seams']['crossing'] < 5000: wrong.append(f'seams: {found["seams"]}')
if found['sea_tiles_water'] != 5: wrong.append(f'sea tiles with water: {found["sea_tiles_water"]} of 5')
if found['build_errors'] != []: wrong.append(f'build errors: {found["build_errors"]}')
for zoom, size in found['largest_kb'].items():
    limit = 150 if int(zoom) < 4 else 700 if int(zoom) < 13 else 300 if zoom == '13' else 550
    if size > limit: wrong.append(f'zoom {zoom}: {size} KB, limit {limit}')
check(not wrong, '\n        '.join(wrong))
```

### Profile, schema and styles agree
```python
python_tests('tests/national/test_profile_schema_styles.py', 3)
```

### A broken archive is refused before it can ship
```python
check('basemap_audit' in text('scripts/deploy/national_basemap.py'), 'prepare does not run the audit')
python_tests('tests/national/test_basemap_audit.py', 5)
mutations('tests/foundation/mutations/basemap_audit.json', 5)
```

### Live tiles are the small ones (live)
```python
sample = live_tiles()
check(not sample['bad'], f'failed: {sample["bad"]}')
check(max(sample['largest_kb'].values()) <= 700, f'largest by zoom: {sample["largest_kb"]}')
```
