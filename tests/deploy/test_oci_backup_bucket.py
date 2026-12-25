"""scripts/deploy/oci_backup_bucket.py against a stand-in `oci` command that keeps its state in a file."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import oci_backup_bucket as tool  # noqa: E402
import stack  # noqa: E402

TENANCY, MAPS, NESTED, SERVER = 'ocid1.tenancy.oc1..t', 'ocid1.compartment.oc1..maps', 'ocid1.compartment.oc1..nested', 'ocid1.instance.oc1.x.server'
RULE = f"ANY {{instance.id = '{SERVER}'}}"
FAKE = r'''#!__PYTHON__
import json, os, sys
path = os.environ['FAKE_OCI']; state = json.load(open(path)); a = sys.argv[1:]; verb = tuple(a[:3])
if a[:3] == ['os', 'ns', 'get']: pass
option = lambda name: a[a.index(name) + 1] if name in a else None
def answer(value):
    if value != []: print(json.dumps({'data': value}))
    sys.exit(0)
def fail(status, code):
    sys.stderr.write('ServiceError:\n' + json.dumps({'code': code, 'status': status}, indent=4)); sys.exit(1)
state['calls'].append(a)
def save(): json.dump(state, open(path, 'w'))
save()
if state.get('fail') and state['fail'][0] == list(verb): fail(*state['fail'][1:])
if verb[0] in ('iam', 'limits') and option('--region') != 'home-1': fail(403, 'NotAllowed')
if verb == ('iam', 'region-subscription', 'list'): answer([])
if verb == ('iam', 'compartment', 'list'): answer(state['compartments'])
if verb == ('iam', 'dynamic-group', 'list'): answer([dict(g, id=g['name'], **{'matching-rule': None}) for g in state['groups']])
if verb == ('iam', 'dynamic-group', 'get'): answer([g for g in state['groups'] if g['name'] == option('--dynamic-group-id')][0])
if verb == ('iam', 'policy', 'list'): answer([p for p in state['policies'] if p['at'] == option('--compartment-id')])
if verb == ('os', 'ns', 'get'): answer('namespace1')
if verb == ('os', 'bucket', 'get'):
    found = state['buckets'].get(option('--bucket-name')); answer(found) if found else fail(404, 'BucketNotFound')
if verb == ('limits', 'quota', 'list'): answer([{'id': q['id'], 'name': q['name']} for q in state['quotas']])
if verb == ('limits', 'quota', 'get'): answer([q for q in state['quotas'] if q['id'] == option('--quota-id')][0])
name = option('--name')
if verb == ('iam', 'dynamic-group', 'create'): state['groups'].append({'name': name, 'matching-rule': option('--matching-rule')})
elif verb == ('iam', 'policy', 'create'): state['policies'].append({'at': option('--compartment-id'), 'name': name, 'statements': json.loads(option('--statements'))})
elif verb == ('limits', 'quota', 'create'): state['quotas'].append({'id': 'q1', 'name': name, 'statements': json.loads(option('--statements'))})
elif verb == ('limits', 'quota', 'update'): state['quotas'][0]['statements'] = json.loads(option('--statements'))
elif verb == ('os', 'bucket', 'create'): state['buckets'][name] = {'compartment-id': option('--compartment-id'), 'public-access-type': option('--public-access-type'),
    'storage-tier': option('--storage-tier'), 'versioning': option('--versioning'), 'approximate-size': None}
else: fail(400, 'unexpected ' + ' '.join(a))
save(); answer({})
'''


class Bucket(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.state_file, fake = Path(folder.name)/'state.json', Path(folder.name)/'oci'
        # The home region is asked for without a region, so that one call is answered outside the region rule.
        fake.write_text(FAKE.replace('__PYTHON__', sys.executable).replace(
            "if verb[0] in ('iam', 'limits') and", "if verb == ('iam', 'region-subscription', 'list'): answer([{'region-name': 'far-1', 'is-home-region': False}, "
            "{'region-name': 'home-1', 'is-home-region': True}])\nif verb[0] in ('iam', 'limits') and"))
        fake.chmod(0o755)
        self.save(dict(calls=[], groups=[{'name': 'maps-vm', 'matching-rule': RULE}], policies=[], quotas=[], buckets={}, compartments=[
            {'id': MAPS, 'name': 'maps', 'compartment-id': TENANCY}, {'id': NESTED, 'name': 'inner', 'compartment-id': MAPS}]))
        env = mock.patch.dict(os.environ, {'PATH': f"{folder.name}:{os.environ['PATH']}", 'FAKE_OCI': str(self.state_file), 'OCI_TENANCY': TENANCY})
        env.start()
        self.addCleanup(env.stop)

    def save(self, state):
        self.state_file.write_text(json.dumps(state))

    @property
    def state(self):
        return json.loads(self.state_file.read_text())

    def change(self, **values):
        self.save(dict(self.state, **values))

    def tool(self, *arguments, compartment='maps', group='maps-vm'):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), mock.patch.object(tool.time, 'sleep'):
            code = tool.main(['--compartment', compartment, '--dynamic-group', group, *arguments])
        return code, out.getvalue() + err.getvalue()

    def writes(self):
        return [' '.join(c[:3]) for c in self.state['calls'] if c[2] in ('create', 'update', 'delete')]

    def refused(self, reason, *arguments, **names):
        before = {k: v for k, v in self.state.items() if k != 'calls'}
        code, text = self.tool('--apply', *arguments, **names)
        self.assertEqual(code, 1, text)
        self.assertIn(reason, text)
        self.assertEqual({k: v for k, v in self.state.items() if k != 'calls'}, before)
        self.assertEqual(self.writes(), [])

    def test_without_apply_nothing_changes(self):
        code, text = self.tool()
        self.assertEqual((code, self.writes()), (0, []))
        for part in ('bucket maps-backups: private', 'policy maps-backups-access', 'quota maps-backups-limit', 'Nothing was changed'):
            self.assertIn(part, text)

    def test_apply_creates_a_private_capped_bucket_only_that_group_can_use(self):
        code, text = self.tool('--apply')
        self.assertEqual(code, 0, text)
        state = self.state
        self.assertEqual(state['buckets'], {'maps-backups': {'compartment-id': MAPS, 'public-access-type': 'NoPublicAccess',
                                                             'storage-tier': 'Standard', 'versioning': 'Disabled', 'approximate-size': None}})
        self.assertEqual([(p['at'], p['statements']) for p in state['policies']], [
            (MAPS, [f"Allow dynamic-group maps-vm to manage objects in compartment id {MAPS} where target.bucket.name='maps-backups'"])])
        self.assertEqual(state['quotas'][0]['statements'], ['set object-storage quota storage-bytes to 10000000000 in compartment maps'])
        # What it prints is what the backup command accepts.
        printed = dict(line.strip().split('=', 1) for line in text.splitlines() if '=' in line and line.startswith('  maps_backup'))
        self.assertEqual(stack.backup_bucket(printed), ('maps-backups', 'namespace1'))

    def test_running_again_changes_nothing(self):
        self.tool('--apply')
        self.change(calls=[])
        code, text = self.tool('--apply')
        self.assertEqual((code, self.writes()), (0, []), text)

    def test_the_cap_changes_only_when_named(self):
        self.tool('--apply')
        self.tool('--apply', '--max-gb', '50')
        self.assertEqual(self.state['quotas'][0]['statements'], ['set object-storage quota storage-bytes to 50000000000 in compartment maps'])
        self.tool('--apply')
        self.assertIn('50000000000', self.state['quotas'][0]['statements'][0])

    def test_zero_leaves_quotas_alone(self):
        self.tool('--apply', '--max-gb', '0')
        self.assertEqual(self.state['quotas'], [])

    def test_a_nested_compartment_and_the_tenancy_are_named_as_oracle_expects(self):
        self.tool('--apply', compartment='inner')
        self.assertTrue(self.state['quotas'][0]['statements'][0].endswith('in compartment maps:inner'))
        self.change(quotas=[], policies=[], buckets={})
        self.tool('--apply', compartment='root')
        self.assertTrue(self.state['quotas'][0]['statements'][0].endswith('in tenancy'))
        self.assertIn('manage objects in tenancy where', self.state['policies'][0]['statements'][0])

    def test_a_bucket_with_other_settings_is_refused_and_left_alone(self):
        good = {'compartment-id': MAPS, 'public-access-type': 'NoPublicAccess', 'storage-tier': 'Standard', 'versioning': 'Disabled'}
        for key, value in {'public-access-type': 'ObjectRead', 'versioning': 'Enabled', 'storage-tier': 'Archive', 'compartment-id': NESTED}.items():
            with self.subTest(key):
                self.change(calls=[], buckets={'maps-backups': dict(good, **{key: value})})
                self.refused(key + ' is ' + value)

    def test_a_policy_or_quota_with_other_statements_is_refused(self):
        self.change(policies=[{'at': MAPS, 'name': 'maps-backups-access', 'statements': ['Allow any-user to manage objects in tenancy']}])
        self.refused('policy maps-backups-access exists with other statements')
        self.change(calls=[], policies=[], quotas=[{'id': 'q1', 'name': 'maps-backups-limit', 'statements': ['zero object-storage quota storage-bytes in tenancy']}])
        self.refused('quota maps-backups-limit exists with other statements', '--max-gb', '30')

    def test_an_unreadable_bucket_is_not_taken_for_a_missing_one(self):
        self.change(fail=[['os', 'bucket', 'get'], 500, 'InternalError'])
        self.refused('InternalError')

    def test_the_dynamic_group_is_created_only_from_a_server(self):
        self.change(groups=[])
        self.refused('no dynamic group named')
        code, text = self.tool('--apply', '--instance', SERVER)
        self.assertEqual((code, self.state['groups']), (0, [{'name': 'maps-vm', 'matching-rule': RULE}]), text)

    def test_a_group_without_that_server_is_refused(self):
        self.refused('does not name that server', '--instance', 'ocid1.instance.oc1.x.other')
        code, text = self.tool('--instance', SERVER)
        self.assertEqual(code, 0, text)

    def test_an_unknown_or_ambiguous_compartment_is_refused(self):
        self.refused('no compartment named', compartment='nope')
        self.change(compartments=self.state['compartments'] + [{'id': 'ocid1.compartment.oc1..two', 'name': 'inner', 'compartment-id': TENANCY}])
        self.refused('2 compartment named', compartment='inner')

    def test_a_name_cannot_widen_the_policy(self):
        self.refused('--bucket may only have', '--bucket', "x' or target.bucket.name!='")
        self.refused('--dynamic-group may only have', group='a to manage all-resources in tenancy')

    def test_without_the_oracle_command_it_says_so(self):
        with mock.patch.dict(os.environ, {'PATH': '/nonexistent'}):
            code, text = self.tool()
        self.assertEqual(code, 1)
        self.assertIn('the oci command is not installed here', text)

    def test_without_names_it_lists_the_choices(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(tool.main([]), 0)
        self.assertIn('maps:inner', out.getvalue())
        self.assertIn('maps-vm   ' + RULE, out.getvalue())
        self.assertEqual(self.writes(), [])


if __name__ == '__main__':
    unittest.main()
