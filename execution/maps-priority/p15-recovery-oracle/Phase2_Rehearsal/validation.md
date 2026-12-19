# Phase 2 validation

1. Every step of Phase 3 produced exactly one receipt with `ok: true`, except gates the rehearsal is known to fail (the
   session window, step 13).
2. `record.py RUN --check` exits without `refused`, and every gate other than `preloss_sessions_invalidated`,
   `variant_b_administrator_reapproval` and `rpo_rto` is `pass`. A failing gate is a tooling or product finding: record it,
   fix it under Phase 1's rules, and do not start Phase 3 until a rehearsal passes those gates.
3. `stack.py verify` passes after `edge normal normal RUN`, and `load_users.py cleanup` leaves 0 drill rows.
4. `bounds.json` differs from its Phase 1 commit only in `public_paths`.
