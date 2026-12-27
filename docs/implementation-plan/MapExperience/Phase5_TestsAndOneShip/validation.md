# Phase 5 validation

```bash
python3 scripts/dev/ci.py
python3 scripts/dev/repository_guard.py
python3 scripts/deploy/preflight.py
node scripts/testing/staging_main_checks.mjs     # after the ship
python3 scripts/deploy/national_services_check.py # after the ship
```

- The live check gets two cases: "keerthi rendezvous" gives the place at 77.6703, 12.9905 first, and Homes at Pai Layout gives only homes.
- After journey 2 and 3 the account holds what it held before: counted, not assumed.
- **Seen to fail:** journey 1 on the present version, before the change.
- Anything not run is listed as not tested, never as passed.
