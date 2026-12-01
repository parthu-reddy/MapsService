#!/usr/bin/env python3
"""Log the deployment target's root Docker in to the Maps registry as the pull-only user. Run by a person, not an agent.

    python3 scripts/deploy/registry_login.py

Opens an interactive SSH session (a TTY, so `docker login` prompts on the VM) and runs
`sudo docker login hyd.ocir.io -u axboggo7hxqm/maps-vm-puller`. The auth token is typed at that prompt only: it never
passes through this script, an agent, Git, a log or an argument. Compose runs as root (stack.py), so the login lands in
root's Docker config. Phase 6 HumanResponsibility H6a covers creating the user and its token.
"""
import subprocess
import sys

import pins
import remote

PULLER = 'maps-vm-puller'


def main():
    host = pins.registry().split('/')[0]
    username = f'{pins.MAPS_NAMESPACE}/{PULLER}'
    argv = remote.ssh_argv(remote.load_target())
    argv[argv.index('BatchMode=yes')] = 'BatchMode=no'  # the login needs a prompt
    argv.insert(1, '-t')
    return subprocess.run([*argv, f'sudo docker login {host} -u {username}']).returncode


if __name__ == '__main__':
    sys.exit(main())
