# Phase 10 — human responsibility

## H10a — Merge and release the Java changes, and open 8446 on the labouffe server

- **Decide and do:** after the Java review, merge IdentityService PR #4 and ApiGateway PR #3/#4 (default-branch merges
  are yours). Publish and deploy them to labouffe with the usual `publish.sh` / `deploy.sh` flow.
- **Do (labouffe OCI account):** add ingress TCP 8446 with source **only** the Maps server's public address `/32`.
- **Give the agent:** permission to change the labouffe Deployment repository for the 8446 listener settings, if
  needed. It is a separate repository, so the agent asks before touching it.
- **Blocks:** real sign-in on maps.labouffe.in. Phases 6–9 and 11 do not wait for it.
