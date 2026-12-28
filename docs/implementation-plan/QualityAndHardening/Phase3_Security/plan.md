# Phase 3: security

Model: Opus for the page policy and the database container (3.1 to 3.4); Sonnet for the rest
Review: Opus, new context, reading as an attacker

## 1. Headers (`deploy/Caddyfile.cloudflare`)

| Header | Value |
| --- | --- |
| `Content-Security-Policy` | `default-src 'self'`; scripts from `'self'` only, no inline and no `eval`; `connect-src`, `img-src` and `worker-src` only what the page uses; `object-src 'none'`; `base-uri 'none'`; `form-action 'self'`; `frame-ancestors 'none'` |
| `Strict-Transport-Security` | One year, this host only. No `preload` and no subdomains: they bind names that this project does not own |
| `Referrer-Policy` | `strict-origin-when-cross-origin` |
| `Permissions-Policy` | Location for this page only; camera, microphone, payment and USB off |

- The exact lists come from the page itself: read every `fetch`, worker, image, blob and style use, the sign-in flow and the shared UI package, then run the built page with the policy on and read the console.
- MapLibre uses its own worker file, which is served from this site. If it, or the styles it sets, needs a wider rule, allow that one rule and write the reason beside it.
- `frame-ancestors 'none'` applies to the page, not to `/public/` tiles and assets, which other sites may use. First check that the food delivery app does not show the map in a frame.

## 2. Database container (`deploy/compose.production.json`)

`no-new-privileges`, all capabilities dropped and only those given back that the image's start script needs (it changes owner and user), a read-only root with `tmpfs` for its run folders.
Prove a start from an empty volume and from an existing one, a restart, a backup and a restore on an owned local fixture. The one-shot `secrets-init` gets the same, except its user.

## 3. Dependencies

- Vite to 8.4.6 or newer in the same major version. The page build must stay the same in size, chunks and compressed copies.
- `npm audit --audit-level=high` for the three lock files, and `govulncheck` for both Go modules, in the `quick` group of `scripts/dev/ci.py`. An accepted finding is named with a reason and an end date; after that date the check fails.

## 4. Scans

- `supply-chain.yml` gets a weekly schedule **if the user agrees**: the user made it manual on 19 and 23 December. It does **not** become part of a ship: the user stopped that on 23 December. The last five runs were refused for billing while the repository was private, so the first run is itself a finding.
- Secrets: the project's own `scripts/security/history_secrets.py` over the whole history (it did what `gitleaks` was to do, without a new download), and `repository_guard.py` over every file in CI, with the same key shapes. **The repository is public**: a real secret found is told to the user privately, is never written in a record, and is replaced, not only removed.
- GitHub's own secret scanning, push protection, Dependabot alerts and CodeQL are free for a public repository. They are account settings: the user turns them on.

## 5. Review by reading

Opus reads the paths where an attacker has the most to gain, and records what was read and what was tried: sign-in and session (edge), ownership checks of areas, places, routes and notes,
file import (size, depth, decompression), sharing by link, and every place that sends a request to an address from data. A finding gets a failing unit test first, then the fix.

## 6. Certificates

The alert worked: it has failed daily since 25 December. The user's step is in the README. Afterwards `certificate_alert.py` must pass, and the origin certificate's end date is written into the runbook.
