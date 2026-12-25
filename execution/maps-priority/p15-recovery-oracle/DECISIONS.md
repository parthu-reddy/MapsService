# P15 recovery and edge procedures — findings and decisions

Written 17 December 2026, before any run. Every fact below was read in the source or record named beside it; nothing was
probed on the VM.

## What exists (read in source)

- **F1. Staging backups are logical dumps, kept on the VM.** `stack.py backup --local` runs `pg_dump -Fc` of the Maps
  database into `/opt/maps/backups` (`operate.BACKUP_SCRIPT`). It keeps only the newest dump. `restore-check` restores
  into a scratch container and compares row counts (drilled 3 Dec 2026, 127 tables equal). The upload to Object Storage
  is blocked on H11a: no bucket recorded (`Phase11 HumanResponsibility/checklist.md`).
- **F2. Staging has no WAL archiving, so no point-in-time recovery between dumps.** The database service in
  `deploy/compose.production.json` has no `archive_mode`. The real PITR drill (`scripts/recovery/probe.py`,
  `docs/development/BACKUP-RECOVERY.md`) runs only in a local owned fixture. On staging the restore point is the dump.
  That fits P15-T031's wording ("database backup/PITR point T0") but makes the achievable RPO the dump interval.
- **F3. The independent security history is deployed.** The edge writes its security journal to the separate
  `security_journal` volume (`compose.production.json`, `cmd/maps-edge/recovery.go`). With `MAPS_RECOVERY_MODE=fenced`,
  a fresh fence starts with four closed scopes: areas, roads, controls and jobs (`cmd/maps-edge/recovery_paths.go`). The
  reconciler replays the journal every 5 s and opens a scope only after history, invalidation and verification pass.
  Without history it logs `journal_coverage` and stays closed (nine-resilience P15-T012 run).
- **F4. Administrator reapproval is not reachable on any deployed edge.** `recoveryfence.Fence.Reapprove` exists,
  but nothing in `cmd/maps-edge` calls it (searched: the only caller of `Reconcile` is `securityrecovery.Run`; `Reapprove`
  has no caller outside tests).
- **F5. Sessions are labouffe IdentityService sessions.** The edge validates every credential with the IdentityService
  on the Food Delivery VM (`internal/identity/java_client.go validate`). The absolute expiry is at most 15 minutes after
  issue (`exp <= iat + 15m`, line 288), and the idle expiry is 5 minutes (`load_users_vm.RESIGN_MARGIN_S` comment).
  Maps cannot revoke an identity session without calling that service.
- **F6. Secrets live in OCI Vault in the Maps tenancy, off the VM** (Phase 7). The origin certificate's private key
  exists only on the VM (`staging-gated/CHECKPOINT.md`: "the VM copy of the origin key is the only one").
- **F7. Edge facts for P15-T020.** Caddy redirects `http://HOST` to `https://HOST{uri}` with a permanent redirect
  (`deploy/Caddyfile.cloudflare`). Session cookies are `__Secure-`, `Secure`, `HttpOnly`, `SameSite=Lax`, on the base
  path (`internal/identity/bff.go:115`). Internal certificates renew only on `stack.py up/deploy`
  (`internal_ca.sh`: 365-day leaves, 30-day window), with no timer. No alert exists (Phase 11 monitoring item).
- **F8. No publisher or routing-control actor is configured for staging.** `config/deploy/oracle-staging.json` names none.
  The load users 481-490 are customers, owners of their own areas.

- **F9. Staging's security journal cannot be reconciled today (observed 18 Dec 2026, rehearsal 1).**
  - **Symptom:** with the intact journal mounted, every scope logged `journal_integrity` and none opened.
  - **Method:** recomputed each instance file's HMAC with the current key, on the VM with host python3. The key never
    left the VM; only match or mismatch and file dates were printed.
  - **Result:** 54 files, one genesis line per edge container since 1 Dec.
    - The four files of 1 Dec 2026 (09:02, 09:12, 12:51 and 16:08 UTC) do not match.
    - Every file from 2 Dec 06:08 on matches.
  - **Cause:** OCI Vault took over `maps-security-journal-key` on 2 Dec (commit 6a76d081b), so the earlier files were
    signed with an earlier key. `securityjournal.Load` fails the whole history on one unauthenticated file, by design
    ("a partial history is not proof").
  - **Consequence:** any fenced restore on staging stays closed in all four scopes, so Variant A cannot open.
  - **What the four files hold:** each is a single genesis line with no mutation entry. Setting them aside would drop
    no recorded security change.
  - **Growth:** the volume also gains one file per edge container start, without bound.

## What was built (Phase 1)

- **B1. `scripts/recovery/staging_restore.py`.** Each drill step is one bounded remote script with named lines and one
  receipt.
  - `restore` refuses without `--confirm destroy-maps-data`, and while any P13/P14 load container exists.
  - It verifies the dump's SHA-256, stops edge, spatial and routing, then `DROP DATABASE maps WITH (FORCE)` and
    `pg_restore --create`.
  - It restarts spatial and routing and leaves the edge stopped, so the restored grants can never be served before a
    fence exists.
  - Martin is not stopped: public tiles must stay up. Its restart count is recorded.
- **B2. The rest of `staging_restore.py`.**
  - `journal aside|back` moves the journal to a private tar beside the backups (SHA-256 checked) and back. Only the last copy taken
    aside, with nothing recorded since, comes back as the whole history.
  - `edge stop|fenced|normal` recreates only the edge with the recovery mode for that process. `stack.py up` would
    report `reused`.
  - `scopes` reads only the fixed recovery log fields.
  - `incident` declares T2.
  - `events` counts the area's revoke events.
- **B3. `scripts/recovery/drill_vm.py`.** The VM-side probe, reusing `load_users_vm`'s sign-in and HTTPS client:
  - `seed`: area, canary and viewer grant;
  - `revoke`: the acknowledged T1 revoke, timed;
  - `matrix`: six protected probes, the public immutable paths and the viewer's session view.
  It prints no phone, OTP, cookie, CSRF token or subject.
- **B4. `record.py`.** It judges the receipts against `bounds.json`.
  - It refuses a run with a step missing or repeated: a retry is a new RUN.
  - Gates are pass, fail or blocked. The administrator reapproval gate is blocked until F4 is resolved, and RPO/RTO is
    blocked until objectives are adopted. So no run can be recorded as passed before those decisions.
- **B5. `scripts/deploy/edge_drill.py`.** Anonymous public probes and pure judges for P15-T020: generated URLs,
  HTTPS redirect, eight open-redirect probes, conditional and range requests, cookies and the TLS window.

## Bounds fixed before any run (`bounds.json`)

- **R-B1. Actors: Dev customers 489 (owner) and 490 (viewer).** They are inside `load_users`' registry, so its
  cleanup removes the drill's data, and outside P14-T005's six users.
- **R-B2. Variant B holds at least 60 s** (12 reconcile attempts) before its probe matrix.
- **R-B3. Each reconciliation receipt is taken once, 120 s after the fenced start** (`reconcile_deadline_s`).
- **R-B4. Session policy (changed 24 Dec 2026, before any run of record): ended at the restore.** `staging_restore.py
  restore` deletes every browser session and revokes every worker credential the dump brought back, before any service
  starts. The recorder requires that proof and a dead pre-loss viewer session. The 900 s wait is gone.
- **R-B5. `public_paths` is the one open value.** Phase 2 fills it once, from the live bootstrap, before the run of
  record. The recorder refuses while it is null. Changed 25 Dec 2026, before any run of record: the style of 18 Dec
  answered 404 after later ships, so its address is the current one.

## Decisions needed from the user or operator

| # | Decision | Evidence | Blocks |
|---|---|---|---|
| R1 | **Adopted 20 Dec 2026: loss at most 3900 s, recovery at most 14400 s** (`config/operator/recovery-objectives.v1.json`; hourly backups are on since 25 Dec 2026, but recovery of a lost server has not been timed). Was: adopt an RPO and RTO (or keep declining). Draft: [RECOVERY-OBJECTIVES-DRAFT.md](../../../docs/development/RECOVERY-OBJECTIVES-DRAFT.md). | User declined on 26 Nov 2026 (`INPUT-DECISIONS.md`); F2 limits the achievable RPO to the dump interval | P15-T031, XC-T020, P15-T011, P15-T030 pass |
| R2 | **Settled 25 Dec 2026: a private Object Storage bucket**, hourly, 48 hourly and 14 daily kept (`config/deploy/backup.json`). The first backup restored from it with equal row counts in 92 tables. Was: **where off-VM backups live.** Either create H11a's bucket, or approve the Mac as the interim off-VM copy. | F1; H11a missing since 3 Dec | P15-T011 |
| R3 | **What counts as the "clean isolated environment".** No second VM exists. Options: (a) tear the Maps stack down on staging and rebuild it from images, Vault and backups, with hours of downtime; (b) a new OCI VM. | H7 allows destructive drills on Maps-owned data while staging (`INPUT-DECISIONS.md`, 3 Dec) | P15-T011 |
| R4 | **Decided by the user, 24 Dec 2026: only the user may reopen private features when the security history is lost.** The approval is a list signed with the user's own SSH key; the server holds only the public half (`internal/securityrecovery/reapprove.go`). The edge part, the plan and sign command (`scripts/recovery/reapprove.py`), the edge step and the recorder's gate are built, and the isolated drill passed with a throwaway key (24 Dec, `fence` 20261224T045330Z). The user has not provided the approver key. Was: who the recovery administrator is, and whether to build the reapproval path. Needs an edge operation that calls `Reapprove` under a named authority, for example a labouffe admin role or the release-admin config. | F4 | P15-T031 step 5, XC-T020 unknown-history branch |
| R5 | **Narrowed 25 Dec 2026:** the user left control withdrawal out, and publishing is closed on the server, so a run there covers grants only. Lost withdrawals of notes are shown by the isolated drill. Was: **A staging publisher and routing-control authority.** Needed to seed the lost publication withdrawal and routing-control withdrawal. Without one, the drill covers grant revocation only. | F8 | P15-T031 steps 1 and 4 in full |
| R6 | **The session invalidation policy.** Built 24 Dec 2026 and stricter than both options below: the restore step ends every old session itself (R-B4), without the Food Delivery VM. The user can still choose otherwise. Earlier proposal: keep the fence closed for at least the 15-minute absolute expiry, so every pre-loss session dies without touching the Food Delivery VM. The alternative is IdentityService session revocation, which uses that service. | F5 | P15-T031, XC-T020 |
| R7 | **Decided 18 Dec 2026: yes.** Reuse Dev customers 489/490 and the Dev OTP lookup on labouffe.in for these drills (`INPUT-DECISIONS.md`). It does not touch the Food Delivery VM's shell. | `load_users_vm.py` docstring | Phases 2 and 3 |
| R8 | **The certificate expiry alert.** Alert delivery is deferred (3 Dec). Either build the alert path, or accept a firing rule without delivery as the drill. **Decided by the user, 25 Dec 2026, and on `main` since the ship of that day.** `.github/workflows/certificate-alert.yml` runs `scripts/deploy/certificate_alert.py` every day once `main` has it, for both public certificates; GitHub emails its owner when it fails. The origin certificate is checked at each deploy only. | `INPUT-DECISIONS.md` item 4 | P15-T020 alert assertion |
| R9 | **Approve a short invalid-origin-TLS drill.** Swap the origin certificate for a non-matching one for about 5 minutes: Cloudflare must answer 526 and never serve over HTTP. Then put the original back by rename, because the key exists only on the VM (F6). This is a proxy change and a short outage. | F6, F7 | P15-T020 "invalid TLS does not fall back" |
| R10 | **Identity state backup.** IdentityService data is on the Food Delivery VM, which needs the user's permission each time. P15-T011 restores the Maps-side identity configuration (Vault secrets, adapter config); restoring identity state stays blocked unless the user approves. | memory `food-delivery-vm-ask-each-use`; F5 | P15-T011 identity part |

| R11 | **The four 1 Dec journal files signed with the pre-Vault key (F9).** Options: (a) move them, by script, into a private archive beside the backups on the VM: reversible, and they hold no mutation; (b) also change the product so that a key change starts a new journal generation instead of leaving unverifiable files, since a future key rotation would cause the same failure. The second rehearsal and every Phase 3 Variant A need (a) at least. **Decided (a) by the user, 18 Dec 2026; done 10:22 UTC** with `staging_restore.py journal retire` (RUN 20261218T102233Z): 4 files moved to `/opt/maps/backups/journal-retired-20261218T102234Z/` with SHA256SUMS; all 51 remaining verify by the step's own MAC and sequence check. The edge's Go loader has not yet read the cleaned journal: rehearsal 2's fenced start is that proof. (b) stays open. | F9; MAC comparison 18 Dec 2026 | P15-T031 Variant A, XC-T020, P15-T011, P15-T030 |

Not a user decision, but a risk Phase 2 measures:

- **K1. The restore window may outlast pre-loss sessions.** The viewer's session idles out 5 minutes after its last
  use, and the edge is stopped through the restore. If the restore plus Variant B's 60 s hold takes longer than that,
  the Variant B probes replay an expired session rather than a live one. The fence still has to hold, but the
  assertion "pre-loss sessions cannot yield protected data" is then shown only for expired sessions. Phase 2 measures
  the restore time. The run of record states which case it observed.
  Rehearsal 1 measured it: the database restored in 8.6 s, and the Variant B matrix still had a live pre-loss viewer
  session, 2.7 min after that session's last use. On staging's current data size K1 does not arise.
