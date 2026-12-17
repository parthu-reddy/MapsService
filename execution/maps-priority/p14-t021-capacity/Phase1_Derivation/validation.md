```bash
python3 -m unittest tests.performance.test_p14_t021
python3 scripts/testing/mutate.py tests/performance/mutations/p14_t021.json --out evidence/P14/P14-T021/mutations/<stamp>
python3 execution/maps-priority/p14-t021-capacity/envelope.py    # expect: blocked on g6, g7 only
```
