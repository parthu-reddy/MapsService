# Human responsibilities

## 28 October 2026 — staging environment unavailable

The user confirmed that no staging environment is available yet. The recorded
4 CPU / 24 GB RAM / 200 GB target is a requested resource budget, not a runnable
environment or measured capacity. No environment or resource was uploaded or
copied; no provisioning is requested by this record.

When an environment is available, provide its nonsecret hostname or project name,
intended regional workload and operator-approved run window in
`resources/staging-target.md`. Agents will prepare and record exact build/source/
schema hashes, fixture IDs, commands, resource measurements and outcomes before
requesting review of the concrete deployed run. Keep credentials, DSNs and keys
out of documents; use the established secret mechanism.

This missing target blocks the applicable deployed load/soak/capacity, full
version/backfill/rollback and backup/PITR/failure-drill acceptance. It does not
block independent local Maps engineering, and does not turn fixture results into
deployed acceptance. Receipt, validation and admission stay separate.


## 30 October 2026 — local host execution capacity

The agent observed16GiBphysicalRAM, about13GiBswapuse and loadaverages above150 while current native readiness refused; the exact earlier failure cause remains unknown. Evidence: `evidence/acceptance/next18/20261030T040914.109098Z/host-resource-pressure.json`. Agent-owned test fixtures were cancelled/removed; existing Maps providers and unrelated applications were preserved. No new machine, paid provisioning or upload is requested.

When resuming, make a suitable local test window available by closing only workloads you choose to stop, or provide an already-authorized local host. Agents must rerun read-only host measurements and the existing bounded fixture; low load alone does not establish acceptance. Required outputs are a fresh resource receipt and successful current native/browser/actual-application/CI reports under unchanged limits. This currently blocks heavy acceptance verification in the original18batch; it does not convert source/Java requirements into host-only gates. No host-capacity action or resource has yet been provided by a human.


### Local capacity resolved by subsequent agent verification — 30 October 2026

The earlier pressure receipt is historical. Subsequent current serial native/browser/three-application/CI runs succeeded under their unchanged limits; exact reports are listed in the original-18 summary. No human host output was supplied or is now requested. This clears only the temporary local execution restriction. The missing staging target and its deployed acceptance gates remain separate.


## 30 October 2026 — independent local physical recovery

The agent completed the isolated physical encrypted-backup/PITR/corruption/fallback drill using only owned local databases and ephemeral fixture keys. Native proof: `evidence/acceptance/backup-recovery/20261030T142928.537559Z/native-3/report.json`. This needs no human upload or key. Receipt and technical validation do not admit deployed recovery, real key custody or source/Java serving. The missing staging target blocks only the applicable deployed and full environment variants; it does not block the three original local procedures selected here. Full security-history reconciliation and complete environment/identity recovery remain pending independently. Do not place real backup keys in these resources or documents.


## Next-nine combined-contract dependency — 1 November 2026

No new upload, physical device, paid host or production activation is requested. The Java implementation is assigned to the other agent. Supply the actual reviewed versioned principal/scoped-client/current-session contract and isolated combined root/subpath evidence listed in [the detailed Java handoff](../../../../docs/integration/JAVA-CHANGE-REQUIREMENTS.md#next-nine-acceptance-return-requirements--1-november-2026). Required outputs: non-secret source/config/tool hashes, exact commands, audience/key/header/session negatives, expiry/revocation and dependency-denial observations, actual route ownership and proof locations. Never place credentials here.

Maps inspects the returned contract/proof before wiring its Go/TypeScript adapters, then executes original variants in `evidence/acceptance/maps-next-nine/20261101T073038.306428Z/remaining-four.json`. Received historical Java source locations do not count as supplied current contract/proof. This blocks only those four original combined variants; independent Maps verification continues.


## Oracle staging recovery and edge drills — 17 December 2026

Prepared in [`execution/maps-priority/p15-recovery-oracle/`](../../../../execution/maps-priority/p15-recovery-oracle/README.md)
for P15-T031, XC-T020, P15-T011, P15-T030 and P15-T020. Each decision, with its evidence and what it blocks, is in that
folder's [DECISIONS.md](../../../../execution/maps-priority/p15-recovery-oracle/DECISIONS.md) (R1-R10).

User decisions:
- **R1:** adopt an RPO and RTO ([draft](../../../../docs/development/RECOVERY-OBJECTIVES-DRAFT.md)).
- **R4:** name the recovery administrator, and approve building the edge reapproval path.
- **R5:** name a staging publisher and routing-control authority.
- **R6:** adopt the session invalidation policy (fence held for the 15-minute absolute expiry).
- **R7:** confirm reuse of Dev customers 489/490 and the Dev OTP lookup. *Provided 18 Dec 2026.*
- **R8:** the expiry alert.
- **R9:** approve the short invalid-origin-TLS drill.
- **R10:** the identity state backup, which needs the Food Delivery VM, asked each time.
- **R11:** set aside the four 1 Dec security-journal files signed with the pre-Vault key, and decide whether a key
  change should start a new journal generation (found 18 Dec 2026).

Operator decisions:
- **R2:** off-VM backup storage (H11a bucket, or the Mac).
- **R3:** the clean environment for P15-T011 (in-place rebuild on staging, or a new VM).

Required outputs are the user's answers in chat, recorded in `docs/development/INPUT-DECISIONS.md`. For R1 the agent
then writes `config/operator/recovery-objectives.v1.json`. No upload, key or credential belongs here.
