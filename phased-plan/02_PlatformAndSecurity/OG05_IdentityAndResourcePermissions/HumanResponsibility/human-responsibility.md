# Shared Java identity and gateway deployment decisions

**Updated:** 27 October 2026. The user supplied the existing IdentityService and
ApiGateway paths and authorized revising the Maps plan to reuse them. Both source
trees were inspected read-only. No repeated upload or credentials are requested.

Agents prepare the contract inventory, adapter design, isolated fixtures and
reviewable deployment matrix under the [reuse plan](../../../../docs/implementation-plan/15-JAVA-IDENTITY-GATEWAY-REUSE.md).
These decisions do not block the plan rewrite or independent maps work. Runtime
identity integration retains the existing maps-first scheduling gate.

## Before connecting a shared or deployed environment

1. Choose whether Maps uses the existing account system/running services or
   separately deployed instances of the same Java code. Provide a short written
   decision naming environment and permitted account/organization sharing.
   This blocks access to live account data and cross-project runtime wiring.
2. Review the agent-prepared origin/route/version matrix. Confirm external HTTPS
   origin/base path, identity and Maps auth namespaces, supported Java/Go versions,
   session durations and required publisher authentication strength. This blocks
   deployment-specific routing and final compatibility/MFA acceptance.
3. Approve the prepared resource/retention/traffic and gateway trust configuration.
   Required output: environment identifier, resource budget, key custody/rotation
   owner, authenticated downstream transport and rollback window. Provision secrets
   through private runtime configuration; never put secret values in this folder.
   This blocks deployment-scale tests, publication and production acceptance.

Record non-secret decisions in this folder or its `resources/` directory. Retain
any uploads and hash them before making implementation copies. Agents update the
adjacent checklist from actual supplied evidence, separately from validation.

The project paths establish source availability only. They do not establish a
healthy shared runtime, accepted authentication strength or production admission.


## 28 October 2026 Java change review

The user reserved Java edits for review. Agents must not edit Java source/configuration or running services. Review `docs/integration/JAVA-CHANGE-REQUIREMENTS.md` items JAVA-MAPS-01–06, choose the trusted assertion/verification and route/session/MFA contracts, and communicate approved changes in this chat or an adjacent resource note. No credentials or repeat code upload is needed. Until that review, Java implementation and combined private acceptance are unfinished; independent Go/TypeScript Maps work continues. Current Java sources were inspected read-only and exact hashes are retained in `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T014029.882602Z/java-requirements-source-review.json`.


## 30 October 2026 — Java agent ownership

The user assigned Java implementation to another agent and prohibited this Maps
agent from making Java changes. The deliverable is the detailed handoff file
`docs/integration/JAVA-CHANGE-REQUIREMENTS.md`; this agent is not requesting Java
implementation permission. The separate Java agent must return the agreed
versioned identity/route/session/strength contract, changed-source/build pins,
isolated startup/teardown commands and actual test evidence specified in section9.
That output blocks only dependent Maps integration/combined acceptance. No key,
credential, live-account access or repeated source upload is requested. Receipt
of the assignment is separate from receipt/validation of the Java implementation.
Delivery evidence: `evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T084837.089030Z`.
