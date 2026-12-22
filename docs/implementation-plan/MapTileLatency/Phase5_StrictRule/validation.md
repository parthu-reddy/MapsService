# Phase 5 validation

## V1. The recorder applies the rule

In `tests/performance/test_p14_t006_record.py`, on made-up rows:

| Rows | Gate 8 |
| --- | --- |
| Every bucket at or under 100 ms | holds |
| Seven buckets at 60 ms, one at 101 ms, whole window under 100 ms | **fails**, naming the bucket and `map` |
| One slow bucket inside the first 120 s after the hold | holds |
| An endpoint outside the rule slow in one bucket, on target over the window | holds, and the bucket is reported |

Planted defects in `tests/performance/mutations/p14_t006_record.json`, each of which must make a test fail: only the whole window is judged; the last
bucket is skipped; the comparison uses the median.

## V2. Three runs in a row pass

Arguments: the three run ids, in order.

```python
import json, pathlib, subprocess, sys
base, runs = pathlib.Path('evidence/P14/P14-T006/generator-runs'), sys.argv[1:]
full = sorted(p.name for p in base.iterdir() if (p/'stress-0-responses.jsonl.gz').is_file())
jobs = [subprocess.Popen([sys.executable, '-I', 'scripts/performance/tile_latency.py', r], stdout=subprocess.PIPE, text=True) for r in runs]
out = [json.loads(j.communicate()[0]) for j in jobs]
checks = {
    'three_different_runs': len(set(runs)) == 3,
    'none_left_out_between_them': runs == [r for r in full if runs[0] <= r <= runs[-1]],
    'every_1x_minute_on_target': all(o.get('minutes_over_target') == [] for o in out),
    'recovered_window_at_most_70_ms': all(o.get('recovered_window_p95_ms', 1e9) <= 70 for o in out),
    'estimated_risk_per_minute_at_most_1_percent': all(o.get('minute_miss_risk', {}).get('as_run', 1) <= .01 for o in out)}
print(json.dumps(dict(checks=checks, minutes_over={o['run']: o.get('minutes_over_target') for o in out}), indent=1))
sys.exit(not all(checks.values()))
```

On the recorded runs `20261221T010755Z 20261221T073448Z 20261222T011433Z` the last three checks fail, as they should.

Finally, `record.py --check` on the run of record must report gate 8 as holding under the restored text.
