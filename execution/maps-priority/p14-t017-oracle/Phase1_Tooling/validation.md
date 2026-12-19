# Phase 1 validation — automated

```bash
python3 -m unittest tests.performance.test_p14_t017_t018 tests.performance.test_p14_t006_oracle tests.performance.test_p14_oracle
node --test tests/performance/p14-load.test.mjs
python3 scripts/testing/mutate.py tests/performance/mutations/p14_t017.json --out evidence/P14/P14-T017/mutations/<stamp>
```

Passes when:
- every unittest and node test passes (counts printed by each runner);
- each recorder gate fails alone on its own defect and the clean fixture passes all nine (Recorder17);
- the generator rejects moved, missing or out-of-window drills, a full stage of the wrong length, and drills on a
  profile without them; it fires 20 first attempts per hot public key (none private, K10) per drill per shard at the instant, re-sends only after a
  429/503, at most 3 times;
- the controller and the generator place the drills at 330,000, 730,000 and 1,130,000 ms for 1,500 s;
- `cache_drill.py` drops 15 s before each instant, reads ≥ 120 times per drill, and writes no exception text;
- mutate.py reports every planted defect killed (exit 0), one run at a time.
