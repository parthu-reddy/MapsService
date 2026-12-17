# Phase 1 validation — automated

```bash
python3 -m unittest tests.performance.test_p14_t017_t018 tests.performance.test_p14_t006_oracle tests.performance.test_p14_oracle
python3 scripts/testing/mutate.py tests/performance/mutations/p14_t018.json --out evidence/P14/P14-T018/mutations/<stamp>
```

Passes when:
- every test passes;
- each of the eight recorder gates fails alone on its own defect and the clean fixture passes all eight (Recorder18);
- every generated policy is inside the DecodePolicy bounds and the adopted caps (1 CPU, ≤ 4 GiB, ≤ 20 GiB), the
  approval binds the policy's and the source's SHA-256 and never authorises production;
- the build drill starts each job once on its offset, stops a job still running at the window end, skips later ones,
  removes every job folder, and drops any result code that is not a finite code;
- mutate.py reports every planted defect killed (exit 0), one run at a time.
