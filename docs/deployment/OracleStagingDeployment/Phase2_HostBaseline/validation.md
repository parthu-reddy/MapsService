# Phase 2 validation

```bash
python3 -m unittest discover -s tests/deploy -v
```
Expected: every test passes; the run prints the test count, which is recorded in the checklist.

```bash
python3 scripts/deploy/host_setup.py --check
```
Exit 0 only if every assertion holds on the live host (read-only). Each assertion has a stable name printed on failure:

| Name | Assertion |
|---|---|
| `docker_version` | `docker version --format {{.Server.Version}}` equals the config pin |
| `compose_version` | `docker compose version --short` equals the config pin |
| `packages_pinned` | the installed versions of the four Docker packages equal the config pins exactly |
| `packages_held` | `apt-mark showhold` includes all four Docker packages |
| `daemon_json` | parsed `/etc/docker/daemon.json` equals the config's `daemon` object |
| `data_volume` | `/opt/maps/data` is mounted from the device whose WWN equals the config, fstype matches, one UUID fstab line with `_netdev` |
| `data_roots` | `docker info` DockerRootDir equals `daemon.data-root`; containerd `root` equals `data_volume.containerd_root` |
| `swap` | SwapTotal equals the configured size within 1 MiB; `/swapfile` mode 0600; exactly one fstab line |
| `swappiness` | `/proc/sys/vm/swappiness` equals the config |
| `forward_reject_absent` | `iptables -S FORWARD` has no REJECT without an interface match |
| `docker_user_policy` | the `-A` rules of `iptables -S DOCKER-USER` equal the rendered rules for the access mode, in order |
| `input_ports` | the `-A` rules of `iptables -S INPUT` equal `INPUT_RULES` exactly (this catches duplicated rules) |
| `rules_persisted` | `/etc/iptables/rules.v4` bytes (read as base64, so the trailing newline is kept) equal the rendered file |
| `external_interface` | the default route's device equals `external_interface` |
| `no_global_ipv6` | no global IPv6 address (`rules.v6` is left unmanaged) |
| `layout` | `/opt/maps/runtime/private` is root:root 0700, `runtime`, `repo` and `backups` exist, and there is no stray `/opt/maps/private` (`incoming/` belongs to Phase 3's uploads) |
| `journald` | effective `SystemMaxUse` equals the config |
| `container_network` | on a fresh user network, a pinned-proxy-image client fetches from a server container, and a container reaches `https://download.docker.com/` (egress through FORWARD); everything created is removed |

```bash
python3 scripts/deploy/host_setup.py --reboot-check
```
Reboots, waits for SSH (bounded at 300 s), then runs every `--check` assertion. This proves the firewall and Docker
survive a reboot.

Guard proof: the `forward_reject_absent` mutation in the checklist must turn `--check` red before the phase is marked
complete.
