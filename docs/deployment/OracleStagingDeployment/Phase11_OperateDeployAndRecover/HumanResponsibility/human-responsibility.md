# Phase 11 — human responsibility

## H11a — Backup bucket (Maps account, console)

Create an Object Storage bucket in the Maps tenancy (private, standard tier; the free allowance covers small dumps), and
extend the Phase 7 policy so the VM's dynamic group can use it:
`Allow dynamic-group <name> to manage objects in compartment <c> where target.bucket.name='<bucket>'`.

**Give the agent:** the bucket name and its namespace (the Maps namespace is `axboggo7hxqm` unless you use another).
The agent records them as `maps_backup_bucket` and `maps_backup_namespace` in the gitignored
`.tools/deploy/oracle-staging/target.json`, then runs `stack.py backup` and `restore-check latest`.

**Then the agent, in the main checkout, each step only if the one before passed.** Not run yet: no bucket exists.

1. Record the two values in `target.json`. In `config/deploy/backup.json` set `enabled` to `true` and correct its description. Commit it.
2. `python3 scripts/deploy/stack.py backup`: one backup of the database and the security journal, with checksums, goes to the bucket.
3. `python3 scripts/deploy/stack.py restore-check latest`: it comes back from the bucket into an empty scratch database on the server.
   Schema version and every table's row count must match, and nothing may be left behind.
4. `python3 scripts/deploy/stack.py backup-schedule`: installs the hourly timer and checks it. It keeps the newest 48 and one a day for 14 days.
5. An hour later `python3 scripts/deploy/stack.py verify`: `backup_timer` and `backup_recent` must pass (newest backup at most 3900 s old).

To switch it off: `enabled` back to `false`, then `backup-schedule`, which removes the timer. The backups in the bucket stay.

**Blocks:** off-VM backups and the restore drill from Object Storage. `stack.py backup` refuses by name until then.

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
