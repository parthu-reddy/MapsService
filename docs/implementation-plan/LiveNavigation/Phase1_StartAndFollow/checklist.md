# Phase 1 checklist

D1, D2 and D3 are decided (26 December 2026). Built and tested on this Mac only; N1.10 and N1.11 are open. Read CP-012, CP-039 and CP-047 in `docs/development/COMMON-PITFALLS.md` first.

- [x] **N1.1** `tests/map/drive.mjs`: a drive made from a route. Seeded noise, speed, gaps, wrong turns, stops at lights. No real person's trip.
- [x] **N1.2** `progress.ts`, tests first: snapping, windows, direction, next turn, time left, off the route, arrival.
- [x] **N1.3** `trip.ts`, tests first: every state and every way out of it.
- [x] **N1.4** `useTrip.ts` with a fake device: one watch only, stopped on every end, screen lock asked again after hiding.
- [x] **N1.5** `useTripCamera.ts` and the route line in two colours.
- [x] **N1.6** `DrivingView.tsx`, Start on the route card, the first-time words, Route from here, the Back question. Texts go in `copy.ts`.
- [x] **N1.7** Change the Locate and Help texts and `docs/development/CLIENT-COMPATIBILITY.md` to the new privacy rules.
- [x] **N1.8** Everything in [validation.md](validation.md), each new check seen failing once.
- [x] **N1.9** Look at the pictures: phone and desktop, light and dark, 200% text, against [the mockup](../mockup.html).
- [ ] **N1.10** Ship after the user's yes.
- [ ] **N1.11** Two short real trips (D7). Write down each wrong turn, lost position and false "left the route". Set the numbers in `plan.md` from them.
- [x] **N1.12** `mistakes_and_improvements.md`.
