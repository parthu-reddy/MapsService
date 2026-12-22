"""What a publish builds and what it pins (scripts/deploy/publish_plan.py), with the registry and fingerprints stubbed."""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import image_inputs  # noqa: E402
import pins  # noqa: E402
import publish_plan  # noqa: E402

COMMIT, OLD = 'a'*40, 'b'*40
NOW = datetime(2026, 12, 23, 12, tzinfo=timezone.utc)
CONFIG = json.loads((ROOT/image_inputs.CONFIG).read_text())
SYSTEM = {name for name, entry in CONFIG['images'].items() if entry['system_packages']}


def digest(character):
    return 'sha256:'+character*64


def pin_text(name, inputs='1'*64, built='2026-12-22T12:00:00Z'):
    values = dict(TAG='old', DIGEST=digest('2'), SOURCE=f'MapsService@{OLD}', COMMIT=OLD, INPUTS=inputs, BUILT=built)
    return ''.join(f'{name.upper()}_{key}={value}\n' for key, value in values.items())


class PublishPlan(unittest.TestCase):
    def setUp(self):
        self.pins = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for name in pins.IMAGES:
            (self.pins/f'{name}.env').write_text(pin_text(name))

    def decide(self, changed=(), exists=lambda name, digest: True, now=NOW, **options):
        images = {name: image_inputs.Image(('9' if name in changed else '1')*64, entry, None, {})
                  for name, entry in CONFIG['images'].items()}
        with mock.patch.object(image_inputs, 'images', return_value=images) as read:
            plan = publish_plan.decide(COMMIT, exists=exists, now=now, pins_dir=self.pins, **options)
        self.assertEqual(read.call_args.args[0], COMMIT)
        self.assertEqual(set(plan['build']) | set(plan['keep']), set(pins.IMAGES))
        self.assertFalse(set(plan['build']) & set(plan['keep']))
        return plan

    def answers(self, plan):
        return {name: dict(tag=COMMIT, digest=digest('3'), source=f'MapsService@{COMMIT}') for name in plan['build']}

    def settle(self, plan, received):
        return publish_plan.settle(plan, received, built='2026-12-23T12:00:00Z', pins_dir=self.pins)

    def contents(self):
        return {path.name: path.read_text() for path in self.pins.iterdir()}

    def test_nothing_changed_builds_nothing_and_leaves_every_pin(self):
        before, plan = self.contents(), self.decide()
        self.assertEqual(plan['build'], {})
        self.assertEqual(self.settle(plan, {}), [])
        self.assertEqual(self.contents(), before)

    def test_only_a_changed_image_is_built_and_pinned(self):
        before, plan = self.contents(), self.decide(changed={'app'})
        self.assertEqual(set(plan['build']), {'app'})
        self.assertIn('inputs changed since bbbbbbbbbbbb', plan['build']['app']['reason'])
        self.assertEqual(self.settle(plan, self.answers(plan)), ['app'])
        after = self.contents()
        self.assertEqual({name for name in after if after[name] != before[name]}, {'app.env'})
        self.assertEqual(pins.parse('app', after['app.env']), dict(tag=COMMIT, digest=digest('3'), commit=COMMIT,
                         source=f'MapsService@{COMMIT}', inputs='9'*64, built='2026-12-23T12:00:00Z'))

    def test_system_packages_are_refreshed_at_the_age_and_not_before(self):
        built = datetime(2026, 12, 22, 12, tzinfo=timezone.utc)
        due = built+timedelta(days=CONFIG['refresh_days'])
        self.assertEqual(self.decide(now=due-timedelta(seconds=1))['build'], {})
        self.assertEqual(set(self.decide(now=due)['build']), SYSTEM)
        self.assertEqual(set(self.decide(now=built-timedelta(seconds=1))['build']), SYSTEM)  # a time in the future is not trusted
        self.assertTrue(SYSTEM and SYSTEM != set(pins.IMAGES))

    def test_a_digest_gone_from_the_registry_is_built_again(self):
        asked = []
        plan = self.decide(exists=lambda name, value: asked.append((name, value)) or name != 'martin')
        self.assertEqual(set(plan['build']), {'martin'})
        self.assertEqual(sorted(asked), sorted((name, digest('2')) for name in pins.IMAGES))

    def test_an_image_can_be_asked_for_and_a_wrong_name_stops(self):
        self.assertEqual(set(self.decide(asked=['valhalla'])['build']), {'valhalla'})
        with self.assertRaisesRegex(publish_plan.PlanError, 'typo'):
            self.decide(asked=['typo'])

    def test_an_invalid_pin_stops_the_plan(self):
        (self.pins/'redis.env').write_text(pin_text('redis', inputs=''))
        with self.assertRaisesRegex(publish_plan.PlanError, 'redis'):
            self.decide()

    def test_pins_are_written_only_when_all_of_them_can_be(self):
        plan, before = self.decide(changed={'app', 'tools'}), self.contents()
        good = self.answers(plan)
        cases = {'a build is missing': ({'app': good['app']}, "not built: \\['tools'\\]"),
                 'an unplanned build arrived': ({**good, 'caddy': good['app']}, "not planned: \\['caddy'\\]"),
                 'one has no digest': ({**good, 'tools': {**good['tools'], 'digest': ''}}, 'tools: digest')}
        for label, (received, message) in cases.items():
            with self.subTest(label), self.assertRaisesRegex(publish_plan.PlanError, message):
                self.settle(plan, received)
            self.assertEqual(self.contents(), before)

    def test_a_kept_pin_that_moved_since_the_plan_stops(self):
        plan = self.decide(changed={'app'})
        (self.pins/'caddy.env').write_text(pin_text('caddy', inputs='8'*64))
        before = self.contents()
        with self.assertRaisesRegex(publish_plan.PlanError, 'caddy: its pin changed'):
            self.settle(plan, self.answers(plan))
        self.assertEqual(self.contents(), before)

    def test_an_incomplete_plan_stops(self):
        plan = self.decide(changed={'app'})
        del plan['keep']['cache']
        with self.assertRaisesRegex(publish_plan.PlanError, 'every image exactly once'):
            self.settle(plan, self.answers(plan))

    def test_the_registry_check_covers_every_part_of_an_index(self):
        for held, expected in (({'2', '4', '5'}, True), ({'2', '4'}, False), (set(), False)):
            client = mock.Mock()
            client.manifest.side_effect = lambda repo, value, token: (
                dict(children=[digest('4'), digest('5')] if value == digest('2') else []) if value[-1] in held else None)
            with self.subTest(held), mock.patch.object(publish_plan.ocir_cleanup, 'RegistryClient', return_value=client), \
                    mock.patch.object(publish_plan.ocir_cleanup, 'credentials', return_value=('user', 'token')):
                self.assertIs(publish_plan.registry_holds('valhalla', digest('2')), expected)

    def test_answers_must_be_complete_files(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (folder/'app.json').write_text(json.dumps(dict(tag='t', digest=digest('3'), source='s')))
        self.assertEqual(set(publish_plan.read_digests(folder)), {'app'})
        (folder/'tools.json').write_text(json.dumps(dict(tag='t', digest=digest('3'))))
        with self.assertRaisesRegex(publish_plan.PlanError, 'tools.json'):
            publish_plan.read_digests(folder)


if __name__ == '__main__':
    unittest.main()
