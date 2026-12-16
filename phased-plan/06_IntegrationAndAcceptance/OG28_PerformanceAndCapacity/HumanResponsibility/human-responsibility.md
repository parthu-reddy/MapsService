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


## Next-nine combined-contract dependency — 1 November 2026

No new upload, physical device, paid host or production activation is requested. The Java implementation is assigned to the other agent. Supply the actual reviewed versioned principal/scoped-client/current-session contract and isolated combined root/subpath evidence listed in [the detailed Java handoff](../../../../docs/integration/JAVA-CHANGE-REQUIREMENTS.md#next-nine-acceptance-return-requirements--1-november-2026). Required outputs: non-secret source/config/tool hashes, exact commands, audience/key/header/session negatives, expiry/revocation and dependency-denial observations, actual route ownership and proof locations. Never place credentials here.

Maps inspects the returned contract/proof before wiring its Go/TypeScript adapters, then executes original variants in `evidence/acceptance/maps-next-nine/20261101T073038.306428Z/remaining-four.json`. Received historical Java source locations do not count as supplied current contract/proof. This blocks only those four original combined variants; independent Maps verification continues.


## 1 November 2026 — delegated workload target adopted

The workload choice is provided by explicit user delegation; `config/operator/production-workload.v1.json` (SHA-256 `2ec1c4fcb6e5ad3532312ce2cb680af7f3be107635f6ce507309a64a2b161b1e`) adopts200logicaltileRPS+20dynamicRPS,25sessions and at most20percent build-inducedp95increase while every absolute endpoint target still passes. This is an agent-recorded chat decision, not an uploaded resource or measured rating. No further rate/latency choice is requested. Admitted representative data/current protected workflows, measured30minute load/8hoursoak, deployment inventory and any funded budget remain open; no paid provisioning is authorized.

## H28-LOAD — Temporary origin access for load runs — 3 December 2026

Decision 3 December 2026 (`docs/development/INPUT-DECISIONS.md`, "Staging load path…", item 1). OCI ingress on 443
allows only Cloudflare's ranges (H8b), so load cannot reach the origin directly.

**Steps (Oracle Cloud console, Maps tenancy):** Networking → Virtual cloud networks → `vcn-maps` → Security lists →
the default security list → Add ingress rule: stateful, source CIDR `<operator Mac IP>/32`, TCP, destination port 443,
description `maps-load-temporary`. The IP the VM saw for this Mac on 3 Dec 2026 was a `152.57.x.x` address (masked); it is a mobile
carrier address and may change, so the agent re-reads it over SSH just before asking and before each run.

**Give the agent:** a message that the rule exists. The agent then opens the host firewall for the same /32, runs the
load procedures serially, closes the host rule, and asks you to delete the OCI rule. `stack.py verify` must pass again
afterwards (its `exposure` check fails by design while the rule exists).

**Blocks:** P14-T004, P14-T005, P14-T006, P14-T007, P14-T017, P14-T018, P14-T020 runs on the Oracle staging VM. Not
needed for P15-T020 or P12-T029, which go through Cloudflare by design.

## H28-GEN — A same-region load-generator host for P14-T004 — 16 December 2026

P14-T004's run of record (`20261216T035907Z`) failed on staging. The generator shared the 4-CPU VM with the stack it
measured, and the VM ran 94.9% busy, so 9,275 offers were dropped (`execution/maps-priority/p14-t004-oracle/`, E14).

The user then chose this Mac as the generator host (16 Dec 2026). The measured Mac-to-VM path carries at most about
27 Mbps, against the ~448 Mbps the 500/s mix needs (E15), so it cannot be used.

Asked whether to rerun from a new OCI VM in the same region, the user answered on 16 Dec 2026: "I don't have 'OCI VM'
for now."

**Open input:** a separate generator host with a fast path to the staging VM, such as a VM in the same OCI region. It
needs at least the mix's ~448 Mbps toward it and about 2 cores for the generator.

**Give the agent:** the host and its SSH access (never credentials in documents).

**Blocks:** a passing rerun of P14-T004. Until then the run of record stays failed, and the ledger stays at 485/507.
