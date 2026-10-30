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
