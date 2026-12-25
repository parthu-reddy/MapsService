# Phase 4 — P15-T011 (full environment restore, RTO), then P15-T030 (final recovery)

## P15-T011

Original: "Clean isolated environment, object manifests, DNS/secrets/config/identity backups and recovery access exist.
Restore dependencies and compatible data/graph/assets; run public/editor critical journeys from declared incident
start." The RTO must include useful service, data and ACL recovery, not just container start. Missing key, object or
identity recovery is a failed or blocked gate with an explicit next action.

What each input is on staging (read in source; DECISIONS F1-F6):

| Input | Source of the restore | State |
|---|---|---|
| Images | OCIR `hyd.ocir.io/axboggo7hxqm/maps`, pinned in `deploy/pins/` | available |
| Config | this repository at the pinned commit (`stack.py configure`) | available |
| Secrets | OCI Vault in the Maps tenancy (`vault_secrets.sh`) | available off the VM |
| Internal CA | reissued by `internal_ca.sh` on `up` | regenerated; old leaves are not restored |
| Origin certificate and key | only on the VM (F6) | **lost with the VM**: the user reissues it in Cloudflare (Phase 8 step) |
| Maps database | hourly backup in the bucket; `stack.py backup-fetch` brings it to a server | available off the VM since 25 Dec 2026; restored into a scratch database on the same server, not on a new one |
| Security journal | volume on the VM; its hourly copy is in the bucket beside the database | available off the VM since 25 Dec 2026. The copy cannot show what was acknowledged after it, so whole-VM loss is still Variant B: the user's approval opens the private features |
| National data (basemap, routing, postal, search builds) | `.tools/national` on the Mac (memory: deploy source) and the Phase 12 transfer tools | available off the VM; transfer time to be measured |
| DNS | Cloudflare A record to the VM's public IP | unchanged on in-place rebuild; a new VM needs a user DNS change (no Cloudflare change by agents) |
| Identity state | IdentityService on the Food Delivery VM | not restored (R10); the live service is the current authority |

Steps once R3 is decided (R1 and R2 are settled) (R3 option (a), in place, shown):

1. Take a fresh `stack.py backup`; it goes to the bucket. Check it with `stack.py restore-check latest`. A new VM must first be let into the bucket (`oci_backup_bucket.py --instance`).
2. Declare the incident (`staging_restore.py incident RUN`). Tear the Maps compose project down, removing its volumes
   (database, journal, proxy data), the runtime directory and the national data directories. This needs a
   `stack.py teardown`-style step that does not exist yet; it will be written and tested before the run, under Phase 1's
   rules. Bounded to the Maps project label; never a global prune.
3. Restore in dependency order with the existing tools: `host_setup.py --check`, the national data transfer,
   `stack.py deploy`, then `stack.py backup-fetch` and `staging_restore.py restore`. The edge then starts fenced. The
   journal's hourly copy may lack changes, so this is Variant B.
4. Reopen: under R4/R6 (administrator reapproval, or the session window plus journal), then `stack.py verify`, the
   `check-staging` skill's public checks and the Phase 3 probe matrix for current ACL state.
5. RTO = the moment every critical journey passes − the incident. Each stage is timed from its receipts.

Blocked parts stay named: origin certificate reissue (a user step), identity state (R10).

## P15-T030

Precondition: "full core predecessor closure is available". It runs last, after every other core row in the ledger is
closed, and repeats Phase 3's run with the user edits current at that time. It is listed here so the sequence is
explicit. No step is prepared beyond reusing Phases 3 and 4. Its "no speculative mistakes file or fabricated pass" rule
applies to this folder too.
