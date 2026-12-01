# Phase 11 — human responsibility

## H11a — Backup bucket (Maps account, console)

Create an Object Storage bucket (private, standard tier; the free allowance covers small dumps), and extend the Phase 7
policy: `Allow dynamic-group <name> to manage objects in compartment <c> where target.bucket.name='<bucket>'`. Give the
agent the bucket name and namespace.

## H7 — Disk and staging designation

- **Disk:** the server has 45 GB, and the deployment target in `config/acceptance-deployment-target.json` is 200 GB. If
  you want capacity or soak procedures, attach a block volume in the Oracle Cloud console (check that it stays inside
  your free allowance; paid provisioning is not authorised). Then tell the agent it is attached.
- **Staging designation:** on 27 November you kept P15-T007 and P12-T029 open until "a real staging deployment
  exists". This server is now production for maps.labouffe.in. Decide whether those procedures may use it, or need a
  separate staging host.
- **Blocks:** backups (H11a), capacity work and acceptance batches on this host. Deploy, reconcile and monitoring do
  not wait for them.
