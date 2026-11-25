# P15-T007 — staging prerequisite not available

The original procedure explicitly requires: “Ingress/network/service DB grants and Martin public sources are deployed to staging.” The selected owned fixture is an isolated local Docker composition using synthetic, non-production-admitted map artifacts. It is not staging and cannot establish the staging network boundary.

Affected original criteria: `preconditions:0`, `steps:0`, `expected:0`, and `expected:1`.

The remaining procedure is to run direct public-network database/cache/engine/private-Martin-source and catalogue probes against the actual staging deployment, verify the public database role cannot read private tables, and verify hidden service URLs and role query parameters cannot bypass first-party ACLs. Existing in-process upstream-header isolation and local container tests are supporting evidence only; they do not close this scenario.

No production or staging operation is inferred or attempted by this batch.
