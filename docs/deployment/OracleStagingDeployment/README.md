# Maps production deployment plan (maps.labouffe.in) — 1 December 2026

Deploy Maps to the Oracle server the user provided on 1 December 2026, and serve it in production at
`https://maps.labouffe.in` (Cloudflare-proxied, Full (strict)). It follows the deployment standards of the user's Food
Delivery projects; [PRODUCTION-STANDARDS-GAP.md](PRODUCTION-STANDARDS-GAP.md) lists each one and where Phases 1–5
differed. The user's four decisions are recorded in
[INPUT-DECISIONS.md](../../development/INPUT-DECISIONS.md#production-deployment-at-mapslabouffein--1-december-2026). The host, login user and SSH key path are kept **outside Git** in `.tools/deploy/oracle-staging/target.json`
(gitignored, mode 0600). The private key stays at the user's own path and is never copied, logged or committed.
`scripts/deploy/validate_plan.py` fails if a tracked file holds a private key or the target address.

## What was measured (not assumed)

Receipt: `evidence/deploy/oracle-staging/inventory/20261201T054053Z.json`, written by `scripts/deploy/inventory.py`.

| Fact | Value | Consequence |
|---|---|---|
| OS / kernel | Ubuntu 22.04.5, 6.8.0-oracle | Docker's apt repo for jammy |
| Architecture | aarch64 (Neoverse-N1), 4 cores | Matches `config/toolchain/stack-images.json`, which pins **linux/arm64** images, and the Apple-silicon build host. Images built locally run unchanged. |
| Memory / swap | 23 GiB / none | Compose memory limits sum to 2,848 MiB (production, `map-data` included) + 1,344 MiB (identity overlay), about 4.1 GiB; add a 4 GiB swap file as a guard only |
| Disk | 45 GB root, 43 GB free, no other volume | Enough for the synthetic stack. **Below the 200 GB target** in `config/acceptance-deployment-target.json`; capacity procedures need a block volume (Phase 7, user action). |
| Installed | python3 only at first; **now** Docker 29.10.1, Compose 5.8.1, 4 GiB swap (Phase 2, 1 Dec) | Pinned and held; see Phase 2 receipts |
| Network | only 22 listening; INPUT allows 22 then REJECT; FORWARD ended in REJECT; `netfilter-persistent reload` **appends** (`IPTABLES_RESTORE_NOFLUSH=yes`) | Phase 2 removed the REJECT, added `DOCKER-USER`, applies live rules with a flushing restore, and proved it across a reboot |
| SSH | key only (`passwordauthentication no`), passwordless sudo for `ubuntu` | Non-interactive automation works |

## Shape of the deployment

Production: browser → Cloudflare (`maps.labouffe.in`, Full (strict)) → Caddy on the Maps VM with a Cloudflare Origin
CA certificate, reachable only from Cloudflare's ranges → Java ApiGateway (`maps` profile) → Go edge, spatial and
routing → PostGIS (`deploy/compose.production.json`). The edge calls the **labouffe.in IdentityService** on the
labouffe server over mTLS on 8446, so users sign in with their labouffe accounts (Phase 10). Images come from GitHub
workflows through the Maps tenancy's OCIR (`hyd.ocir.io/axboggo7hxqm/maps`), pinned by tag and digest (Phase 6). Secrets come from OCI Vault in the Maps account (Phase 7).

Phases 3–5 first built a private deployment: images built on the Mac and sent over SSH, secrets generated on the Mac,
a co-located stand-in IdentityService with synthetic OTP, and access through an SSH tunnel. It works (Phase 5 verify
13/13) and remains the operator path until the phases that replace each part pass. Each replaced code path is then
deleted, not kept beside the new one.

## Phases (ordered by dependency)

| Phase | Delivers | Blocked by |
|---|---|---|
| [Phase1_TargetAccessAndInventory](Phase1_TargetAccessAndInventory/plan.md) | Gitignored target, SSH helper, inventory receipt, plan guard | — (**done**) |
| [Phase2_HostBaseline](Phase2_HostBaseline/plan.md) | Pinned Docker/Compose, swap, Docker-safe firewall, log limits; idempotent `host_setup.py` | Phase 1 (**done** 1 Dec) |
| [Phase3_ImagesAndTransfer](Phase3_ImagesAndTransfer/plan.md) | Mac-built images, resumable transfer | Phase 2 (**done** 1 Dec; replaced by Phase 6) |
| [Phase4_ConfigSecretsAndCertificates](Phase4_ConfigSecretsAndCertificates/plan.md) | Mac-generated secrets and certificates, compose env, web build | Phase 3 (**done** 1 Dec; secrets replaced by Phase 7) |
| [Phase5_StackRolloutAndAccess](Phase5_StackRolloutAndAccess/plan.md) | Stack up, tunnel access, verify, recreate on config change | Phase 4 (**done** 1 Dec, tunnel mode; HTTPS moved to Phase 8) |
| [Phase6_RegistryImages](Phase6_RegistryImages/plan.md) | GitHub workflows → Maps-tenancy OCIR (`hyd.ocir.io/axboggo7hxqm/maps`), tag + digest pins, pull-only VM | Phase 5; H6a registry credentials (**done** 1 Dec; all 10 containers on pinned digests) |
| [Phase7_VaultSecretsAndInternalCA](Phase7_VaultSecretsAndInternalCA/plan.md) | Secrets from OCI Vault (instance principals), internal CA on the VM | Phase 6; H7a Vault |
| [Phase8_CloudflareIngress](Phase8_CloudflareIngress/plan.md) | Origin certificate, Cloudflare-only ingress, real client IP, verify via the hostname | Phase 7; H8a certificate, H8b OCI ingress |
| [Phase9_MapDataProfile](Phase9_MapDataProfile/plan.md) | `map-data` profile with synthetic fixtures | Phase 8; real data needs H6 |
| [Phase10_LabouffeIdentity](Phase10_LabouffeIdentity/plan.md) | Sign-in with labouffe accounts over cross-server mTLS; stand-in removed | Phase 8; H10a Java PRs merged and deployed, 8446 ingress |
| [Phase11_OperateDeployAndRecover](Phase11_OperateDeployAndRecover/plan.md) | One-command deploy, digest check, rollback, reconcile, deploy log, backups to Object Storage, monitoring | Phase 8; H11a bucket, H7 disk |
| [Phase12_NationalServices](Phase12_NationalServices/plan.md) | Real all-India postal, place search and routing through the release service; capabilities true | Phases 6–9, 11; ApiGateway release policy; H12a only for address/POI search |

## Automation rule for this plan

Every repeatable step is a script under `scripts/deploy/`, idempotent and with a `--check` mode used by `validation.md`.
Results are receipts under `evidence/deploy/oracle-staging/`, keyed by input hashes so unchanged work is reused and not
rerun. The plan never asks the user to run a command by hand, except the human items in `HumanResponsibility/`.
Testing uses unit tests, contract checks and these validators. No end-to-end browser suite is written for this plan.

## Gates this plan does not change

- **Production-ready is a result, not a label.** `maps.labouffe.in` is production when Phases 6–11 pass *and* the
  gates below are met. Until then the site serves synthetic fixtures, and sign-in waits on Phase 10.
- Real postal, coverage, political and DEM data stay unserved until the user records a decision (H6). The DEM decision
  excludes public activation; `G-DATA-RIGHTS`, `G-COVERAGE-SOURCE` and `G-POSTAL-SOURCE` remain open. Decision 4
  ("synthetic first") admits no source.
- 28 of 507 original acceptance scenarios remain. Whether this host may serve environment-gated procedures is H7.
- No paid provisioning (`paid_provisioning_authorized: false`).
- Cloudflare zone settings and the labouffe server are the user's; the agent changes neither without being asked. The one
  cache rule Maps depends on is recorded as
  [H8d](Phase8_CloudflareIngress/HumanResponsibility/human-responsibility.md#h8d--cache-rule-for-public-map-tiles).

## Pitfalls applied

CP-045 (boot the deployment as it really runs), CP-077 (prove public contracts through the production chain),
CP-062 (every route through every hop), CP-009 (separate environment failures from product results), CP-023 (safe
structured logs), CP-013 (reuse the pinned stack tooling instead of duplicating it), CP-033 (release disposable
resources), CP-076 (an automation counts only once its first real run has been seen).
