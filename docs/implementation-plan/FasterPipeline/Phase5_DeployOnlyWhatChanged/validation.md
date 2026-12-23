# Phase 5 validation

**Finished. Do not run these again** (user, 23 December 2026). They are the record of what was checked.

```bash
python3 -m unittest tests.deploy.test_service_inputs tests.deploy.test_stack_rollout tests.deploy.test_stack_configure tests.deploy.test_operate
python3 scripts/testing/mutate.py tests/deploy/mutations/pipeline5.json --out <folder>   # also pipeline5_checks.json and pipeline5_web.json
python3 scripts/deploy/stack.py deploy --expect-noop
python3 scripts/testing/pipeline_checks.py phase5 --receipt <deploy receipt> [--receipt <another> ...]
```

`pipeline_checks.py phase5` judges every receipt given; among them it needs one app-only and one no-change deploy. It asserts:

- **restarts_match:** the containers recreated are exactly the services whose image, definition, mounted files or secrets changed, computed separately from the receipt.
- **mounts_are_current:** for every running container, each mounted file seen from inside has the hash of the deployed file. This is the check for the 1 December fault.
- **database_kept:** the database container is the same before and after an app-only deploy, and the migrations still ran.
- **same_checks:** the receipt has every check name the baseline deploy had, and all pass.
- **one_secrets_pass:** the receipt shows one pass, and the CA key search ran.
- **within_budget:** an app-only deploy takes 150 s or less, and a no-change deploy 60 s or less.

Planted defects: leave the Caddyfile out of the proxy's list; compare content but not inode; skip migrations when the database is kept; drop one map check.
