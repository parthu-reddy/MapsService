#!/usr/bin/env python3
"""P14-T020 scale drill: runs on the VM (as root) beside the samplers for the whole drill stage.

    python3 scale_drill.py <output .jsonl> <seconds> <start epoch ms> <base64 of the compose command>

The replica policy unit (maps-autoscale.service) is stopped while the plan runs and started again after it. With the
fifth argument `observe` nothing is planned or restored: the deployed policy acts alone, and its journal lines of the
stage are copied into the output at the end.

On the plan below (offsets from the shared start instant) it adds, kills, restores and removes replicas of the two
services that may be replicated on one host (execution/maps-priority/p14-t020-oracle/scale-plan.json): `edge` and
`valhalla`. Once every SAMPLE_S it writes each replica's state: running, health, image, compose config hash, mounts,
bytes received on its own network interfaces and, for the edge, requests completed and the first "service listening".
An added edge replica is first created unready (its identity network disconnected), so the readiness gate is observed.
Whatever happens, the last action scales both services back to one replica and reconnects any disconnected network.
It writes only its output file; no address, argument or log line is copied into it.
"""
import base64
import datetime
import json
import re
import shlex
import signal
import subprocess
import sys
import time

PROJECT = 'maps-staging'
SAMPLE_S = 5
# The edge logs this line in the standard logger's text form, once, when its listener opens (read on staging 19 Dec).
LISTENING = ' INFO service listening service=edge '
POLICY_UNIT = 'maps-autoscale.service'
DECISION_KEYS = ('operation', 'service', 't', 'reason', 'running', 'target', 'demand', 'stage', 'error_kind', 'elapsed_seconds')
SERVICES = ('edge', 'valhalla')
EGRESS = f'{PROJECT}_identity_egress'
# (seconds after the shared start, action)
PLAN = ((120, 'edge_add_unready'), (210, 'edge_ready'), (362, 'edge_kill'), (420, 'edge_restore'), (480, 'valhalla_add'),
        (600, 'valhalla_kill'), (660, 'valhalla_restore'), (780, 'scale_down'))
EDGE_KILL_PREPARE_BEFORE_S = 7


def rfc3339_ms(text):
    """Parse Docker's RFC3339Nano timestamp (e.g. State.FinishedAt) to integer epoch ms, truncated."""
    if not isinstance(text, str) or text.startswith('0001-'):
        return None
    match = re.fullmatch(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d+))?(Z|[+-]\d{2}:\d{2})', text)
    if not match:
        return None
    base, frac, zone = match.groups()
    seconds = round(datetime.datetime.fromisoformat(base + ('+00:00' if zone == 'Z' else zone)).timestamp())
    return seconds * 1000 + int((frac or '').ljust(3, '0')[:3])


def run(argv, timeout=180):
    return subprocess.run(argv, capture_output=True, text=True, timeout=timeout)


class Docker:
    def __init__(self, compose, run=run):
        self.compose, self.run = shlex.split(compose), run

    def check(self, argv, timeout=180):
        done = self.run(argv, timeout)
        if done.returncode:
            raise RuntimeError('command_failed')
        return done.stdout

    def scale(self, counts, start=True):
        args = [x for service, n in counts.items() for x in ('--scale', f'{service}={n}')]
        verb = ['up', '--detach'] if start else ['up', '--no-start']
        self.check([*self.compose, *verb, '--no-deps', '--no-recreate', '--pull', 'never', *args, *counts])

    def ids(self, service, every=False):
        argv = ['docker', 'ps', '-q', '--no-trunc', '--filter', f'label=com.docker.compose.project={PROJECT}', '--filter',
                f'label=com.docker.compose.service={service}']
        return self.check(argv + (['-a'] if every else [])).split()

    def inspect(self, cid):
        return json.loads(self.check(['docker', 'inspect', cid]))[0]

    def received(self, pid, read=None):
        """Bytes received on the container's own interfaces (loopback excluded)."""
        text = (read or (lambda p: open(p).read()))(f'/proc/{pid}/net/dev')
        return sum(int(line.split(':', 1)[1].split()[0]) for line in text.splitlines()[2:] if line.split(':', 1)[0].strip() != 'lo')

    def cpu_seconds(self, cid, read=None):
        """The container's cgroup CPU time so far, or None if unreadable."""
        try:
            text = (read or (lambda p: open(p).read()))(f'/sys/fs/cgroup/system.slice/docker-{cid}.scope/cpu.stat')
        except OSError:
            return None
        return next((int(line.split()[1]) / 1e6 for line in text.splitlines() if line.startswith('usage_usec ')), None)

    def edge_log(self, cid, since):
        """(requests completed since `since`, whether the listener has ever opened)."""
        argv = ['docker', 'logs', '--since', f'{since:.3f}', cid]
        done = self.run(argv, 60)
        recent = (done.stdout or '') + (done.stderr or '')
        full = self.run(['docker', 'logs', cid], 60)
        return recent.count('"msg":"request_completed"'), LISTENING in (full.stdout or '') + (full.stderr or '')


def replica(docker, service, cid, since):
    info = docker.inspect(cid)
    state, labels = info['State'], info['Config']['Labels']
    out = dict(id=cid[:12], service=service, number=int(labels.get('com.docker.compose.container-number', 0)), running=state['Running'],
               health=(state.get('Health') or {}).get('Status'), image=info['Image'], config_hash=labels.get('com.docker.compose.config-hash'),
               mounts=sorted([m.get('Source', ''), m.get('Destination', ''), bool(m.get('RW'))] for m in info.get('Mounts') or []))
    if state['Running']:
        out['received'] = docker.received(state['Pid'])
        out['cpu_seconds'] = docker.cpu_seconds(cid)
        if service == 'edge':
            out['requests'], out['listening'] = docker.edge_log(cid, since)
    return out


def sample(docker, since):
    return [replica(docker, service, cid, since) for service in SERVICES for cid in docker.ids(service, every=True)]


def busiest(docker, service, since):
    """The running replica that served most recently: the one whose loss the drill is about."""
    running = [replica(docker, service, cid, since) for cid in docker.ids(service)]
    if not running:
        raise RuntimeError('no_running_replica')
    return max(running, key=lambda r: (r.get('requests', 0), r.get('received', 0)))


def act(docker, action, memory, clock=time.time):
    """Perform one planned action. memory carries what later actions need (the unready replica's id)."""
    if action == 'edge_add_unready':
        before = set(docker.ids('edge', every=True))
        docker.scale(dict(edge=2), start=False)
        new = [c for c in docker.ids('edge', every=True) if c not in before]
        if len(new) != 1:
            raise RuntimeError('unexpected_replica_count')
        docker.check(['docker', 'network', 'disconnect', EGRESS, new[0]])
        memory['unready'] = new[0]
        docker.check(['docker', 'start', new[0]])
        return dict(replica=new[0][:12])
    if action == 'edge_ready':
        cid = memory.pop('unready')
        docker.check(['docker', 'network', 'connect', EGRESS, cid])
        return dict(replica=cid[:12])
    if action == 'edge_kill':
        cid = memory.pop('edge_victim', None)
        if not cid:
            raise RuntimeError(memory.pop('edge_victim_error', None) or 'no_prepared_victim')
        kill_started_ms = round(clock() * 1000)
        docker.check(['docker', 'kill', '--signal', 'KILL', cid])
        killed_at_ms = rfc3339_ms(docker.inspect(cid)['State'].get('FinishedAt'))
        if killed_at_ms is None:
            raise RuntimeError('finished_at_unavailable')
        return dict(replica=cid[:12], kill_started_ms=kill_started_ms, killed_at_ms=killed_at_ms)
    if action == 'valhalla_kill':
        victim = busiest(docker, 'valhalla', clock() - 60)
        docker.check(['docker', 'kill', '--signal', 'KILL', next(c for c in docker.ids('valhalla') if c.startswith(victim['id']))])
        return dict(replica=victim['id'])
    if action.endswith(('_restore', '_add')):
        docker.scale({action.split('_')[0]: 2})
        return {}
    if action == 'scale_down':
        docker.scale(dict(edge=1, valhalla=1))
        return {}
    raise ValueError(action)


def decisions(docker, since):
    """The policy unit's own JSON lines since `since`, only its fixed keys."""
    out = []
    for line in docker.check(['journalctl', '-u', POLICY_UNIT, '--since', f'@{since:.0f}', '-o', 'cat', '--no-pager']).splitlines():
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if isinstance(value, dict) and value.get('operation') == 'autoscale':
            out.append({k: value.get(k) for k in DECISION_KEYS})
    return out


def restore(docker, memory):
    """One replica of each service, running, with its networks. Returns the error kind or None."""
    try:
        if memory.get('unready'):
            docker.run(['docker', 'network', 'connect', EGRESS, memory.pop('unready')], 60)
        docker.scale(dict(edge=1, valhalla=1))
        return None
    except Exception as failure:
        return 'restore_' + type(failure).__name__


def main(argv, docker=None, sleep=time.sleep, clock=time.time, plan=PLAN):
    observe = argv[4:5] == ['observe']
    plan = () if observe else plan
    output, seconds, start_ms = argv[0], int(argv[1]), int(argv[2])
    docker = docker or Docker(base64.b64decode(argv[3]).decode())
    stopping = []
    signal.signal(signal.SIGTERM, lambda *_: stopping.append(True))

    def write(line):
        with open(output, 'a') as file:
            file.write(json.dumps(dict(t=round(clock(), 3), **line), sort_keys=True) + '\n')
    write(dict(event='started', start_ms=start_ms, plan=[list(x) for x in plan]))
    end, since, pending, memory = clock() + seconds, clock(), list(plan), {}
    began_at = clock()
    try:
        if observe:
            docker.check(['systemctl', 'is-active', POLICY_UNIT])
        else:
            docker.run(['systemctl', 'stop', POLICY_UNIT], 60)
        while clock() < end and not stopping:
            if pending and clock() * 1000 >= start_ms + pending[0][0] * 1000:
                offset, action = pending.pop(0)
                line = dict(event='action', action=action, planned_ms=start_ms + offset * 1000, started_ms=round(clock() * 1000), error_kind=None)
                try:
                    line.update(act(docker, action, memory, clock))
                except Exception as failure:  # a finite class name only, never the message
                    line['error_kind'] = 'unexpected_' + type(failure).__name__
                write(dict(line, done_ms=round(clock() * 1000)))
                continue
            if pending and pending[0][1] == 'edge_kill':
                kill_ms = start_ms + pending[0][0] * 1000
                prepare_ms = kill_ms - EDGE_KILL_PREPARE_BEFORE_S * 1000
                if clock() * 1000 >= prepare_ms:
                    if 'edge_victim' not in memory:
                        try:
                            victim = busiest(docker, 'edge', clock() - 60)
                            memory['edge_victim'] = next(c for c in docker.ids('edge') if c.startswith(victim['id']))
                        except Exception as failure:
                            memory['edge_victim'] = None
                            memory['edge_victim_error'] = 'unexpected_' + type(failure).__name__
                    # Start no new sample from 355 s until edge_kill finishes so a slow sample cannot delay the kill.
                    remaining = (kill_ms - clock() * 1000) / 1000
                    if remaining > 0:
                        sleep(min(0.25, remaining))
                    continue
            began = clock()
            try:
                value, error = sample(docker, since), None
            except Exception as failure:
                value, error = None, 'unexpected_' + type(failure).__name__
            write(dict(event='replicas', replicas=value, since=round(since, 3), error_kind=error))
            since = began
            wait = max(0.2, SAMPLE_S - (clock() - began))
            if pending and pending[0][1] == 'edge_kill':
                until_prepare = (start_ms + (pending[0][0] - EDGE_KILL_PREPARE_BEFORE_S) * 1000 - clock() * 1000) / 1000
                if until_prepare < wait:
                    wait = max(0.0, until_prepare)
            sleep(wait)
    finally:
        error = None
        if observe:
            try:
                write(dict(event='policy', decisions=decisions(docker, began_at)))
            except Exception as failure:
                error = 'unexpected_' + type(failure).__name__
        else:
            error = restore(docker, memory)
            docker.run(['systemctl', 'start', POLICY_UNIT], 60)
        try:
            final = sample(docker, since)
        except Exception as failure:
            final, error = None, error or 'unexpected_' + type(failure).__name__
        write(dict(event='stopped', actions=len(plan) - len(pending), replicas=final, error_kind=error))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
