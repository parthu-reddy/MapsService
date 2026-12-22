# Phase 2 validation

## V1. The check is as strict as before

In the existing suites, counted from their machine-readable output (`node --test --test-reporter=tap`, Python `unittest`); a skipped test fails.

| Answer from the test server | Must be |
| --- | --- |
| The captured gzip bytes | correct |
| One changed byte in the gzip body | incorrect |
| The same tile compressed at another level | incorrect |
| The right bytes without `Content-Encoding: gzip` | incorrect |
| The right bytes with another release header | incorrect |
| Readiness receives an answer that is not valid gzip | readiness refuses |

Planted defects, each of which must make a test fail: the hash comparison always succeeds; the encoding is not checked; readiness records the hash
without decompressing.

The old path must be gone. This exits 1 today, because the check still exists:

```python
import pathlib, sys
left = [str(p) for d in ('scripts/performance', 'tests/performance') for p in pathlib.Path(d).rglob('*')
        if p.suffix in ('.py', '.mjs') and 'gzip_sha256' in p.read_text()]
generator = pathlib.Path('scripts/performance/mixed-public-load.mjs').read_text()
print('files naming gzip_sha256:', left, '| generator decompresses:', 'gunzip' in generator)
sys.exit(bool(left) or 'gunzip' in generator)
```

## V2. The run shows the saving

Save the tool's output first: `python3 -I scripts/performance/tile_latency.py RUN --json out.json`. Then, with `out.json` as the argument:

```python
import json, sys
out = json.load(open(sys.argv[1]))
checks = {
    # 0.028 today. The check is about 0.009 of it, so about 0.019 should remain.
    'generator_cores_per_tile_mb_at_most_0_022': out['cores_per_tile_mb_s']['generator'] <= .022,
    'no_minute_over_target': out['minutes_over_target'] == [],
    'recovered_window_p95_at_most_70_ms': out['recovered_window_p95_ms'] <= 70}
print(json.dumps(checks, indent=1))
sys.exit(0 if all(checks.values()) else 1 if checks['generator_cores_per_tile_mb_at_most_0_022'] else 2)
```

- **Exit 0:** the change worked and the target is reached. Skip Phase 4.
- **Exit 1:** the CPU was saved but tiles are not fast enough. Continue to Phase 4.
- **Exit 2:** the CPU was not saved. The change did not do what it should; find out why before going on.

All three checks fail on each of the five recorded runs, so the gate can go red.
