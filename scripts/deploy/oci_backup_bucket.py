#!/usr/bin/env python3
"""Creates a private Object Storage bucket for a deployment's backups, and lets that deployment's server use it.

Run it in Oracle Cloud Shell, where the `oci` command is already signed in as you. It asks for no key or password.

  python3 oci_backup_bucket.py                                              lists your compartments and dynamic groups
  python3 oci_backup_bucket.py --compartment C --dynamic-group G            shows what it would create, changes nothing
  python3 oci_backup_bucket.py --compartment C --dynamic-group G --apply    creates it

It makes sure that these exist, and creates only what is missing:
  1. the dynamic group that names the server (created only when --instance gives the server's OCID)
  2. the bucket: private, Standard tier, no versioning, so that a deleted backup frees its space
  3. a policy that lets that group manage the objects of this one bucket
  4. a quota of 10 GB, the Standard-tier storage that is free on a pay-as-you-go account. Oracle sets quotas per compartment, not per bucket: it caps ALL
     Object Storage in the compartment and those below it, in each region. At the cap, uploads fail; nothing is deleted.
     --max-gb N sets another cap, now or later. --max-gb 0 leaves quotas alone.
Running it again is safe. Something that exists with other settings is reported and never changed; only the cap
changes, and only when --max-gb names a new one.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time

NAME = re.compile(r'[A-Za-z0-9._-]{1,100}')  # names go into policy statements, so nothing that could end a quoted string
DEFAULT_GB = 10  # what a pay-as-you-go account may keep in the Standard tier for free
LIMIT = re.compile(r'set object-storage quota storage-bytes to (\d+) in (.+)')
WANTED = {'public-access-type': 'NoPublicAccess', 'storage-tier': 'Standard', 'versioning': 'Disabled'}


class Refused(Exception):
    pass


def oci(*arguments, missing_ok=False):
    if not shutil.which('oci'):
        raise Refused('the oci command is not installed here; use Oracle Cloud Shell, or install and sign in to it first')
    done = subprocess.run(['oci', *arguments, '--output', 'json'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, universal_newlines=True)
    if done.returncode:
        if missing_ok and re.search(r'"status": 404\b', done.stderr):
            return None
        raise Refused('oci {} failed:\n{}'.format(' '.join(arguments[:3]), done.stderr.strip()[-800:]))
    return json.loads(done.stdout)['data'] if done.stdout.strip() else []  # an empty list prints nothing at all


def plain(kind, value):
    if not NAME.fullmatch(value):
        raise Refused('{} may only have letters, digits, dots, dashes and underscores: {!r}'.format(kind, value))
    return value


def one(kind, found, wanted):
    if len(found) != 1:
        raise Refused('{} {} named {!r}; run without options to see the list'.format(len(found) or 'no', kind, wanted))
    return found[0]


class Setup:
    def __init__(self, options):
        self.options = options
        self.tenancy = options.tenancy or os.environ.get('OCI_TENANCY') or ''
        if not self.tenancy.startswith('ocid1.tenancy.'):
            raise Refused('no tenancy: run this in Oracle Cloud Shell, or give --tenancy <OCID>')
        regions = oci('iam', 'region-subscription', 'list', '--tenancy-id', self.tenancy)
        # Identity and quota changes are accepted only in the home region; the bucket goes where the server is.
        self.home = ['--region', one('home region', [r['region-name'] for r in regions if r['is-home-region']], 'home')]
        self.region = ['--region', options.region] if options.region else []
        found = oci('iam', 'compartment', 'list', '--compartment-id', self.tenancy, '--compartment-id-in-subtree', 'true',
                    '--lifecycle-state', 'ACTIVE', '--all', *self.home)
        self.compartments = {c['id']: c for c in found}

    def path(self, identity):
        """parent:child, the way a quota names a nested compartment."""
        names = []
        while identity in self.compartments:
            names.insert(0, self.compartments[identity]['name'])
            identity = self.compartments[identity]['compartment-id']
        return ':'.join(names)

    def groups(self):
        return oci('iam', 'dynamic-group', 'list', '--all', *self.home)

    def rule(self, group):
        # Oracle's list leaves the rule empty; only reading the one group returns it.
        return oci('iam', 'dynamic-group', 'get', '--dynamic-group-id', group['id'], *self.home)['matching-rule']

    def show_choices(self):
        print('Compartments (--compartment takes a name, a path or an OCID; "root" is the tenancy itself):')
        for path in sorted(self.path(identity) for identity in self.compartments):
            print('  ' + path)
        print('Dynamic groups (--dynamic-group):')
        for group in self.groups():
            print('  {}   {}'.format(group['name'], self.rule(group)))

    def compartment(self):
        wanted = self.options.compartment
        if wanted in ('root', self.tenancy):
            return self.tenancy
        return one('compartment', [i for i, c in self.compartments.items() if wanted in (i, c['name'], self.path(i))], wanted)

    def missing(self):
        """What has to be created, as (text, oci arguments). Refuses when something exists with other settings."""
        options, todo = self.options, []
        compartment, bucket, group = self.compartment(), options.bucket, options.dynamic_group
        root = compartment == self.tenancy

        found = [g for g in self.groups() if g['name'] == group]
        if not found and not options.instance:
            raise Refused('no dynamic group named {!r}; give --instance <the server\'s OCID> to create it'.format(group))
        if not found:
            rule = "ANY {{instance.id = '{}'}}".format(options.instance)
            todo.append(('dynamic group {}: {}'.format(group, rule),
                         ['iam', 'dynamic-group', 'create', '--name', group, '--description', 'Server that writes backups to ' + bucket,
                          '--matching-rule', rule, *self.home]))
        elif options.instance and "'{}'".format(options.instance) not in self.rule(found[0]):
            raise Refused('dynamic group {} exists but does not name that server: {}'.format(group, self.rule(found[0])))

        self.namespace = oci('os', 'ns', 'get', *self.region)
        self.bucket = oci('os', 'bucket', 'get', '--namespace', self.namespace, '--bucket-name', bucket,
                          '--fields', 'approximateSize', *self.region, missing_ok=True)
        if self.bucket is None:
            todo.append(('bucket {}: private, Standard tier, no versioning'.format(bucket),
                         ['os', 'bucket', 'create', '--namespace', self.namespace, '--compartment-id', compartment, '--name', bucket,
                          '--public-access-type', 'NoPublicAccess', '--storage-tier', 'Standard', '--versioning', 'Disabled', *self.region]))
        else:
            wrong = ['{} is {}, not {}'.format(key, self.bucket.get(key), value)
                     for key, value in dict(WANTED, **{'compartment-id': compartment}).items() if self.bucket.get(key) != value]
            if wrong:
                raise Refused('bucket {} exists with other settings: {}'.format(bucket, '; '.join(wrong)))

        place = 'tenancy' if root else 'compartment id ' + compartment
        statement = "Allow dynamic-group {} to manage objects in {} where target.bucket.name='{}'".format(group, place, bucket)
        policies = oci('iam', 'policy', 'list', '--compartment-id', compartment, '--all', *self.home)
        self.expect(todo, 'policy', bucket + '-access', statement, [(p['name'], p['statements']) for p in policies],
                    ['iam', 'policy', 'create', '--compartment-id', compartment, '--description', 'Server access to the backup bucket ' + bucket])

        if options.max_gb != 0:
            self.limit(todo, compartment, root)
        return todo

    def expect(self, todo, kind, name, statement, existing, create):
        found = [statements for found_name, statements in existing if found_name == name]
        if not found:
            todo.append(('{} {}: {}'.format(kind, name, statement),
                         [*create, '--name', name, '--statements', json.dumps([statement]), *self.home]))
        elif found[0] != [statement]:
            raise Refused('{} {} exists with other statements: {}\nwanted: {}'.format(kind, name, found[0], statement))


    def limit(self, todo, compartment, root):
        options, path = self.options, self.path(compartment)
        if not root and not all(NAME.fullmatch(part) for part in path.split(':')):
            raise Refused('a quota cannot be written for the compartment name {!r}; use --max-gb 0'.format(path))
        name, place = options.bucket + '-limit', 'tenancy' if root else 'compartment ' + path
        found = [q for q in oci('limits', 'quota', 'list', '--compartment-id', self.tenancy, '--all', *self.home) if q['name'] == name]
        wanted = 'set object-storage quota storage-bytes to {} in ' + place
        if not found:
            statement = wanted.format((options.max_gb or DEFAULT_GB) * 1000 ** 3)
            todo.append(('quota {}: {}'.format(name, statement),
                         ['limits', 'quota', 'create', '--compartment-id', self.tenancy, '--name', name, '--description',
                          'Object Storage limit of the compartment that holds ' + options.bucket,
                          '--statements', json.dumps([statement]), *self.home]))
            return
        now = oci('limits', 'quota', 'get', '--quota-id', found[0]['id'], *self.home)['statements']
        parts = LIMIT.fullmatch(now[0]) if len(now) == 1 else None
        if not parts or parts.group(2) != place:
            raise Refused('quota {} exists with other statements: {}'.format(name, now))
        # A cap that exists stays, unless this run names another: a plain rerun must not undo a raised one.
        statement = wanted.format(options.max_gb * 1000 ** 3) if options.max_gb else now[0]
        if statement != now[0]:
            todo.append(('quota {}: {} (was {:g} GB)'.format(name, statement, int(parts.group(1)) / 1000 ** 3),
                         ['limits', 'quota', 'update', '--quota-id', found[0]['id'], '--statements', json.dumps([statement]), '--force', *self.home]))


def run(options, wait=time.sleep):
    setup = Setup(options)
    if not options.compartment or not options.dynamic_group:
        setup.show_choices()
        return 0
    todo = setup.missing()
    for text, _ in todo:
        print(('setting up ' if options.apply else 'would set up ') + text)
    if todo and not options.apply:
        print('\nNothing was changed. Run the same command with --apply to do this.')
        return 0
    for _, arguments in todo:
        oci(*arguments)
    # A new policy or group can take a few seconds to show in a listing.
    for attempt in range(10):
        left = setup.missing()
        if not left:
            break
        wait(3)
    else:
        raise Refused('created, but not visible after 30 seconds: ' + '; '.join(text for text, _ in left))
    print('ready. These two values are identifiers, not secrets:')
    print('  maps_backup_bucket={}\n  maps_backup_namespace={}'.format(options.bucket, setup.namespace))
    print('  stored now: about {:.2f} GB'.format((setup.bucket.get('approximate-size') or 0) / 1000 ** 3))
    return 0


def parse(arguments):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--bucket', default='maps-backups')
    parser.add_argument('--compartment', help='name, path (parent:child) or OCID; "root" for the tenancy itself')
    parser.add_argument('--dynamic-group', help='the dynamic group that contains the server')
    parser.add_argument('--instance', help='the server\'s OCID: creates the dynamic group when it does not exist')
    parser.add_argument('--max-gb', type=int, help='cap on all Object Storage in the compartment, in GB (a new cap: 10; 0: no quota)')
    parser.add_argument('--region', help='region of the bucket (default: the region Cloud Shell was opened in)')
    parser.add_argument('--tenancy', help='only needed outside Cloud Shell')
    parser.add_argument('--apply', action='store_true', help='create what is missing; without it nothing is changed')
    options = parser.parse_args(arguments)
    plain('--bucket', options.bucket)
    if options.dynamic_group:
        plain('--dynamic-group', options.dynamic_group)
    if options.instance and not re.fullmatch(r'ocid1\.instance\.[a-z0-9.-]+', options.instance):
        raise Refused('--instance needs the OCID of a server (ocid1.instance....)')
    if options.max_gb is not None and options.max_gb < 0:
        raise Refused('--max-gb cannot be negative')
    return options


def main(arguments=None):
    try:
        return run(parse(arguments))
    except Refused as reason:
        print('stopped: {}'.format(reason), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
