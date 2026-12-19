#!/usr/bin/env python3
"""P14-T006 safety guard: runs on the VM (as root) beside the samplers for the whole step-stress stage.

    python3 stress_guard.py <output .jsonl> <seconds> <label filter> [memory floor MiB] [disk floor MiB]

The step stress drives the staging VM past saturation on purpose (execution/maps-priority/p14-t006-oracle, T4). These are
the frozen safe limits of the test environment. Once a second the guard reads the host's MemAvailable and the root
filesystem's free space; every fifth second it reads each serving container's restart count, OOM flag and state. When
any limit is crossed, it kills every generator container that carries the run's label (`docker kill`, by the label
filter), so the offered load stops at once. It writes one `tripped` line naming the limits crossed and stops.

- memory: MemAvailable below the floor (default 2048 MiB of the VM's 24 GB);
- disk: root filesystem space available below the floor (default 5120 MiB);
- serving: a compose container restarted, was OOM-killed, stopped running or disappeared since the guard started.

Every 10 s it also writes a `watch` line with the lowest memory and disk seen since the last one. It never prints an
address, a path argument or a container name: services are compose service names. A tripped guard fails the run
(p14_oracle `safety_limits_held`); the samples up to the trip stay as evidence.
"""
import json
import os
import signal
import subprocess
import sys
import time

PROJECT = 'maps-staging'
MIB = 1 << 20
MEMORY_FLOOR_MIB, DISK_FLOOR_MIB = 2048, 5120
WATCH_EVERY_S, SERVING_EVERY_S = 10, 5


def run(argv, timeout=20):
    return subprocess.run(argv, capture_output=True, text=True, timeout=timeout)


def host():
    """(MemAvailable bytes, root filesystem bytes available)."""
    with open('/proc/meminfo') as file:
        available = next(int(line.split()[1]) * 1024 for line in file if line.startswith('MemAvailable:'))
    fs = os.statvfs('/')
    return available, fs.f_bavail * fs.f_frsize


def serving():
    """{service: (restart count, OOM-killed, running)} of the project's compose containers, running or not."""
    ids = run(['docker', 'ps', '-aq', '--no-trunc', '--filter', f'label=com.docker.compose.project={PROJECT}']).stdout.split()
    if not ids:
        return {}
    return fold(run(['docker', 'inspect', '-f', '{{index .Config.Labels "com.docker.compose.service"}} {{.RestartCount}} {{.State.OOMKilled}} {{.State.Running}}', *ids]).stdout.splitlines())


def fold(lines):
    """{service: (restarts, OOM-killed, running)} over every replica of a service: the highest restart count, any OOM kill,
    running while any replica runs. A replica stopped on purpose (P14-T020's drill) is not the service stopped."""
    out = {}
    for line in lines:
        service, restarts, oom, running = line.split()
        before = out.get(service, (0, False, False))
        out[service] = (max(before[0], int(restarts)), before[1] or oom == 'true', before[2] or running == 'true')
    return out


def breaches(memory, disk, now, start, floors):
    """The limits crossed by one reading, by name (sorted). now/start: serving() now and when the guard began, or None
    when this second does not read them."""
    memory_floor, disk_floor = floors
    out = []
    if memory < memory_floor:
        out.append('memory_available_below_floor')
    if disk < disk_floor:
        out.append('disk_available_below_floor')
    if now is not None:
        for service, (restarts, oom, running) in start.items():
            got = now.get(service)
            if got is None or not got[2] and running:
                out.append(f'serving_stopped:{service}')
            elif got[0] > restarts:
                out.append(f'serving_restarted:{service}')
            elif got[1] and not oom:
                out.append(f'serving_oom_killed:{service}')
    return sorted(out)


def stop_generators(label):
    """Kill every container carrying the run's label; returns how many were asked to die."""
    ids = run(['docker', 'ps', '-q', '--filter', f'label={label}']).stdout.split()
    if ids:
        run(['docker', 'kill', *ids], timeout=60)
    return len(ids)


def main(argv, sleep=time.sleep, clock=time.time, read_host=host, read_serving=serving, kill=stop_generators):
    output, seconds, label = argv[0], int(argv[1]), argv[2]
    floors = (int(argv[3]) * MIB if len(argv) > 3 else MEMORY_FLOOR_MIB * MIB, int(argv[4]) * MIB if len(argv) > 4 else DISK_FLOOR_MIB * MIB)
    stopping = []
    signal.signal(signal.SIGTERM, lambda *_: stopping.append(True))

    def write(line):
        with open(output, 'a') as file:
            file.write(json.dumps(dict(t=round(clock(), 3), **line), sort_keys=True) + '\n')
    start = read_serving()
    write(dict(event='started', memory_floor=floors[0], disk_floor=floors[1], services=sorted(start), error_kind=None if start else 'serving_unreadable'))
    end, tick, low = clock() + seconds, 0, None
    while clock() < end and not stopping:
        memory, disk = read_host()
        low = (memory, disk) if low is None else (min(low[0], memory), min(low[1], disk))
        crossed = breaches(memory, disk, read_serving() if tick % SERVING_EVERY_S == 0 else None, start, floors)
        if crossed:
            write(dict(event='tripped', reasons=crossed, memory_available=memory, disk_available=disk, generators_killed=kill(label)))
            return 0
        tick += 1
        if tick % WATCH_EVERY_S == 0:
            write(dict(event='watch', memory_available_min=low[0], disk_available_min=low[1]))
            low = None
        sleep(1)
    write(dict(event='stopped'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
