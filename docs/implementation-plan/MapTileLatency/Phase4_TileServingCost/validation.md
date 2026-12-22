# Phase 4 validation

## V1. Unit and contract tests

Counted from `go test -json -race` and Python `unittest` output; a skipped or missing named test fails.

- **Step 1:** the rendered compose file gives exactly the four tile services a higher `cpu_shares`.
- **Step 2:**
  - total cached bytes never exceed the limit, also with concurrent requests;
  - 50 concurrent requests for one missing tile cause one read from Martin;
  - a failed read is not cached;
  - headers and body are identical for a hit and a miss, including 304 and 204 answers;
  - a tile from one release is never served for another.
- **Step 3:** through the proxy, a request over either limit is refused; credentials and client headers do not reach the public service; every other
  path still goes to the gateway.

Planted defects, each of which must make a test fail: the limit counts tiles instead of bytes; errors are cached; the release is left out of the key.

## V2. The step helped, and harmed nothing

Arguments: the run before and the run after, both warm.

```python
import json, pathlib, sys
sys.path.insert(0, 'scripts/performance')
import gzip, tile_latency as tool
base = pathlib.Path('evidence/P14/P14-T006/generator-runs')
def facts(run):
    folder = base/run
    start = json.loads((folder/'report.json').read_text())['start_at_epoch_ms']/1000
    inside = [s for s in tool.intervals(folder, start) if 870 <= s[0] < 1350]
    seconds = sum(s[1] for s in inside)
    cores = sum(s[3].get(n, 0)*s[1] for s in inside for n in ('gateway', 'proxy', 'public', 'martin'))/seconds
    values = {'map': [], 'search_poi': [], 'route_short': []}
    for shard in range(tool.SHARDS):
        with gzip.open(folder/f'stress-{shard}-responses.jsonl.gz', 'rt') as handle:
            for r in map(json.loads, handle):
                if r.get('endpoint') in values and 870000 <= r['scheduled_ms'] < 1350000 and r.get('offered_elapsed_ms') is not None:
                    values[r['endpoint']].append(r['offered_elapsed_ms'])
    return dict(tile_cores=round(cores, 3), **{k: round(tool.p95(v), 1) for k, v in values.items()})
before, after = facts(sys.argv[1]), facts(sys.argv[2])
checks = {
    'map_p95_at_least_5_ms_lower': after['map'] <= before['map']-5,
    'tile_services_use_no_more_cpu': after['tile_cores'] <= before['tile_cores']+.02,
    'search_poi_on_target': after['search_poi'] <= 400,
    'route_short_on_target': after['route_short'] <= 300}
print(json.dumps(dict(before=before, after=after, checks=checks), indent=1))
sys.exit(not all(checks.values()))
```

One pair of runs can differ by 10–15 ms without any change. For a gain under 15 ms, repeat both runs, and accept only if the check passes for both pairs.

For steps 2 and 3, tile-service CPU must also fall by at least 0.10 cores, or the step is removed as not worth its complexity.

The phase is done when `tile_latency.py` exits 0 and the recovered-window p95 is 70 ms or less.
