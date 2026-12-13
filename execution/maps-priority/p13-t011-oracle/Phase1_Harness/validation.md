# Phase 1 validation

1. `node --test tests/performance/mixed-public-load.test.mjs` — 7 pass, including HTTPS staging mode, wrong-name
   certificate refused, invalid staging configuration refused.
2. `python3 -m unittest tests/performance/test_p13_oracle.py` — every original assertion is named and each failure
   mode fails its own assertion; VM scripts carry the D1 quotas.
3. `python3 scripts/performance/p13_oracle.py --baseline-seconds 120` on the VM: report.json parsed; engineering_only
   true; no stage error; cleanup "removed"; `docker ps -a --filter label=maps.p13-oracle=<run>` empty afterwards.
