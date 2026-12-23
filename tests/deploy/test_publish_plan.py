"""What a publish builds and what it pins (scripts/deploy/publish_plan.py), with the registry and fingerprints stubbed."""
import contextlib
import io
import json
import os
import subprocess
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
        self.assertEqual(plan['pins'], {name: (self.pins/f'{name}.env').read_text() for name in pins.IMAGES})
        return plan

    def answers(self, plan):
        names = [publish_plan.part(name, p) for name, image in plan['build'].items() for p in image['platforms']]
        names += [f'{name}--index' for name, image in plan['build'].items() if len(image['platforms']) > 1]
        return {name: digest('4' if name.endswith('--index') else '3') for name in names}

    def settle(self, plan, digests):
        return publish_plan.settle(plan, digests, pins_dir=self.pins)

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
                         source=f'MapsService@{COMMIT} deploy/Dockerfile.app', inputs='9'*64, built='2026-12-23T12:00:00Z'))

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

    def test_each_image_names_what_it_was_built_from(self):
        build = self.decide(asked=['gateway', 'martin', 'valhalla'])['build']
        java = json.loads((ROOT/'deploy/java-integration.json').read_text())['ApiGateway']
        self.assertEqual((build['gateway']['tag'], build['gateway']['source']), (java, f'ApiGateway@{java}'))
        upstream = json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['martin']['platforms']['linux/arm64']
        self.assertEqual(build['martin']['source'], upstream)
        self.assertEqual(build['martin']['tag'], 'upstream-' + upstream.split('@sha256:')[1][:12])
        self.assertEqual((build['valhalla']['tag'], build['valhalla']['source']),
                         (COMMIT, f'MapsService@{COMMIT} deploy/Dockerfile.valhalla'))

    def test_an_image_with_two_platforms_is_pinned_by_its_index(self):
        plan = self.decide(asked=['valhalla'])
        self.assertEqual(self.settle(plan, self.answers(plan)), ['valhalla'])
        self.assertEqual(pins.parse('valhalla', (self.pins/'valhalla.env').read_text())['digest'], digest('4'))

    def test_pins_are_written_only_when_all_of_them_can_be(self):
        plan, before = self.decide(changed={'app', 'tools', 'valhalla'}), self.contents()
        good = self.answers(plan)
        without = lambda name: {key: value for key, value in good.items() if key != name}
        cases = {'a build is missing': (without('tools--linux-arm64'), "not built: \\['tools--linux-arm64'\\]"),
                 'a platform is missing': (without('valhalla--linux-amd64'), "not built: \\['valhalla--linux-amd64'\\]"),
                 'the index is missing': (without('valhalla--index'), "not built: \\['valhalla--index'\\]"),
                 'an unplanned build arrived': ({**good, 'caddy--linux-arm64': digest('3')}, "not planned: \\['caddy--linux-arm64'\\]"),
                 'the last one is malformed': ({**good, 'valhalla--index': 'sha256:'}, 'valhalla: digest')}
        for label, (received, message) in cases.items():
            with self.subTest(label), self.assertRaisesRegex(publish_plan.PlanError, message):
                self.settle(plan, received)
            self.assertEqual(self.contents(), before)

    def test_any_pin_that_moved_since_the_plan_stops(self):
        plan = self.decide(changed={'app'})
        for name in ('caddy', 'app'):  # one that is kept, and the one that was built
            with self.subTest(name):
                (self.pins/f'{name}.env').write_text(pin_text(name, inputs='8'*64))
                before = self.contents()
                with self.assertRaisesRegex(publish_plan.PlanError, f'{name}: its pin changed'):
                    self.settle(plan, self.answers(plan))
                self.assertEqual(self.contents(), before)
                (self.pins/f'{name}.env').write_text(plan['pins'][name])

    def test_an_incomplete_plan_stops(self):
        plan = self.decide(changed={'app'})
        del plan['pins']['cache']
        with self.assertRaisesRegex(publish_plan.PlanError, 'exactly the published images'):
            self.settle(plan, self.answers(plan))

    def docker(self, platforms=('linux/amd64', 'linux/arm64')):
        """A `docker buildx imagetools` that answers inspect with an index of these platforms and one attestation."""
        calls = []

        def run(command, **options):
            calls.append(command[3:])
            self.assertTrue(options['check'])
            entries = [dict(zip(('os', 'architecture'), p.split('/'))) for p in (*platforms, 'unknown/unknown')]
            return mock.Mock(stdout=json.dumps(dict(digest=digest('5'), manifests=[dict(platform=e) for e in entries])))
        return run, calls

    def test_join_makes_one_index_of_exactly_the_planned_platforms(self):
        plan = self.decide(asked=['valhalla', 'app'])
        parts = {'valhalla--linux-arm64': digest('6'), 'valhalla--linux-amd64': digest('7'), 'app--linux-arm64': digest('3')}
        run, calls = self.docker()
        self.assertEqual(publish_plan.join(plan, parts, run), {'valhalla--index': digest('5')})
        repository = 'hyd.ocir.io/axboggo7hxqm/maps/valhalla'
        self.assertEqual(calls[0], ['create', '--tag', f'{repository}:{COMMIT}', f"{repository}@{digest('6')}",
                                    f"{repository}@{digest('7')}"])
        self.assertIn(f"{repository}@{digest('5')}", calls[-1])  # the platforms are read from the digest that is pinned
        with self.assertRaisesRegex(publish_plan.PlanError, 'the index holds'):
            publish_plan.join(plan, parts, self.docker(['linux/arm64'])[0])
        run, calls = self.docker()
        with self.assertRaisesRegex(publish_plan.PlanError, 'no build for'):
            publish_plan.join(plan, {'valhalla--linux-arm64': digest('6')}, run)
        self.assertEqual(calls, [])

    def test_go_binaries_are_built_as_configured_and_checked(self):
        settings = CONFIG['go']
        for problem in (0, 1):
            with self.subTest(problem=problem), mock.patch.object(publish_plan.subprocess, 'run') as run, \
                    mock.patch.object(publish_plan.build_provenance, 'main', return_value=problem) as check:
                if problem:
                    with self.assertRaisesRegex(publish_plan.PlanError, 'app: a binary is not a clean build'):
                        publish_plan.go_build('app', COMMIT)
                    continue
                publish_plan.go_build('app', COMMIT)
                commands = CONFIG['images']['app']['go']['commands']
                self.assertEqual([call.args[0] for call in run.call_args_list],
                                 [['go', 'build', *settings['flags'], '-o', f'out/app/{c}', f'./cmd/{c}'] for c in commands])
                for call in run.call_args_list:
                    self.assertEqual({key: call.kwargs['env'][key] for key in settings['env']}, settings['env'])
                    self.assertTrue(call.kwargs['check'])
                self.assertEqual(check.call_args.args[0], ['--revision', COMMIT, *(str(ROOT/'out/app'/c) for c in commands)])

    def test_decide_prints_every_reason_and_writes_the_jobs_values(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        plan, out = self.decide(asked=['app']), io.StringIO()
        with mock.patch.object(publish_plan, 'decide', return_value=plan) as decide, contextlib.redirect_stdout(out), \
                mock.patch.dict(os.environ, GITHUB_OUTPUT=str(folder/'output')):
            self.assertEqual(publish_plan.main(['decide', '--commit', COMMIT, '--ask', 'app, tools', '--out', str(folder/'plan.json')]), 0)
        self.assertEqual(decide.call_args.kwargs['asked'], ['app', 'tools'])
        self.assertEqual(json.loads((folder/'plan.json').read_text()), plan)
        self.assertIn('app: build, asked for by hand\n', out.getvalue())
        self.assertEqual(out.getvalue().count(': keep\n'), len(pins.IMAGES)-1)
        written = dict(line.split('=', 1) for line in (folder/'output').read_text().splitlines())
        self.assertEqual(written, publish_plan.outputs(plan))
        self.assertEqual([row['image'] for row in json.loads(written['builds'])], ['app'])
        self.assertEqual(json.loads(publish_plan.outputs(self.decide())['builds']), [])

    def test_a_failure_ends_the_job(self):
        error = io.StringIO()
        for failure in (publish_plan.ocir_cleanup.CleanupError('token_exchange_failed'), subprocess.CalledProcessError(1, 'x')):
            with self.subTest(failure), mock.patch.object(publish_plan, 'decide', side_effect=failure), contextlib.redirect_stderr(error):
                self.assertEqual(publish_plan.main(['decide', '--commit', COMMIT, '--out', 'unused']), 1)
        self.assertIn('FAIL token_exchange_failed', error.getvalue())

    def test_the_registry_check_covers_every_part_of_an_index(self):
        for held, expected in (({'2', '4', '5'}, True), ({'2', '4'}, False), (set(), False)):
            client = mock.Mock()
            client.manifest.side_effect = lambda repo, value, token: (
                dict(children=[digest('4'), digest('5')] if value == digest('2') else []) if value[-1] in held else None)
            with self.subTest(held), mock.patch.object(publish_plan.ocir_cleanup, 'RegistryClient', return_value=client), \
                    mock.patch.object(publish_plan.ocir_cleanup, 'credentials', return_value=('user', 'token')):
                self.assertIs(publish_plan.registry_holds('valhalla', digest('2')), expected)

    def test_an_answer_without_a_digest_stops(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (folder/'app--linux-arm64').write_text(digest('3')+'\n')
        self.assertEqual(publish_plan.read_digests(folder), {'app--linux-arm64': digest('3')})
        (folder/'tools--linux-arm64').write_text('\n')
        with self.assertRaisesRegex(publish_plan.PlanError, 'tools--linux-arm64: the push reported no digest'):
            publish_plan.read_digests(folder)


if __name__ == '__main__':
    unittest.main()
