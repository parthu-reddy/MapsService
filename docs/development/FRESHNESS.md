# Source freshness dashboard

The read-only local work dashboard accepts `--freshness <operator-config.json>`.
This optional config binds one source checksum to its independently recorded
source-effective/publication/acquisition/activation clocks and an existing owned
inactive-job workspace. No job is started by a read or a dashboard request.

```json
{
  "clocks": {
    "source": "Operator-reviewed source label",
    "source_sha256": "EXACT_64_HEX_DIGEST",
    "source_effective_at": null,
    "source_publication_at": null,
    "acquired_at": "2026-11-01T00:00:00Z",
    "activated_at": "2026-11-01T00:30:00Z",
    "stale_after_seconds": 2592000
  },
  "workspace": "/absolute/path/to/existing-owned-jobs",
  "owner": "existing-owner"
}
```

Unknown upstream clocks stay null and are displayed as Unknown. Age uses only
source-effective time. A recent acquisition or activation cannot make an old
source appear current. Only a persisted terminal succeeded checkpoint with the
exact source checksum advances last success. A later failed/cancelled attempt
has its own latest-attempt clock/status and never overwrites success. Reads
reopen the durable bounded workspace, so process restart does not reset clocks.

`/freshness` renders labelled clocks and source-age state; `/api/freshness`
returns the same values with safe status fields. Both are read-only, bounded,
no-store and under the dashboard's existing loopback boundary. Arbitrary query
parameters cannot select workspaces, sources or roles. Failures emit operation,
stage, correlation, duration and a safe classification; checkpoint reasons, SQL,
credentials and arbitrary error messages are not projected. This engineering
view does not confer source admission, scheduler deployment or freshness policy
adoption on a real source.

Verification reuses the road/native fixture's actual owned job execution and
PostGIS. It runs a timer-scheduled valid import followed by a deliberately
incorrect gzip declaration of the same original bytes. The existing job runner
persists the real parser failure. Independent effective/publication clocks date
the original source years earlier; the current acquisition remains visibly stale.

```sh
python3 scripts/implementation/probe_roads.py --performance
python3 scripts/freshness/probe.py --roads-report <owned-road-report.json> --output <new-evidence-directory>
```

The rendered fixture starts the ordinary compiled read-only dashboard against
those exact successful/failed checkpoints. Browser launch uses the documented
normal macOS host path, not a restricted launch exception or injected UI state.
Existing actual job crash/cancellation/ENOSPC/restart tests remain separate.
