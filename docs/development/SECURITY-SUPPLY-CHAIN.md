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
