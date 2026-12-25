# Phase 11 — human responsibility

## H11a — Backup bucket (Maps account, Cloud Shell)

`scripts/deploy/oci_backup_bucket.py` creates the private bucket, the policy that lets the server use only that bucket, and a
storage cap. It works for any deployment: every name is an option. In the Oracle console, signed in to the Maps account with
the server's region selected:

1. Open Cloud Shell and upload `scripts/deploy/oci_backup_bucket.py` with its menu.
2. `python3 oci_backup_bucket.py` lists the compartments and dynamic groups. If it reports `no tenancy`, add `--tenancy <tenancy OCID>`.
3. `python3 oci_backup_bucket.py --compartment <c> --dynamic-group <name>` shows what it would set up and changes nothing. Use the
   Maps server's dynamic group from Phase 7 (H7a). For a server without one, add `--instance <server OCID>` to create it.
4. The same command with `--apply` does it. Running it again is safe.

**The cap** is 10 GB, the Standard-tier storage that is free on a pay-as-you-go account (an account that is only Always Free has 20 GB). It is a ceiling, not a purchase: only stored data
counts. Oracle caps a compartment, not a bucket, so it covers all Object Storage in that compartment and those below it, in each
region. At the cap new backups fail and old ones stay. `--max-gb N` changes it; `--max-gb 0` sets none. Up to about 62 backups
are kept, so 10 GB allows about 160 MB each. Measure the first one before turning on the schedule.

**Give the agent** the two lines it prints, `maps_backup_bucket` and `maps_backup_namespace`. They are identifiers, not secrets.
The agent records them in the gitignored `.tools/deploy/oracle-staging/target.json`.

**Then the agent, in the main checkout, each step only if the one before passed.** Done for the Maps server on 25 December 2026: one backup is about 5 MB, and it restored with every table's row count equal.

1. Record the two values in `target.json`. In `config/deploy/backup.json` set `enabled` to `true` and correct its description. Commit it.
2. `python3 scripts/deploy/stack.py backup`: one backup of the database and the security journal, with checksums, goes to the bucket.
3. `python3 scripts/deploy/stack.py restore-check latest`: it comes back from the bucket into an empty scratch database on the server.
   Schema version and every table's row count must match, and nothing may be left behind.
4. `python3 scripts/deploy/stack.py backup-schedule`: installs the hourly timer and checks it. It keeps the newest 48 and one a day for 14 days.
5. An hour later `python3 scripts/deploy/stack.py verify`: `backup_timer` and `backup_recent` must pass (newest backup at most 3900 s old).

To switch it off: `enabled` back to `false`, then `backup-schedule`, which removes the timer. The backups in the bucket stay.

**Blocks:** nothing now. For a new server, `stack.py backup` refuses by name until its bucket is recorded.

## H11b — Alert delivery (withdrawn 3 December 2026)

Not requested. The user deferred alerts during testing and said to reuse the existing Food Delivery
`CommunicationIntegration` and `CommonLibrary` services rather than build a new sender (`docs/development/INPUT-DECISIONS.md`,
"Staging load path…", item 4). Nothing is needed from you for alerts now.

## H7 — Disk and staging designation

- **Disk:** the server has 45 GB, and the deployment target in `config/acceptance-deployment-target.json` is 200 GB. If
  you want capacity or soak procedures, attach a block volume in the Oracle Cloud console (check that it stays inside
  your free allowance; paid provisioning is not authorised). Then tell the agent it is attached.
- **Staging designation:** on 27 November you kept P15-T007 and P12-T029 open until "a real staging deployment
  exists". This server is now production for maps.labouffe.in. Decide whether those procedures may use it, or need a
  separate staging host.
- **Blocks:** capacity work and acceptance batches on this host. Deploy, reconcile and monitoring do not wait for them.
