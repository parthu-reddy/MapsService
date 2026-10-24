# Foundation hygiene and rendered UI acceptance

Run from the workspace root:

```sh
python3 scripts/implementation/probe_repository_hygiene.py
python3 scripts/e2e/foundation.py
```

The hygiene probe creates uniquely named synthetic raw inputs and a local
environment file. It checks the actual Git candidates, then uses a separate
owned Git index/commit/archive to prove normal exclusion and rejection after
force-staging. It invokes the real bounded `prepare_stack.py` build without
starting its services, checks the generated Docker upload context and exports
the real application image. Only the four compiled application binaries and
empty Docker runtime placeholders are admitted. A small manifest retains input
locations, sizes and SHA-256. Specifications, locks and an independent sentinel
volume must survive unchanged.

Owned synthetic originals are removed only after exact-hash verification; their
copies and generated image/source archives remain under ignored `.tools/P03/`.
The probe removes only containers/volumes whose recorded owner label matches.
Application images may share a content-derived tag with earlier builds and are
retained. Existing data, previews, uploads and user Git state are preserved.
This is a local build-context check and a signature guard, not a complete
credential audit or a production upload/deployment proof.

The foundation browser runner reuses the existing `tests/e2e` lockfile,
Playwright/browser revisions, browser caches, reporters and zero-retry policy.
It has its own config/inventory; the accepted P02 map/editor suite stays intact.
It builds the current client for `/` and `/maps-service/`, starts an owned real
Go edge and ephemeral loopback static/proxy fixtures, then tests rendered
controls in Chromium, Firefox, WebKit, Android Chromium emulation and iPhone
WebKit emulation. Each of six tests runs at both base paths in all five projects:

- Actual capabilities keep unavailable map/search/directions truthful; keyboard
  retry causes a second actual HTTP response with a new request ID. Layout
  overflow and retry target height are checked.
- A deterministic HTTP barrier exposes loading and disabled duplicate retry.
- Explicit synthetic HTTP 503, malformed JSON, invalid schema and connection
  failure each recover using the rendered retry control and the actual Go edge.

HTTP fault substitution is labelled fault testing. No geometry, application
state, credentials, browser storage or data release is injected. These tests
accept only the current unavailable-release foundation; map rendering, identity,
product workflows, source rights and physical-device acceptance remain separate.
The local Node proxy is a test fixture, not production Caddy/TLS acceptance.

```sh
python3 scripts/e2e/foundation.py --project webkit-desktop
python3 scripts/e2e/foundation.py --project chromium-desktop --grep 'loading'
```

Selections are separate evidence, never a fresh full inventory. A full run has
60 required cells, one worker, no automatic retries, a 35-second test bound and
a 15-minute suite bound. Empty/missing/partial results fail. Each run retains
exact commands, input/build/browser hashes, structured network and console
records, final screenshots and failure traces/videos under
`evidence/P03/foundation-e2e/`. On macOS, use the normal approved command
escalation if the command sandbox denies Chromium IPC; the browser sandbox stays
enabled. Preserve that original environment failure.

The hygiene guard now rejects force-staged `.env.*` files, local configuration,
derived/runtime raw data and known raw/archive/key suffixes even when tiny.
CI runs the independent regression and existing tests. Current CI/rejection
proof and rerun hygiene checks can refresh proof affected by the guard/test,
targeted raw-browser-report ignore rule and recorder. The recording command
allows only those four paths, rejects unrelated source drift, versions each old
canonical manifest and records before/after hashes. Unchanged application,
database/readiness/lifecycle native runs are explicitly reused, never called a
new run. Raw `playwright.json` embeds screenshots and is retained locally under
Git ignore rules; small manifests bind its exact bytes and output hashes. The
source size guard still rejects a force-staged oversized file.

The owning phase record links actual failed and passing runs. P03-T018 telemetry,
ready identity/data outage recovery, future authentication redirects and physical
constrained-resource variants remain open. OG04 has no whole-unit completion or
lessons file yet.
