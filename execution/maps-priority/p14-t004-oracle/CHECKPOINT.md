# P14-T004 checkpoint

16 December 2026: done; recorded as **failed on staging**. Smoke of record `20261216T035907Z`; the receipt is
`evidence/P14/P14-T004/manifest.json`, and the ledger row is `failed_on_staging` at 485/507. Per E12 the smoke is not
retried until it passes. A future pass needs the service to carry 500/s on this host or a host change. That is a new
procedure decision (generator off the VM, or a larger VM), not a rerun.
