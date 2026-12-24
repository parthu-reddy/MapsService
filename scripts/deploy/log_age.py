#!/usr/bin/env python3
"""Keep the services' logs on the server for a number of days. Runs on the server as root, once a day (stack.py log_files).

  log_age.py PROJECT DAYS          # remove every older line of every container of the compose project, stopped ones too
  log_age.py PROJECT DAYS --check  # read only: the oldest line, and how many files hold one more than a day over the limit

Docker limits a json-file log by size only, so a quiet service would keep its lines for months. The daemon holds the log
open for appending, so a file is cut in place, never replaced. A line that the daemon writes in the microseconds between
the last read and the cut would be lost.
"""
import datetime
import glob
import json
import os
import re
import subprocess
import sys


def docker(*args):
    return subprocess.run(['docker', *args], check=True, capture_output=True, text=True).stdout


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def stamp(moment):
    return moment.strftime('%Y-%m-%dT%H:%M:%S')


def line_time(raw):
    """The UTC second a line was written, or None for one that is not a whole log line."""
    try:
        value = json.loads(raw)['time'][:19]
    except (ValueError, KeyError, TypeError):
        return None
    return value if re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d', value) else None


def log_files(project):
    """[(path)] of every log of the project's containers. Any log this script cannot limit stops the run by name."""
    ids = docker('ps', '--all', '--quiet', '--no-trunc', '--filter', f'label=com.docker.compose.project={project}').split()
    if not ids:
        return 0, []
    files = []
    for row in docker('inspect', '--format', '{{.Name}} {{.HostConfig.LogConfig.Type}} {{.LogPath}}', *ids).splitlines():
        name, driver, path = (row.split(' ', 2) + ['', ''])[:3]
        if driver != 'json-file' or not re.fullmatch(r'.*/([0-9a-f]{64})/\1-json\.log', path):
            raise ValueError(f'log_not_limited:{name}')
        files += [p for p in [path, *glob.glob(glob.escape(path) + '.*')] if os.path.exists(p)]
    return len(ids), files


def first_kept(handle, cutoff):
    """The offset of the first line from the cutoff on; the end when every line is older."""
    offset = 0
    for raw in handle:
        at = line_time(raw)
        if at is not None and at >= cutoff:
            return offset
        offset += len(raw)
    return offset


def trim(path, cutoff):
    with open(path, 'rb') as handle:
        offset = first_kept(handle, cutoff)
        if offset == 0:
            return
        handle.seek(offset)
        with open(path, 'ab') as out:
            kept = handle.read()
            kept += handle.read()
            os.ftruncate(out.fileno(), 0)
            out.write(kept)


def oldest(path):
    with open(path, 'rb') as handle:
        return next((at for at in map(line_time, handle) if at), None)


def main(argv):
    project, days, moment = argv[0], int(argv[1]), now()
    try:
        containers, files = log_files(project)
    except ValueError as error:
        print(str(error))
        return 1
    if argv[2:] != ['--check']:
        for path in files:
            trim(path, stamp(moment - datetime.timedelta(days=days)))
    times = [at for at in map(oldest, files) if at]
    late = sum(at < stamp(moment - datetime.timedelta(days=days + 1)) for at in times)
    age = (moment - datetime.datetime.fromisoformat(min(times) + '+00:00')).days if times else 0
    print(f'oldest_days={age} late={late} containers={containers}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
