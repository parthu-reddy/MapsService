#!/usr/bin/env python3
"""The stack's replica policy, run on the VM by maps-autoscale.service.

    autoscale.py <scaling-policy.json> <base64 of the compose command>

Every interval it reads each service's running replicas and their cgroup CPU time. Demand is the CPU all replicas used,
as a fraction of one replica's limit. Demand above `up_above` for the whole up window adds a replica; below `down_below`
for the whole down window removes one; neither within `cooldown_seconds` of the last change, never outside min..max, and
never up with less than mem_available_min_mib free. A replica lost from a scaled service is brought back. With no replica
running (the stack is down) it does nothing, and it takes the rollout lock for every change, so a deploy is never raced.
One JSON line per change or failure goes to standard output (the journal).
"""
import base64
import collections
import fcntl
import json
import shlex
import subprocess
import sys
import time

PROJECT = 'maps-staging'
LOCK = '/opt/maps/runtime/.up.lock'
CGROUP = '/sys/fs/cgroup/system.slice/docker-{}.scope/cpu.stat'


class Policy:
    """The decision for one service, free of docker and clocks."""
    def __init__(self, rule, settings):
        self.rule, self.settings = rule, settings
        self.samples = collections.deque()
        self.changed = None
        self.target = None

    def mean(self, now, window):
        """The mean demand of the last `window` seconds, or None until the samples span it."""
        if not self.samples or now - self.samples[0][0] < window - self.settings['interval_seconds']:
            return None
        inside = [d for t, d in self.samples if t >= now - window]
        return sum(inside) / len(inside) if inside else None

    def step(self, now, running, demand, may_grow=True):
        """(target replicas, reason or None) from the running count and this sample's demand."""
        rule, settings = self.rule, self.settings
        if self.target is None:
            self.target = min(max(running, rule['min']), rule['max'])
        if demand is not None:
            self.samples.append((now, demand))
        keep = max(settings['up_window_seconds'], settings['down_window_seconds'])
        while self.samples and self.samples[0][0] < now - keep:
            self.samples.popleft()
        if 0 < running < self.target:
            return self.target, 'restore'
        if self.changed is not None and now - self.changed < settings['cooldown_seconds']:
            return self.target, None
        up, down = self.mean(now, settings['up_window_seconds']), self.mean(now, settings['down_window_seconds'])
        if up is not None and up > rule['up_above'] and self.target < rule['max'] and may_grow:
            self.target, self.changed = self.target + 1, now
            return self.target, 'up'
        if down is not None and down < rule['down_below'] and self.target > rule['min']:
            self.target, self.changed = self.target - 1, now
            return self.target, 'down'
        return self.target, None


class Host:
    def __init__(self, compose, run=subprocess.run, lock=LOCK):
        self.compose, self.run, self.lock = shlex.split(compose), run, lock

    def ids(self, service):
        done = self.run(['docker', 'ps', '-q', '--no-trunc', '--filter', f'label=com.docker.compose.project={PROJECT}', '--filter',
                         f'label=com.docker.compose.service={service}'], capture_output=True, text=True, timeout=30)
        if done.returncode:
            raise RuntimeError('docker_ps_failed')
        return done.stdout.split()

    def cpu_seconds(self, cid):
        with open(CGROUP.format(cid)) as file:
            return next(int(line.split()[1]) for line in file if line.startswith('usage_usec ')) / 1e6

    def mem_available_mib(self):
        with open('/proc/meminfo') as file:
            return next(int(line.split()[1]) for line in file if line.startswith('MemAvailable:')) // 1024

    def scale(self, service, count):
        """False when a deploy holds the rollout lock."""
        with open(self.lock, 'a') as handle:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return False
            done = self.run([*self.compose, 'up', '--detach', '--no-deps', '--no-recreate', '--pull', 'never', '--scale', f'{service}={count}', service],
                            capture_output=True, text=True, timeout=180)
            if done.returncode:
                raise RuntimeError('compose_scale_failed')
        return True


class Controller:
    def __init__(self, settings, host, clock=time.time, write=None):
        self.host, self.clock = host, clock
        self.settings = settings
        self.policies = {name: Policy(rule, settings) for name, rule in settings['services'].items()}
        self.previous = {}
        self.write = write or (lambda line: print(json.dumps(line, sort_keys=True), flush=True))

    def demand(self, ids, rule, now):
        """CPU used since the last sample by the replicas seen both times, over one replica's limit; None without one."""
        used, seen = 0.0, False
        for cid in ids:
            total = self.host.cpu_seconds(cid)
            if cid in self.previous:
                then, was = self.previous[cid]
                if now > then:
                    used, seen = used + (total - was) / (now - then), True
            self.previous[cid] = (now, total)
        return used / rule['cpu_limit'] if seen else None

    def tick(self):
        for name, policy in self.policies.items():
            line = dict(operation='autoscale', service=name)
            try:
                now = self.clock()
                ids = self.host.ids(name)
                if not ids:
                    policy.target, policy.samples, policy.changed = None, collections.deque(), None
                    continue
                demand = self.demand(ids, policy.rule, now)
                before = dict(target=policy.target, changed=policy.changed)
                target, reason = policy.step(now, len(ids), demand, self.host.mem_available_mib() >= self.settings['mem_available_min_mib'])
                if reason is None:
                    continue
                line.update(t=round(now, 3), reason=reason, running=len(ids), target=target, demand=None if demand is None else round(demand, 4))
                if not self.host.scale(name, target):
                    policy.target, policy.changed = before['target'], before['changed']
                    line.update(stage='deferred', error_kind='rollout_lock_held')
                else:
                    line.update(stage='scaled', error_kind=None, elapsed_seconds=round(self.clock() - now, 1))
            except Exception as failure:  # a finite class name only, never the message
                line.update(t=round(self.clock(), 3), stage='failed', error_kind='unexpected_' + type(failure).__name__)
            self.write(line)


def main(argv):
    with open(argv[0]) as file:
        settings = json.load(file)
    controller = Controller(settings, Host(base64.b64decode(argv[1]).decode()))
    while True:
        began = time.monotonic()
        controller.tick()
        time.sleep(max(0.2, settings['interval_seconds'] - (time.monotonic() - began)))


if __name__ == '__main__':
    main(sys.argv[1:])
