# Phase 1 validation

`python3 docs/implementation-plan/QualityAndHardening/tools/validate.py 1`

### The page asks again, and gives up properly
```python
node_tests('tests/map/tile-retry.test.mjs', 8)
node_tests('tests/map/tile-retry-maplibre.test.mjs', 6)
node_tests('tests/map/map-rebuild.test.mjs', 4)
check('tile-retry' in text('apps/web/src/map/useMapInstance.ts'), 'the map does not use tile-retry')
```

### The server records why a tile failed, and an empty answer is a failure
```python
go_tests('./internal/publicmaps', 'TestTileFailureRecordsItsCause', 'TestEmptyTileAnswerIsAFailure')
```

### The gateway logs a refused tile
```python
source = (GATEWAY/'src/main/java/com/fooddelivery/apigateway/filter/MapsGatewayFilter.java').read_text()
for stage in ('client_rate', 'total_rate'):
    check(f'"{stage}"' in source, f'the gateway has no log stage {stage}')
run('mvn', '-o', '-q', 'test', '-Dtest=MapsGateway*Test', cwd=GATEWAY)
```

### Every guard was seen to fail
```python
mutations('tests/foundation/mutations/tile_recovery.json', 19)
```

### Live tiles answer (live)
```python
sample = live_tiles()
check(sample['tiles'] == 80 and not sample['bad'], f'tiles that failed or came empty: {sample["bad"]}')
```

By hand, once, and written in the checklist: items 1.1 and 1.9 (one blocked tile, before and after). The gateway is another
repository, so `mutate.py` does not reach it: take out its log line, see the Java test fail, put it back.
