---
name: archive-and-cleanup
description: Idle-boundary housekeeping: move cold evidence to the external drive (or queue it), then audit disposable caches.
---

# Archive and clean up

Run at an idle boundary when SSD space is low (`df -h /`).

```bash
python3 scripts/maintenance/archive_when_mounted.py run      # moves to /Volumes/Parthu, or queues if not mounted
python3 scripts/maintenance/archive_when_mounted.py status
python3 scripts/maintenance/cleanup.py --docker              # audit only: lists what it would remove
```

- The archive planner needs Docker running (`probe_failed:docker` otherwise: start Docker Desktop and rerun).
- Drive absent: the run is queued and its LaunchAgent completes it on reconnect. Never move data by hand.
- `cleanup.py --apply` and `clone_retire.py` remove data: report the audit and run them only on the user's go-ahead.
- Never run global `docker system prune`. Keep the `maps-local-identity` stack, its images and build cache.

Report the bytes moved, the queue state and the cleanup audit.
