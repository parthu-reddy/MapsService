# Phase 3 checklist

Needs Phase 1 and decision D5 (the plan's default, English). Built 26 December 2026, on the branch `claude/live-navigation-7c3967`; live since 26 December 2026, 21:03 IST (`6f2e2de30`).

- [x] **N3.1** Record one real engine answer for car, walking and cycling. Look at the three texts, their length and what is missing. Done on the pinned engine and India graph: 341 turns on 17 routes. The longest text has 96 bytes. The three answers are in `internal/routinggraph/testdata`.
- [x] **N3.2** Check whether routes saved before the change still open. Tell the user before changing the answer. Done: they still open.
- [x] **N3.3** Failing Go tests, then the three fields, with limits. Both contracts, saved routes, `directions.ts`.
- [x] **N3.4** `cues.ts`, tests first: what to say and when, from progress and speed. Pure.
- [x] **N3.5** `speaker.ts` with a fake browser voice: first speech in the press, local voices only, replacing, recovering.
- [x] **N3.6** Mute and Turn voice on in the driving view.
- [x] **N3.7** Everything in [validation.md](validation.md). Done, except the real drives.
- [x] **N3.8** Ship page and server together after the user's yes. Done. Live answers hold the three texts, and the made-up trip spoke its turns, "You left the route" and "New route" through a made-up voice, and nothing after End.
- [ ] **N3.9** Two real trips. Answer: silent switch, music, Bluetooth in the car, voice after a lock, too early or too late, how fast the voice speaks, whether a replaced sentence is followed at once by the new one, and on Android which voice speaks and whether it needs a connection.
- [x] **N3.10** `mistakes_and_improvements.md`. Written; the real trips add to it.
