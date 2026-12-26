# Phase 2 checklist

Needs Phase 1 and decision D4.

- [ ] **N2.1** Read every log on the way of one directions request. Write down each file and what it logs. Fix what holds a position.
- [ ] **N2.2** Failing Go tests, then `heading` on the first stop: request, limits, all engine paths, the avoided-roads key. Both routing contracts.
- [ ] **N2.3** Check on the real engine, a few requests only: the same start with opposite headings gives opposite first roads on a divided road.
- [ ] **N2.4** `reroute.ts`, tests first: when to ask, waits, giving up, coming back to the route.
- [ ] **N2.5** Join it to the trip and the driving view. Remove the Phase 1 press, except after three failures.
- [ ] **N2.6** Find out how the gateway makes the client key, and whether phones on one mobile network share a limit.
- [ ] **N2.7** Everything in [validation.md](validation.md).
- [ ] **N2.8** Ship page and server together after the user's yes. Each refuses the other's old shape.
- [ ] **N2.9** Two real trips with one planned wrong turn each. Then read the server's count of "busy" answers.
- [ ] **N2.10** `mistakes_and_improvements.md`.
