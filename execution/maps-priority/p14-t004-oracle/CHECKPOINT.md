# P14-T004 checkpoint

16 December 2026: done; recorded as **failed on staging**. Smoke of record `20261216T035907Z`; the receipt is
`evidence/P14/P14-T004/manifest.json`, and the ledger row is `failed_on_staging` at 485/507. Per E12 the smoke is not
retried until it passes. A future pass needs the service to carry 500/s on this host or a host change. That is a new
procedure decision (generator off the VM, or a larger VM), not a rerun.

16 December 2026, later: the user chose this Mac as the generator host (E15). The measured Mac-to-VM path carries
at most about 27 Mbps against the mix's ~448 Mbps, so H28-LOAD was not requested and nothing was rerun. The run of record
stays failed. The next step needs the user's choice of a host with a fast path (a same-region OCI VM).

16 December 2026, later still: the user has no OCI VM for a separate generator ("I don't have 'OCI VM' for now", E16).
P14-T004 waits on H28-GEN in OG28 HumanResponsibility. No load run is started; the VM is reserved for the P14-T007 soak.
