# Phase 2 — Host baseline

**Goal:** a reboot-safe Docker host with pinned versions, built by one idempotent script whose `--check` mode is the
validator.

## Design

`scripts/deploy/host_setup.py [--check]`, driven by the tracked, non-secret `config/deploy/oracle-staging.json`
(versions, sizes, ports, access mode; no address or key). Each step reads the current state first and changes only what
differs, so a second run changes nothing and reports `changed: []`.

1. **Packages:** add Docker's apt repository for `jammy`/`arm64` with its signing key's fingerprint pinned in the config.
   Install exact `docker-ce`, `docker-ce-cli`, `containerd.io` and `docker-compose-plugin` versions, and hold them
   (`apt-mark hold`). Also install `unattended-upgrades` for security updates only, excluding the held Docker packages.
2. **Docker daemon** (`/etc/docker/daemon.json`): `log-driver: local` with size and file limits, `live-restore: true`,
   and `userland-proxy: false`. `data-root` is `/opt/maps/data/docker` on the H7 block volume (`data_volume` in the config; converge step 4b formats only a provably empty device, mounts it by UUID and moves Docker and containerd onto it; checks `data_volume` and `data_roots`).
3. **Swap:** a 4 GiB `/swapfile` (0600) in fstab, with `vm.swappiness=10`. It guards against a burst; it is not
   capacity.
4. **Firewall:** rewrite `/etc/iptables/rules.v4` (`rules.v6` is left as shipped; the host has no global IPv6
   address, and `no_global_ipv6` checks that). Oracle's INPUT and `InstanceServices` rules are kept.
   - The trailing `FORWARD -j REJECT` that the image ships is removed.
   - INPUT is the same in both access modes, allowing SSH only. Published container ports are DNATed and pass through
     FORWARD, not INPUT, because the userland proxy is off.
   - `DOCKER-USER` lets replies and non-external traffic through. New inbound traffic on `enp0s6` is dropped in tunnel
     mode; in https mode it is allowed only from the allowed CIDRs (gitignored target file) on the https ports.
   - **Live rules are applied with a flushing `iptables-restore`, never `netfilter-persistent reload`.** Oracle's image
     sets `IPTABLES_RESTORE_NOFLUSH=yes`, so a reload appends to the live tables. That was observed on 1 December:
     INPUT appeared twice and the FORWARD REJECT stayed. Docker is restarted after the restore, so it rebuilds its
     chains. At boot, `netfilter-persistent` loads the file onto empty tables, which is correct.
5. **Journald:** `SystemMaxUse=500M`.
6. **Layout:** `/opt/maps/{runtime,repo,backups}` and `/opt/maps/runtime/private` (0700), owned by root, matching
   compose's `MAPS_RUNTIME_DIR` and `MAPS_REPO_ROOT` (corrected in Phase 4; the first version created an unused
   `/opt/maps/private`).
7. Record a receipt `evidence/deploy/oracle-staging/host/<UTC>.json` holding the config hash, every step's
   before/after state and `changed`.

## Decisions

- The pinned Docker version is the newest stable `jammy` arm64 package on the day the config is written, recorded with
  its apt version string. Changing it is a config edit, not an ad-hoc upgrade.
- The deploy runs as `ubuntu` with sudo. No second login user is created; adding someone to the `docker` group is
  root-equivalent, so it would add no protection.
