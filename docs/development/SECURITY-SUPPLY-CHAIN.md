# Maps dependency and trust-boundary review

Run a new, immutable review directory:

```sh
python3 scripts/security/supply_chain.py --output evidence/P15/security/UNIQUE
python3 -m unittest discover -s tests/contract -p test_supply_chain.py -v
```

The collector reads the Go module graph and compiler version, the four npm lock
files, Python engineering-tool pins, and seven locally available, digest-pinned
native images. It generates lock-file CycloneDX and image SPDX inventories,
queries npm/OSV, and uses checksum-pinned Grype 0.121.0 against a validated local
vulnerability database. It never pulls or builds images, runs a container,
executes a Java service, upgrades a dependency, publishes, or grants a waiver.
Commands retain a 120-second maximum. Advisory responses have a size/deadline
bound. Each failure records operation, stage, run correlation, duration and a
finite cause. Raw commands, first failures and selective continuations remain.

Docker Scout 1.27.0 is the existing local SBOM collector; its executable hash is
recorded. Scout's hosted vulnerability service requires authentication here.
The independent Grype path uses a public database and does not log into or bypass
that service. On this host, separate compressed database acquisition from local
import: validate the official archive checksum, then let Grype validate/import
it in another bounded command. Keep incomplete databases out of the active
cache. Record database schema, build date and checksum, not just scanner version.

## CI scan (no local scanner caches needed)

`.github/workflows/supply-chain.yml` runs `scripts/security/ci_scan.py` on an
`ubuntu-24.04-arm` runner on the 8th of each month (user, 29 December 2026) and on demand
(`gh workflow run supply-chain.yml --ref main`, on the user's word). No publish or ship starts it.
The repository is public, so the log names no finding and the report is uploaded encrypted, whether
the gate passes or fails. `python3 scripts/security/scan_report.py open RUN_ID` opens it into
`evidence/ci-security/` on the Mac that holds the key. A lost key cannot be replaced for old reports:
`keygen` makes a new pair, commit the new certificate and scan again. It decides with the same `supply_chain.evaluate`.

- **Scanners**: Syft 1.55.0 and Grype 0.121.0, archive and binary SHA-256
  pinned per platform in `config/toolchain/security-scanners.json`. The Grype database
  is kept in the Actions cache for the UTC day; `grype db update` fetches a newer one when it is published, and the
  database must validate (at most 120 hours old) before any scan counts.
- **Images**: every `deploy/pins/*.env` image (the Maps builds plus the mirrored
  Caddy, Redis, Martin, Valhalla and Nominatim), read from OCIR by digest for
  `linux/arm64` with the publish workflow's OCIR credentials. Pinned third-party
  images that are not mirrored (`supply_chain.image_subjects`, for example Valkey
  and Planetiler) are read from their upstream registries. An upstream image whose
  digest a pin mirrors is scanned once, as the pin. The local-only
  `mapsservice/postgis` build is left to `image:postgis`. A missing or malformed
  pin stays in the inventory and fails the gate.
- **Identity**: the pinned digest must be the manifest Syft read, on
  `linux/arm64`; otherwise the subject has no verified identity and blocks.
- **Lock files**: `go.mod`/`go.sum`, the four npm locks (dev dependencies
  included, as `npm audit` does) and the two Python locks, each scanned with
  Syft and Grype. Grype reports real severities, so a finding is not `unknown`
  just because OSV omits a score. Go coverage is the `go.mod` requirement set
  (10 modules on 4 Dec 2026), not the wider `go list -m all` graph the local
  collector sends to OSV. The executable Go closure and the standard library are
  covered through the Go binaries in the Maps images.

Exit 0 only when the whole inventory was scanned and the gate is eligible. For a
bounded local check, `--select ID` scans a subset, and the gate then always
records `partial_selection` and fails:

```sh
python3 scripts/security/ci_scan.py --tools /path/outside/repo/scanners \
  --output evidence/ci-security/UNIQUE --select npm:web --select upstream:cache
python3 -m unittest discover -s tests/contract -p test_ci_scan.py -v
```

Reuse complete image SBOMs without another export or indexing cycle:

```sh
python3 scripts/security/supply_chain.py \
  --output evidence/P15/security/UNIQUE \
  --reuse-image-sboms evidence/P15/security/PRIOR
```

Reuse checks the exact current local image ID and configured digest, original
SBOM hash and container OCI package URL. A human-readable image tag in SPDX
`versionInfo` is not its immutable identity. Missing/failed SBOMs remain missing;
reuse does not turn a previous failed index into a pass. Source package/advisory
queries run fresh. If a database is unavailable, the collector preserves that
coverage gap and blocks launch rather than inventing an empty result.

`report.status=passed` means the collection/review attempt completed; it does
**not** mean vulnerabilities cleared. Read `scan_errors`, `gate.reasons` and
`gate.launch_eligible`. Missing scans, empty/unknown inventories, mutable images,
unverified architecture, unknown severity and critical/high findings veto this
known-vulnerability gate. No exception is applied automatically. Even an eligible
known-vulnerability result cannot grant final licence/support, integrated trust,
source, capacity, deployment or production acceptance.

Preserve every raw scanner match. Summarize distinct advisory/package/installed
version tuples and advisory IDs separately; repeated matches are not distinct
security defects. A version match also does not prove exploitability. Explicit
reachability/VEX assessment needs its own evidence. Module-graph findings that
are not imported into any current application binary remain recorded separately
from the executable Go dependency closure, without being silently suppressed.

The 1 November review and source fixes are recorded at
`evidence/acceptance/supply-chain/20261101T115457.815110Z/`. The Go SDK is now
1.27.3, go-jose 4.1.6, x/text 0.41.0 and the web build's fast-uri 3.1.9; exact
module/lock integrity and source snapshots are retained. The required x/sync
update follows the selected module graph. No unrelated Java dependency changes
are authorized. Existing native image findings and combined security acceptance
remain open; active providers are not switched by this review.
