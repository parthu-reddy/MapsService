---
name: diagnose-staging
description: Find the actual cause of a failed staging deploy or an unavailable capability from receipts, diagnostics and container logs.
---

# Diagnose staging

Read-only investigation. State causes only from what the logs show; label anything else a hypothesis.

1. For a ship, `python3 scripts/deploy/ship.py --status` names the last one's stages and error; its receipts are in
   `evidence/deploy/oracle-staging/ship/`. Then read the newest deploy receipt:
   `ls -t evidence/deploy/oracle-staging/stack/ | head`. `failed_stage`, `error`, `checks` and `restart_reasons` say what
   failed and why services restarted. A `*-up-failure/diagnostics.txt` holds container states and log tails captured at
   a failed `up`.
   - `web_sign_in` failed: `sign_in_served` in `scripts/deploy/stack.py` follows the files that the page's scripts name, to
     any depth, to find the shared sign-in screen, its scoped stylesheet and font. A screen moved to another chunk still
     passes; a missing file or wrong content type does not.
2. Read a service's logs on the VM (the SSH target lives outside git, in `.tools/deploy/oracle-staging/target.json`):

```bash
python3 - <<'EOF'
import sys
sys.path.insert(0, 'scripts/deploy'); import remote
t = remote.load_target()   # docker on the VM needs root: remote.run(root=True) uses non-interactive sudo
print(remote.run(t, "docker ps -a --format '{{.Names}} {{.Status}}'", 'diagnose', 'ps', root=True))
print(remote.run(t, 'docker logs --tail 120 <container-name> 2>&1', 'diagnose', 'logs', root=True))
EOF
```
3. Match the log to the source: find the emitting code (`git grep` the error text or `error_kind`) and read it.
4. Check `docs/development/COMMON-PITFALLS.md` for a matching entry (CP-098 covers image-swap uid/version/syntax breaks).

Report: the failing service, the exact log line, the code that emits it, and the proposed fix.

## Changes stay local for review

This skill runs commands; it does not change the repository unless a step says so. When a fix is needed, make it in the
working tree only: **never commit, push, stash, reset or switch branches**. Stop and report the diff (`git diff --stat`
plus the reason for each change) so the calling agent or the user reviews it. Other sessions share this checkout; touch
only the files the fix needs.
