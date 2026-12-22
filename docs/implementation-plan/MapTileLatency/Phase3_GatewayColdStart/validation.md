# Phase 3 validation

## V1. The setting is what the plan says

A test in `tests/deploy/` loads the rendered compose file as data and requires that:
- the gateway's `JAVA_OPTS` has no `Tier4` option;
- it keeps the heap, metaspace, code cache and time zone options of the pinned image;
- for option B, the deploy calls the warm-up after the health checks and before it reports success, and a failed warm-up fails the deploy.

Planted defects, each of which must make the test fail: a `Tier4` option returns; the heap option is lost; the warm-up result is ignored.

## V2. The first minute after a deploy is fast

Arguments: the run and the time the deploy finished, in seconds since 1970. The run must be the first load after the deploy.

```python
import json, pathlib, sys
sys.path.insert(0, 'scripts/performance')
import tile_latency as tool
folder, deployed = pathlib.Path('evidence/P14/P14-T006/generator-runs')/sys.argv[1], float(sys.argv[2])
start = json.loads((folder/'report.json').read_text())['start_at_epoch_ms']/1000
samples, (rows, _) = tool.intervals(folder, start), tool.tiles(folder)
def gateway(a):
    inside = [s for s in samples if a <= s[0] < a+60]
    return sum(s[3].get('gateway', 0)*s[1] for s in inside)/sum(s[1] for s in inside)
minutes = {a: tool.p95([r[1] for r in rows if a <= r[0] < a+60]) for a in range(30, 330, 60)}
warm = sum(gateway(a) for a in range(870, 1350, 60))/8
other = [p for p in folder.parent.iterdir() if p != folder and (p/'report.json').is_file()
         and deployed < (json.loads((p/'report.json').read_text()).get('start_at_epoch_ms') or 0)/1000 < start]
checks = {
    'first_load_after_the_deploy': deployed < start and not other,
    'first_minute_gateway_cpu_within_10_percent_of_warm': gateway(30) <= 1.1*warm,
    'every_baseline_minute_on_target': all(v <= tool.TARGET_MS for v in minutes.values())}
print(json.dumps(dict(checks=checks, gateway_first=round(gateway(30), 2), gateway_warm=round(warm, 2), p95_ms={k: round(v) for k, v in minutes.items()}), indent=1))
sys.exit(not all(checks.values()))
```

On `20261222T011433Z` with deploy time 1797854280 (21 December, 11:58 UTC) the second and third checks fail, as they should. Another test's load
(such as P14-T020's) also warms the stack and is not detected here; check the deploy log.
