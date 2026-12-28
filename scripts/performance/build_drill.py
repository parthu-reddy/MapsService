#!/usr/bin/env python3
"""P14-T018 build drill: runs on the VM (as root) beside the samplers, for the whole build stage or alone (calibration).

    python3 build_drill.py <output .jsonl> <seconds> <start epoch ms> <plan .json>

The plan (written by p14_oracle.py, execution/maps-priority/p14-t018-oracle B2-B5) names the builder binary
(maps-national-tiles, the hash-bound operator path), the admitted source, the profile, a work folder on its own volume and
the jobs in order: the candidate build (expect `complete`), then the exhaustion variants (expect `memory` or `disk`). Each
job starts at start + its offset, or when the previous job ends if that is later, with its own policy and approval. The
builder enforces the caps itself: its container gets --cpus, --memory/--memory-swap and the policy's disk budget, which
its workspace watcher enforces as JOB_DISK_QUOTA (internal/nationaltiles/run.go).

Every 5 s while a job runs it writes a `sample` line: the builder container's cgroup cpu usage, memory.current,
memory.max, cpu.max and cpu.weight, the job's workspace bytes, and the free bytes of the workspace's volume. When the job ends it writes an `exit`
line: the builder's exit code and its one JSON result line (status, code, activated), the native memory peak and
oom_kill count the worker saved, the workspace peak, and the seconds it ran. Then it removes the job's folder and says so
(`removed`): a candidate is never activated or kept (B6). Nothing here retries a job (`automatic_candidate_retries` 0).

It never prints an address, a path argument or a log line from the builder: results are numbers and finite codes.
SIGTERM stops the running job (the builder's own context kills its container) and the drill.
"""
import json
import os
import shutil
import signal
import subprocess
import sys
import time

LABEL = 'mapsservice.national.job'
SAMPLE_S = 5
CODE = set('ABCDEFGHIJKLMNOPQRSTUVWXYZ_0123456789')


def run(argv, timeout=20):
    return subprocess.run(argv, capture_output=True, text=True, timeout=timeout)


def tree_bytes(path):
    total = 0
    for folder, _, files in os.walk(path):
        for name in files:
            try:
                total += os.lstat(os.path.join(folder, name)).st_size
            except OSError:
                pass
    return total


def free_bytes(path):
    fs = os.statvfs(path)
    return fs.f_bavail * fs.f_frsize


def builder_cgroup():
    """The running builder container's cgroup readings, or None unless exactly one builder runs. The label's value is the
    builder's own run id, not the drill's job name; the drill runs one job at a time and the preflight refuses others."""
    ids = run(['docker', 'ps', '-q', '--no-trunc', '--filter', f'label={LABEL}']).stdout.split()
    if len(ids) != 1:
        return None
    base = f'/sys/fs/cgroup/system.slice/docker-{ids[0]}.scope'

    def read(name):
        try:
            with open(os.path.join(base, name)) as file:
                return file.read().strip()
        except OSError:
            return None
    usage = next((int(line.split()[1]) for line in (read('cpu.stat') or '').splitlines() if line.startswith('usage_usec ')), None)
    current = read('memory.current')
    return dict(cpu_usage_usec=usage, memory_current=int(current) if current and current.isdigit() else None, memory_max=read('memory.max'), cpu_max=read('cpu.max'),
                cpu_weight=read('cpu.weight'))


def result_line(stdout):
    """The builder's one JSON result: status, a finite code and whether it activated anything (never any other text)."""
    for line in reversed(stdout.splitlines()):
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if not isinstance(value, dict):
            continue
        if isinstance(value.get('result'), dict):  # success: {"run_id", "result": nationaltiles.Result}
            r = value['result']
            return dict(status='built' if isinstance(r.get('archive_sha256'), str) and len(r['archive_sha256']) == 64 else 'other', code=None,
                        activated=r.get('activated'), archive_bytes=r.get('archive_bytes') if isinstance(r.get('archive_bytes'), int) else None)
        code = value.get('code')  # refusal or failure: {"status": "rejected", "code", "activated"}
        return dict(status='rejected' if value.get('status') == 'rejected' else 'other',
                    code=code if isinstance(code, str) and code and set(code) <= CODE and len(code) <= 64 else None, activated=value.get('activated'), archive_bytes=None)
    return dict(status='none', code=None, activated=None, archive_bytes=None)


def native_facts(folder):
    """The worker's saved memory peak and oom_kill count (dockerArgs writes memory-peak.txt and memory-events.txt)."""
    peak, kills = None, None
    try:
        with open(os.path.join(folder, 'memory-peak.txt')) as file:
            peak = int(file.read().split()[0])
    except (OSError, ValueError, IndexError):
        pass
    try:
        with open(os.path.join(folder, 'memory-events.txt')) as file:
            kills = next((int(line.split()[1]) for line in file if line.startswith('oom_kill ')), None)
    except (OSError, ValueError):
        pass
    return peak, kills


def schedule(start_ms, jobs):
    """[(job, planned start ms)] in plan order."""
    return [(job, start_ms + job['offset_s'] * 1000) for job in jobs]


def main(argv, sleep=time.sleep, clock=time.time, popen=subprocess.Popen, read_cgroup=builder_cgroup, read_tree=tree_bytes, read_free=free_bytes):
    output, seconds, start_ms = argv[0], int(argv[1]), int(argv[2])
    with open(argv[3]) as file:
        plan = json.load(file)
    stopping = []
    signal.signal(signal.SIGTERM, lambda *_: stopping.append(True))

    def write(line):
        with open(output, 'a') as handle:
            handle.write(json.dumps(dict(t=round(clock(), 3), **line), sort_keys=True) + '\n')
    write(dict(event='started', start_ms=start_ms, jobs=[dict(name=j['name'], expect=j['expect'], offset_s=j['offset_s']) for j in plan['jobs']],
               work_free=read_free(plan['work'])))
    end = clock() + seconds
    for job, planned in schedule(start_ms, plan['jobs']):
        while clock() * 1000 < planned and clock() < end and not stopping:
            sleep(min(1.0, max(0.05, planned / 1000 - clock())))
        if stopping or clock() >= end:
            write(dict(event='skipped', job=job['name'], reason='stopped' if stopping else 'window_ended'))
            continue
        folder = os.path.join(plan['work'], job['name'])
        began = clock()
        write(dict(event='start', job=job['name'], planned_ms=planned, started_ms=round(began * 1000, 1)))
        process = popen([plan['binary'], '--source', plan['source'], '--water', plan['water'], '--profile', plan['profile'], '--output', folder, '--policy', job['policy'],
                         '--policy-sha256', job['policy_sha256'], '--approval', job['approval']], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        peak_workspace = 0
        while process.poll() is None:
            if stopping or clock() >= end:
                process.send_signal(signal.SIGTERM)
                break
            workspace = read_tree(folder) if os.path.isdir(folder) else 0
            peak_workspace = max(peak_workspace, workspace)
            write(dict(event='sample', job=job['name'], builder=read_cgroup(), workspace_bytes=workspace, work_free=read_free(plan['work'])))
            slept = clock()
            while process.poll() is None and clock() - slept < SAMPLE_S and not stopping:
                sleep(0.5)
        stdout, _ = process.communicate(timeout=600)
        memory_peak, oom_kills = native_facts(folder)
        final = read_tree(folder) if os.path.isdir(folder) else 0
        write(dict(event='exit', job=job['name'], exit_code=process.returncode, result=result_line(stdout or ''), memory_peak=memory_peak, oom_kills=oom_kills,
                   workspace_peak=max(peak_workspace, final), workspace_final=final, seconds=round(clock() - began, 1), work_free=read_free(plan['work'])))
        shutil.rmtree(folder, ignore_errors=True)
        write(dict(event='removed', job=job['name'], remaining=os.path.exists(folder)))
    write(dict(event='stopped'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
