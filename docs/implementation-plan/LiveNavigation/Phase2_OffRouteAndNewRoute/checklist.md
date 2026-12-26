# Phase 2 checklist

Needs Phase 1 and decision D4. Built 26 December 2026, on the branch `claude/live-navigation-7c3967`; live since 26 December 2026, 21:03 IST (`6f2e2de30`).

- [x] **N2.1** Read every log on the way of one directions request. Write down each file and what it logs. Fix what holds a position. Done: none does ([plan](plan.md), "The logs on the way").
- [x] **N2.2** Failing Go tests, then `heading` on the first stop: request, limits, all engine paths, the avoided-roads key. Both routing contracts. Done. The path for accepted controls uses the same function as the avoided roads; an accepted policy cannot be made in a unit test.
- [x] **N2.3** Check on the real engine, a few requests only: the same start with opposite headings gives opposite first roads on a divided road. Done on the pinned engine and India graph, 26 December 2026: at four places in Bengaluru opposite headings gave opposite first roads, in both request formats.
- [x] **N2.4** `reroute.ts`, tests first: when to ask, waits, giving up, coming back to the route.
- [x] **N2.5** Join it to the trip and the driving view. Remove the Phase 1 press, except after three failures.
- [x] **N2.6** Find out how the gateway makes the client key, and whether phones on one mobile network share a limit. Done: by address, so they can.
- [x] **N2.7** Everything in [validation.md](validation.md). Done, except the real drives.
- [x] **N2.8** Ship page and server together after the user's yes. Each refuses the other's old shape. Done with Phase 3. A made-up trip on the live site, on an emulated iPhone, left its route and got exactly one new one by itself, 3 s after the page noticed.
- [ ] **N2.9** Two real trips with one planned wrong turn each. Then read the server's count of "busy" answers.
- [x] **N2.10** `mistakes_and_improvements.md`. Written; the real trips add to it.
