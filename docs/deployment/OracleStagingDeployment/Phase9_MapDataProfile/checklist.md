# Phase 9 checklist

- [ ] Enumerate every function the two harness stacks contribute (AST walk of both files) and map each one to a
      `stack_build.py` function or a reason it stays test-only.
- [ ] Implement the promoted functions; make the local stack use them; local `up --map-data` passes the same checks
      as the server.
- [ ] Unit tests: fixture admission refusal (`production_admitted` true or absent → refused), release hash
      calculation matches `web()`, transfer reuse by hash.
- [ ] Deploy with synthetic data; `verify --map-data` green.
- [ ] H6 recorded before any non-synthetic data is prepared for this host.
