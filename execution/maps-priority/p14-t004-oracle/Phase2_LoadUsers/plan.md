# Phase 2: ten load users on staging

E5 needs users 481–490. Users 481–486 are approved editors already (P14-T005 Phase 2). For 487–490, run the existing
commands, which now cover all ten:

```bash
python3 scripts/performance/load_users.py sign-in
```

```bash
python3 scripts/performance/load_users.py approve
```

```bash
python3 scripts/performance/load_users.py cleanup
```

- `sign-in` reuses the six valid sessions and signs in only the four new users: 8 of the loopback client's 30 gateway
  sign-in tokens per hour, against a local budget of 14.
- `approve` adds editor actor rows. It is idempotent for the six existing users.
- `cleanup` must leave 0 rows in all 14 foreign-key closure tables, for all ten users.

Receipts go to `evidence/P14/P14-T005/load-users/`, the commands' existing folder. The load users serve both procedures.
