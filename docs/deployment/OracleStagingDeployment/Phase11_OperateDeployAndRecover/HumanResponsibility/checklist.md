# Phase 11 human checklist

| Item | Status | Evidence |
|---|---|---|
| H11a backup bucket, namespace and policy | missing | Run `scripts/deploy/oci_backup_bucket.py` in Cloud Shell. `target.json` has no `maps_backup_bucket` (checked 3 Dec 2026) |
| H7 block volume | provided | 100 GB volume attached by the user; agent verified it empty, formatted and mounted it (UUID `1d144b0b-cfcf-419d-9336-f5248e47723a`), see Phase 11 `checklist.md` H7 item |
| H7 staging designation | provided | user answer 3 Dec 2026, recorded in `docs/development/INPUT-DECISIONS.md` ("Oracle as staging, compressed bodies, OSM India", item 1): the VM counts as staging for now; ask again before destructive drills once it is declared production |
| H11b alert delivery | withdrawn | user, 3 Dec 2026: alerts deferred during testing; reuse CommunicationIntegration when built |
