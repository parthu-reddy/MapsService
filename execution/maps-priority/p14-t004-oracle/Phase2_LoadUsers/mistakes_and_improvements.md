# Phase 2 mistakes and improvements (observed, 16 December 2026)

## Mistakes

1. **The plan assumed the six T005 sessions could be reused.** They had passed their idle expiry, so all ten users
   signed in fresh: 20 sign-in tokens from the one loopback client, inside the gateway's 30 per client per hour, but
   more than the four new sign-ins the plan expected. Check the session state before planning around reuse.

## Improvements

- Reusing `load_users.py` (sign-in, approve, cleanup) for ten users needed only the user range and per-procedure write
  quotas; the three receipts (sign-in passed, approve 10 with 0 conflicts, cleanup 0 remaining across 15 counts) came
  from the existing tool.
