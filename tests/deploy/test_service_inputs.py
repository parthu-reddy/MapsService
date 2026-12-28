"""The restart rule (scripts/deploy/service_inputs.py): the real rollout script gives a new container to exactly the
services whose image, definition, mounted files, secrets or followed containers changed. See rollout_sandbox.py."""
import concurrent.futures
import contextlib
import io
import json
import os
import queue
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rollout_sandbox as sandboxes  # noqa: E402
from rollout_sandbox import ROOT, secret, stack  # noqa: E402
import service_inputs  # noqa: E402

ALL = stack.expected_services()
BASEMAP = stack.basemap_dir(stack.load_config()).removeprefix('/opt/maps/')
INIT = {'secrets-init'}
FRONT = {'gateway', 'proxy'}
MARTIN = {'martin', 'public'} | FRONT
RELEASE = {'release', 'edge'} | FRONT
NOMINATIM = {'nominatim'} | RELEASE
VALHALLA = {'valhalla'} | RELEASE
DATABASE = {'database', 'edge'} | MARTIN
APPLICATION = {'edge', 'spatial', 'routing'} | FRONT
# Every read-only source of the compose files: the file that is changed in it, and the services that must restart. A
# service follows what it names in depends_on or a URL, so each set ends at the proxy.
SOURCES = {
    'repo/deploy/install-secrets.sh': ('repo/deploy/install-secrets.sh', INIT),
    'runtime/private': ('runtime/private/unused', INIT),
    'runtime/Caddyfile': ('runtime/Caddyfile', {'proxy'}),
    'runtime/web': ('runtime/web/assets/app.js', set()),  # read live
    'runtime/private/origin.crt': ('runtime/private/origin.crt', INIT | {'proxy'}),
    'runtime/private/origin.key': ('runtime/private/origin.key', INIT | {'proxy'}),
    'volume:gateway_secrets': ('runtime/private/gateway-client.p12', INIT | FRONT),
    'volume:edge_secrets': ('runtime/private/java-adapter.json', INIT | {'edge'} | FRONT),
    'volume:database_tls': ('runtime/private/database-server.pem', INIT | DATABASE),
    'volume:martin_secrets': ('runtime/private/database-ca.pem', INIT | {'edge'} | MARTIN),  # the edge reads this CA too
    'secret:database_password': ('runtime/private/database_password', INIT | DATABASE),
    'runtime/public-maps': ('runtime/public-maps/public.json', {'public'} | FRONT),
    'runtime/map-assets': ('runtime/map-assets/assets.json', {'assets'} | FRONT),
    'runtime/release': ('runtime/release/config.json', RELEASE),
    'repo/deploy/publicmaps/martin.national.yaml': ('repo/deploy/publicmaps/martin.national.yaml', MARTIN),
    'repo/deploy/nominatim-serve.sh': ('repo/deploy/nominatim-serve.sh', NOMINATIM),
    BASEMAP: (f'{BASEMAP}/basemap.mbtiles', MARTIN),
    'data/national': ('data/national/places.bin', RELEASE),
    'data/national/routing/graph': ('data/national/routing/graph/tile', VALHALLA),
    'data/national/routing/valhalla-serving.json': ('data/national/routing/valhalla-serving.json', VALHALLA),
    'data/search/manifest.json': ('data/search/manifest.json', NOMINATIM | {'release'}),
}
NATIONAL_LIST = ('data/national.sha256', VALHALLA)  # not mounted: the sealed list of the national data
# The rollout refuses a server without these, so their removal is read from `state`: the readers themselves.
REQUIRED = {BASEMAP: {'martin'}, 'data/national.sha256': {'valhalla', 'release'},
            'data/search/manifest.json': {'nominatim', 'release'}, 'secret:database_password': INIT | {'database'}}
# What a service may write is its state and never restarts it: a new one has to be decided here.
WRITABLE = {('database', '/var/lib/postgresql'), ('proxy', '/data'), ('edge', '/run/maps-journal'), ('nominatim', '/data/db'),
            *(('secrets-init', target) for target in ('/edge', '/gateway', '/database', '/martin', '/journal'))}


def replace_file(path):
    """The same bytes, mode and times in a new file, moved over the old one as place() and the certificate install do."""
    shutil.copy2(path, f'{path}.new')
    os.replace(f'{path}.new', path)


def change(path):
    """In place, so that only the content and size say it."""
    if path.name == 'database_password':
        path.write_text(secret(path.name, 1) + '\n')
    else:
        with open(path, 'a') as file:
            file.write('# changed\n')


def stale(box):
    return {name for name, row in json.loads(box.service_inputs('state')).items() if not row['current']}


def source_steps(box, source, relative, expected):
    """[(step, expected, got)] for one source, on a box that is already rolled out."""
    path, found = box.maps/relative, []

    def step(label, wanted):
        done, recreated = box.rollout()
        assert done.returncode == 0, (source, label, done.stderr)
        found.append((label, wanted, recreated))
    # A new file is a new input only for who mounts the file itself: secrets-init, which mounts the private folder, and
    # for a compose secret its reader. A secret volume holds the same bytes as before, and the national list is not
    # mounted at all, so only its content counts.
    same = {'volume': INIT, 'secret': INIT | DATABASE}.get(source.split(':')[0],
                                                           set() if source == 'data/national.sha256' else expected)
    change(path)
    step('content changed', expected)
    replace_file(path)
    step('same bytes, new file', same)
    if source == 'runtime/web':
        folder = box.maps/source
        shutil.copytree(folder, f'{folder}.new')
        shutil.rmtree(folder)
        os.rename(f'{folder}.new', folder)
        step('the folder itself replaced', {'proxy'})
        shutil.rmtree(folder)
        step('the folder removed', {'proxy'})
    elif source.startswith('volume:'):
        pass  # secrets-init refuses a missing file: test_a_failing_secrets_install and test_an_optional_pair_removed
    elif source in REQUIRED:
        path.unlink()
        found.append(('removed', REQUIRED[source], stale(box)))
    else:
        path.unlink()
        step('removed', expected)
    return found


class Rolled(unittest.TestCase):
    def box(self, rolled=True):
        box = sandboxes.Sandbox()
        self.addCleanup(box.close)
        if rolled:
            self.run_box(box, ALL)
        return box

    def run_box(self, box, expected, failed=None):
        done, recreated = box.rollout()
        if failed is None:
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(done.stdout.splitlines()[-1], f'recreated={" ".join(sorted(recreated))}')
        else:
            self.assertEqual(done.returncode, failed, done.stderr)
        self.assertEqual(recreated, expected)
        return done


class Rollout(Rolled):
    def test_the_first_rollout_starts_everything_and_the_second_nothing_but_still_migrates(self):
        box = self.box(rolled=False)
        box.own_python = True  # service_inputs.py as a process of its own, as on the server
        for name in ALL:  # as the servers' containers are before the first rollout with labels
            box.create(name, 'no label yet', {})
        self.run_box(box, ALL)
        self.run_box(box, set())
        self.assertEqual([event[1] for event in box.events if event[0] == 'database'], ['bootstrap', 'migrate'])
        self.assertEqual((box.runtime/'tools/applied').read_text(), sandboxes.TOOLS_IMAGE + '\n')

    def test_the_database_martin_and_then_each_service_after_the_ones_it_follows(self):
        box = self.box()
        follows = dict(proxy={'gateway'}, gateway={'edge', 'spatial', 'public', 'assets', 'release'},
                       edge={'database', 'routing', 'release'}, public={'martin'}, martin={'database'},
                       release={'valhalla', 'nominatim'})
        self.run_box(box, set())  # a later rollout starts them in the same order
        starts = box.events
        self.assertEqual(starts[:5], [('up', ('secrets-init',)), ('up', ('database',)), ('database', 'bootstrap'),
                                      ('database', 'migrate'), ('up', ('martin',))])
        ready, waves = {'secrets-init', 'database', 'martin'}, [names for what, names in starts[5:] if what == 'up']
        for names in waves:
            for name in names:
                self.assertLessEqual(follows.get(name, set()), ready, name)
            ready |= set(names)
        self.assertEqual(sorted(name for names in waves for name in names), sorted(ALL - {'secrets-init', 'database', 'martin'}))

    def test_what_follows_search_restarts_only_when_its_files_are_loaded(self):
        # 24 Dec 2026: the new gateway stood still for 61 s, until search had read its 11.8 GB, and the map was away meanwhile.
        # The old release service, edge, gateway and proxy now go on serving until the load is over.
        for states in (['loading', 'loading', 'finished'], ['loading', 'failed'], ['loading', 'absent', 'loading', 'finished']):
            with self.subTest(states):
                box = self.box()
                box.search = list(states)
                self.run_box(box, set())
                names = [names for what, names in box.events if what == 'up']
                after = next(i for i, wave in enumerate(names) if 'nominatim' in wave) + 1
                waited = [i for i, event in enumerate(box.events) if event[0] == 'search']
                self.assertEqual([box.events[i][1] for i in waited], states)
                self.assertEqual(waited, list(range(waited[0], waited[-1] + 1)))
                self.assertIn('nominatim', box.events[waited[0] - 1][1])
                self.assertEqual(box.events[waited[-1] + 1], ('up', names[after]))
                self.assertIn('release', names[after])

    def test_a_search_that_waits_for_the_release_service_does_not_hold_up_the_start(self):
        # Search loads its files after the release service serves. With no release service running, the start must go on to it:
        # each would wait for the other. Nothing of the map serves then, so there is nothing to keep serving.
        box = self.box()
        box.search = ['loading', 'waiting']
        self.run_box(box, set())
        last = max(i for i, event in enumerate(box.events) if event[0] == 'search')
        self.assertEqual([event[1] for event in box.events if event[0] == 'search'], ['loading', 'waiting'])
        self.assertIn('release', [name for what, names in box.events[last:] if what == 'up' for name in names])

    def test_a_wait_for_search_that_runs_out_does_not_stop_the_start(self):
        for state in ('loading', 'absent'):  # it reads too long, or it died and stays away
            with self.subTest(state), mock.patch.object(sandboxes.stack, 'SEARCH_WAIT', 1):
                box = self.box()
                box.search = [state]
                self.run_box(box, set())
                last = max(i for i, event in enumerate(box.events) if event[0] == 'search')
                self.assertIn('proxy', [name for what, names in box.events[last:] if what == 'up' for name in names])

    def test_each_mounted_source_restarts_exactly_its_readers_and_their_followers(self):
        box = self.box(rolled=False)
        resolved, mounted = box.resolved(), set()
        for name, spec in resolved['services'].items():
            for mount in spec.get('volumes') or []:
                if mount.get('read_only'):
                    source = mount['source']
                    mounted.add(f'volume:{source}' if mount['type'] == 'volume' else os.path.relpath(source, box.maps))
            mounted.update(f'secret:{item["source"]}' for item in spec.get('secrets') or [])
        self.assertEqual(mounted, set(SOURCES))  # a new mount needs its row
        cases = queue.Queue()
        for source, row in [*SOURCES.items(), ('data/national.sha256', NATIONAL_LIST)]:
            cases.put((source, *row))
        results = {}

        def worker():
            own = sandboxes.Sandbox()
            try:
                done, _ = own.rollout()
                assert done.returncode == 0, done.stderr
                while True:
                    try:
                        source, relative, expected = cases.get_nowait()
                    except queue.Empty:
                        return
                    results[source] = source_steps(own, source, relative, expected)
                    if source in REQUIRED:  # put it back for the next case
                        shutil.rmtree(own.maps)
                        own.files()
                        done, _ = own.rollout()
                        assert done.returncode == 0, done.stderr
            finally:
                own.close()
        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            for job in [pool.submit(worker) for _ in range(8)]:
                job.result()
        self.assertEqual(set(results), {*SOURCES, 'data/national.sha256'})
        for source, steps in results.items():
            for step, expected, recreated in steps:
                with self.subTest(source=source, step=step):
                    self.assertEqual(recreated, expected)

    def test_an_optional_pair_removed_from_a_secret_volume_restarts_its_reader(self):
        box = self.box()
        for name in ('areas-config.json', 'areas-dsn'):
            (box.private/name).unlink()
        self.run_box(box, INIT | {'edge'} | FRONT)

    def test_large_data_is_known_by_size_and_time_and_the_sealed_manifest_by_content(self):
        box = self.box()
        for relative, expected in ((f'{BASEMAP}/basemap.mbtiles', set()), ('data/national/routing/graph/tile', set()),
                                   ('data/search/manifest.json', NOMINATIM | {'release'})):
            path = box.maps/relative
            before = path.stat()
            path.write_text(path.read_text().swapcase())
            os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
            with self.subTest(relative):
                self.run_box(box, expected)

    def test_an_application_image_restarts_its_services_and_their_followers_only(self):
        box = self.box()
        env = box.runtime/'compose.env'
        env.write_text(env.read_text().replace('ref-maps_app_image', 'ref-new-application'))
        self.run_box(box, APPLICATION)

    def test_a_rollout_that_stopped_half_way_is_finished_by_the_next(self):
        box = self.box()
        env = box.runtime/'compose.env'
        env.write_text(env.read_text().replace('ref-maps_app_image', 'ref-new-application'))
        box.fail = 'gateway'
        done = self.run_box(box, APPLICATION - FRONT, failed=1)
        self.assertNotIn('recreated=', done.stdout)
        self.assertNotIn(('up', ('proxy',)), box.events)  # nothing after the wave that failed
        box.fail = None
        self.run_box(box, FRONT)
        self.run_box(box, set())

    def test_containers_changed_by_hand_are_found(self):
        box = self.box()
        labels = dict(box.containers['martin']['Config']['Labels'])
        box.create('martin', labels['com.docker.compose.config-hash'], labels)  # same definition and label, new ID
        self.run_box(box, MARTIN - {'martin'})
        box.create('martin', 'made by hand', {})  # no label
        self.run_box(box, MARTIN)
        del box.containers['assets']['Config']['Labels']['maps.inputs']
        box.containers['assets']['Config']['Labels']['com.docker.compose.config-hash'] = 'without the label'
        self.run_box(box, {'assets'} | FRONT)
        box.containers['spatial']['Config']['Labels']['com.docker.compose.config-hash'] = 'of the old image'
        self.run_box(box, {'spatial'} | FRONT)
        del box.containers['valhalla']
        self.run_box(box, VALHALLA)

    def test_a_service_is_current_only_when_each_of_its_containers_is(self):
        box = self.box()
        second = box.create('a second proxy', '', {})  # nothing follows the proxy
        second['Config']['Labels'] = dict(box.containers['proxy']['Config']['Labels'])
        self.assertEqual(stale(box), set())
        for name in ('proxy', 'a second proxy'):
            labels, key = box.containers[name]['Config']['Labels'], 'com.docker.compose.config-hash'
            with self.subTest(old=name):
                held, labels[key] = labels[key], 'of the old image'
                self.assertEqual(stale(box), {'proxy'})
                labels[key] = held

    def test_a_stopped_container_is_started_and_not_replaced(self):
        box = self.box()
        box.containers['valhalla']['State']['Running'] = False
        self.run_box(box, set())
        self.assertTrue(box.containers['valhalla']['State']['Running'])

    def test_a_service_added_to_the_compose_files_is_the_only_one_started(self):
        box = self.box()
        path = box.maps/'repo/deploy/compose.production.json'
        data = json.loads(path.read_text())
        data['services']['extra'] = dict(image='extra', depends_on=dict(database=dict(condition='service_healthy')))
        path.write_text(json.dumps(data))
        self.run_box(box, {'extra'})

    def test_a_failing_secrets_install_stops_before_any_service(self):
        box = self.box()
        (box.private/'java-adapter.json').unlink()
        done = self.run_box(box, INIT, failed=7)  # only the installer itself, whose own mount changed
        self.assertIn('secrets_install_failed:1', done.stderr)
        self.assertEqual(box.events, [('up', ('secrets-init',))])

    def test_only_images_the_server_lacks_are_asked_of_the_registry(self):
        box = self.box()  # the registry has deleted them all: on 23 December a rollback stopped here
        self.assertEqual(box.pulled, [])
        box.on_server = False
        self.run_box(box, set(), failed=1)
        box.in_registry, box.pulled = True, []
        self.run_box(box, set())
        self.assertEqual(box.pulled, ['services', 'tools'])

    def test_a_failing_migration_leaves_no_applied_mark(self):
        box = self.box()
        box.fail = 'migrate'
        self.run_box(box, set(), failed=1)
        self.assertFalse((box.runtime/'tools/applied').exists())  # neither this run's nor the last one's

    def test_no_label_holds_a_value_of_the_environment(self):
        box = self.box()
        values = [line.split('=', 1)[1] for name in (box.runtime/'compose.env', box.private/'secrets.env')
                  for line in name.read_text().splitlines()]
        written = (box.runtime/'compose.inputs.json').read_text()
        labels = ''.join(c['Config']['Labels'].get('maps.inputs', '') for c in box.containers.values())
        for value in [*values, *(secret(name) for name in ('database_password', 'relay_password', 'martin_password'))]:
            if len(value) > 8 and not value.startswith('/'):
                self.assertNotIn(value, written)
                self.assertNotIn(value, labels)
        self.assertIn('definition', labels)


class Rules(unittest.TestCase):
    def test_the_writable_mounts_are_exactly_the_state_of_the_stack(self):
        box = sandboxes.Sandbox()
        self.addCleanup(box.close)
        found = {(name, mount['target']) for name, spec in box.resolved()['services'].items()
                 for mount in spec.get('volumes') or [] if not mount.get('read_only')}
        self.assertEqual(found, WRITABLE)

    def test_what_is_read_live_is_the_folder_caddy_serves(self):
        caddyfile = (ROOT/'deploy/Caddyfile.cloudflare').read_text()
        self.assertIn('file_server', caddyfile)
        roots = {line.split()[-1] for line in caddyfile.splitlines() if line.strip().startswith('root ')}
        self.assertEqual(service_inputs.READ_LIVE, {('proxy', folder) for folder in roots})

    def scratch(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name)/'file'
        path.write_text('first')
        return path

    def rewrite(self, path, text):
        """In place, with its times put back."""
        before = path.stat()
        path.write_text(text)
        os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))

    def test_content_counts_and_under_the_data_folder_size_and_time_do(self):
        path = self.scratch()
        first = service_inputs.source_digest(str(path))
        self.rewrite(path, 'other')
        self.assertNotEqual(service_inputs.source_digest(str(path)), first)
        with mock.patch.object(service_inputs, 'DATA', str(path.parent)):
            first = service_inputs.source_digest(str(path))
            self.rewrite(path, 'third')
            self.assertEqual(service_inputs.source_digest(str(path)), first)
            os.utime(path, ns=(0, 0))
            self.assertNotEqual(service_inputs.source_digest(str(path)), first)

    def test_a_new_file_with_the_same_bytes_counts_only_where_the_inode_is_pinned(self):
        path = self.scratch()
        pinned, volume = (service_inputs.source_digest(str(path), pinned=value) for value in (True, False))
        replace_file(path)
        self.assertNotEqual(service_inputs.source_digest(str(path)), pinned)
        self.assertEqual(service_inputs.source_digest(str(path), pinned=False), volume)

    def test_an_unknown_mount_type_is_refused(self):
        found = service_inputs.Stack.__new__(service_inputs.Stack)
        found.services = dict(x=dict(volumes=[dict(type='tmpfs', source='s', target='/t', read_only=True)]))
        with self.assertRaisesRegex(service_inputs.Refused, 'mount_type_unknown:x:tmpfs'):
            found.mounts('x')

    def test_services_that_follow_each_other_are_refused(self):
        with self.assertRaisesRegex(service_inputs.Refused, 'services_follow_each_other:a,b'):
            service_inputs.waves(dict(a=['b'], b=['a'], c=[]), set())

    def test_a_url_in_the_environment_is_followed_like_depends_on(self):
        graph = service_inputs.follows({'a': dict(environment=dict(X='http://b:1/x', Y='postgres://u:p@c/d', Z=None)),
                                        'b': {}, 'c': {}, 'secrets-init': {},
                                        'd': dict(depends_on={'secrets-init': {}, 'b': {}})})
        self.assertEqual((graph['a'], graph['d']), (['b', 'c'], ['b']))

    def test_a_refusal_never_carries_the_output_of_a_command(self):
        command = ['sh', '-c', 'echo VALUE; echo VALUE >&2; exit 3']
        with self.assertRaises(service_inputs.Refused) as caught:
            service_inputs.output(command, 'compose_config')
        self.assertEqual(str(caught.exception), 'compose_config_rc_3')
        shown = io.StringIO()
        with mock.patch.object(service_inputs, 'main', side_effect=caught.exception), contextlib.redirect_stderr(shown):
            code = compile((ROOT/'scripts/deploy/service_inputs.py').read_text().split("if __name__ == '__main__':\n")[1]
                           .replace('\n    ', '\n').strip(), 'service_inputs', 'exec')
            with self.assertRaises(SystemExit):
                exec(code, vars(service_inputs))
        self.assertEqual(shown.getvalue(), 'service_inputs compose_config_rc_3\n')


class Mounted(unittest.TestCase):
    """`mounts`: the files a running container sees, read below a folder that stands in for /proc/<pid>/root."""
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(os.path.realpath(folder.name))
        self.server, self.inside, self.private = self.root/'server', self.root/'proc/7', self.root/'private'
        for path in (self.server/'deploy/a', self.server/'deploy/b', self.private/'java-adapter.json'):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f'deployed {path.name}')
        shutil.copytree(self.server/'deploy', self.inside/'config')
        shutil.copytree(self.private, self.inside/'secrets')
        patched = mock.patch.object(service_inputs, 'PRIVATE', str(self.private))
        patched.start()
        self.addCleanup(patched.stop)
        self.sent = {str(path): service_inputs.file_digest(path) for path in
                     (self.server/'deploy/a', self.server/'deploy/b', self.private/'java-adapter.json')}

    def differing(self, kind, source, target):
        return service_inputs.differing_mount(dict(Type=kind, Source=str(source), Destination=target), 7, self.sent,
                                              root=str(self.root/'proc/{pid}'))

    def test_the_deployed_files_are_current(self):
        self.assertEqual(self.differing('bind', self.server/'deploy', '/config'), [])
        self.assertEqual(self.differing('volume', self.root/'volume', '/secrets'), [])

    def test_a_file_replaced_on_the_server_but_old_inside_is_named(self):
        (self.server/'deploy/a').write_text('newer')
        self.sent[str(self.server/'deploy/a')] = service_inputs.file_digest(self.server/'deploy/a')
        self.assertEqual(self.differing('bind', self.server/'deploy', '/config'), [str(self.server/'deploy/a')])

    def test_a_server_file_that_was_not_sent_as_it_is_is_named(self):
        for path in (self.server/'deploy/a', self.inside/'config/a'):
            path.write_text('changed on the server')
        self.assertEqual(self.differing('bind', self.server/'deploy', '/config'), [str(self.server/'deploy/a')])

    def test_a_missing_sent_file_is_named(self):
        for path in (self.server/'deploy/b', self.inside/'config/b'):
            path.unlink()
        self.assertEqual(self.differing('bind', self.server/'deploy', '/config'), [str(self.server/'deploy/b')])

    def test_the_edges_old_copy_of_the_adapter_is_named(self):  # 1 December: every sign-in refused
        (self.private/'java-adapter.json').write_text('new origin')
        self.sent[str(self.private/'java-adapter.json')] = service_inputs.file_digest(self.private/'java-adapter.json')
        self.assertEqual(self.differing('volume', self.root/'volume', '/secrets'), [str(self.private/'java-adapter.json')])

    def test_an_empty_secret_volume_is_named(self):
        (self.inside/'secrets/java-adapter.json').unlink()
        self.assertEqual(self.differing('volume', self.root/'volume', '/secrets'), ['/secrets'])

    def test_only_running_containers_and_read_only_mounts_are_looked_at(self):
        found = service_inputs.Stack.__new__(service_inputs.Stack)
        mounts = [dict(RW=False, Destination='/one'), dict(RW=True, Destination='/state')]
        containers = dict(up=[dict(State=dict(Running=True, Pid=7), Mounts=mounts)],
                          down=[dict(State=dict(Running=False, Pid=0), Mounts=mounts)])
        with mock.patch.object(found, 'containers', return_value=containers), \
                mock.patch.object(service_inputs, 'differing_mount', side_effect=lambda m, *a: [m['Destination']] * 2):
            self.assertEqual(found.differing({}), dict(up=['/one']))


if __name__ == '__main__':
    unittest.main()
