# Phase 8 checklist

| | Item | Model |
| --- | --- | --- |
| [x] 8.1 | `validate.py 1` to `7`; full CI once | Haiku |
| [x] 8.2 | Whole difference read; findings fixed | Opus review |
| [x] 8.3 | Scan before the push | Sonnet |
| [x] 8.4 | User's yes, then one ship | User; Haiku |
| [x] 8.5 | All `--live` checks; logs of the first hour read for the new tile causes | Haiku; Opus reads |
| [x] 8.6 | README, pitfalls, out-of-date list, lessons | Sonnet |

Closed on 29 December 2026.

- **Code:** the full CI passes on `5bae637e1`: 25 stages and the repository guard. Every validator passes, except the certificates (3.0) of phase 3, which wait for the user; `validate.py 8` stays red until they are renewed. The user chose a monthly image scan instead of a weekly one on 29 December, and the check asks for that now.
- **Review:** a fresh Opus review of the whole difference since `2c3823209` found eleven points and no serious one. All are repaired, except eight inline hashes in seven operator commands under `cmd/`. `digest.Hex` would fit them; they give the same result, so they wait for the next change of those commands and not for a ship of their own.
- **Live:** `5bae637e1` with pins `f07289032`, 10:10 IST. All 32 page checks and the live checks of phases 1, 2 and 7 pass. The services logged no error after the ship.
- **Found in the logs, older than this plan, repaired:** one valid car route in Jaipur always answered 503 (`jaipur_1` in `scripts/performance/p14_oracle.py`). Cause and fix: CP-187 in `docs/development/COMMON-PITFALLS.md`; live since 29 December 2026.
- **Not known:** one of 1,016 deploy tests failed once and its name was lost. A likely cause was found and repaired later; see the lessons.
- **Last ship:** `1bccc0789` with pins `69ab0834a`: full CI passes, all 32 page checks pass. It took 493 s (budget 480 s); dispatch to pins 319 s (budget 300 s).
- **Repaired with the last ship:** a cancelled engine that sometimes lived one second too long, two tests and the second dispatch of `ship.py`; see the lessons.
