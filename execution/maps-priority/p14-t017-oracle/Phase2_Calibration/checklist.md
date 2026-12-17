# Phase 2 checklist

- [ ] VM clear (P14-T007 session) and K10 answered by the user.
- [ ] `caffeinate -i python3 scripts/performance/p14_oracle.py --procedure P14-T017 --seconds 600`
- [ ] Controller assertions all true; cleanup 0.
- [ ] `python3 execution/maps-priority/p14-t017-oracle/record.py <RUN> --check --scaled` judged every gate.
- [ ] Drop latency, cached ratio, peak connections and generator lag recorded here.
