"""deploy/nominatim-serve.sh reads the search files into memory at start, so that a visitor's search does not wait for the disk,
and says how far that is, so that a deploy can wait for it."""
import json
import re
import shutil
import socket
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = (ROOT/'deploy/nominatim-serve.sh').read_text()


class WarmSearchFiles(unittest.TestCase):
    def warm(self, missing=None, refused=0, limit=300):
        """Run the script's own warm function on files of known size; psql names the file after the relation. The release
        service refuses the first `refused` connections; self.states is what a deploy could read at each of them."""
        function = re.search(r'^warm\(\) \{.*?^\}', SCRIPT, re.M | re.S).group(0)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'psql').write_text('#!/bin/bash\nname=${@: -1}; name=${name#*\\(\\\'}; echo "base/${name%%\\\'*}"\n')
            (root/'psql').chmod(0o755)
            (root/'base').mkdir()
            for name in re.search(r'for relation in (.*?); do', function, re.S).group(1).replace('\\', '').split():
                if name != missing:
                    (root/'base'/name).write_bytes(b'x' * 10)
            # PostgreSQL keeps a large table in 1 GB files: name, name.1, name.2; the free space map is not needed.
            for name, size in (('placex.1', 100), ('placex.2', 1000), ('placex_fsm', 5)):
                (root/'base'/name).write_bytes(b'x' * size)
            log = re.search(r'^log\(\).*$', SCRIPT, re.M).group(0)
            release = f'release_serves() {{ cat {root}/state >> {root}/states; [ "$(wc -l < {root}/states)" -gt {refused} ]; }}\nsleep() {{ :; }}'
            done = subprocess.run(['bash', '-c', f'set -euo pipefail\npg={root}\n{log}\nsearch_files={root}/state\nrelease_wait={limit}\n'
                                   f'echo loading > {root}/state\n{release}\n{function}\nwarm'.replace('/data/db', str(root))],
                                  capture_output=True, text=True, timeout=20)
            self.state = (root/'state').read_text().strip()
            self.states = (root/'states').read_text().split() if (root/'states').exists() else []
        self.assertEqual(done.returncode, 0, done.stderr)
        self.events = [json.loads(line) for line in done.stdout.splitlines()]
        return self.events[-1]

    def test_every_file_of_every_relation_is_read(self):
        result = self.warm()
        self.assertEqual((result['stage'], result['event'], result['bytes']), ('warm', 'finished', 11 * 10 + 1100))

    def test_a_search_for_places_near_a_point_finds_its_index_in_memory(self):
        # That search asks idx_placex_geometry first. Left out, the first one after a start took over 3 s and was answered with 504.
        relations = re.search(r'for relation in (.*?); do', SCRIPT, re.S).group(1).replace('\\', '').split()
        self.assertLess(relations.index('idx_placex_geometry'), relations.index('placex'))

    def test_an_unreadable_relation_is_named_and_does_not_stop_the_service(self):
        result = self.warm(missing='search_name')
        self.assertEqual((result['event'], result['relation'], result['error_kind']), ('failed', 'search_name', 'relation_unreadable'))

    def test_the_state_a_deploy_waits_for(self):
        self.warm()
        self.assertEqual(self.state, 'finished')
        self.warm(missing='search_name')
        self.assertEqual(self.state, 'failed')
        # `loading` is there before the service answers, in the folder that every container start empties.
        before = SCRIPT.split('\ngunicorn ')[0]
        self.assertIn('\nsearch_files=/tmp/search-files\n', before)
        self.assertIn('\necho loading > "$search_files"\n', before)
        nominatim = json.loads((ROOT/'deploy/compose.production.json').read_text())['services']['nominatim']
        self.assertTrue(any(mount.startswith('/tmp:') for mount in nominatim['tmpfs']))

    def test_the_release_service_reads_its_files_first(self):
        # Reboot of 25 December 2026: both read from the disk at once, 49 MB/s together. The release service took 328 s instead of 24 s, and
        # directions, PIN codes and searches were away for all of it.
        self.warm(refused=3)
        self.assertEqual(self.states, ['loading', 'waiting', 'waiting', 'waiting'])
        self.assertEqual([(e['stage'], e['event']) for e in self.events], [('release', 'serving'), ('warm', 'finished')])
        self.assertEqual(self.state, 'finished')

    def test_a_release_service_that_serves_is_not_waited_for(self):
        self.warm()  # a deploy that replaces search only: the old release service goes on
        self.assertEqual(self.states, ['loading'])
        self.assertEqual([e['stage'] for e in self.events], ['warm'])

    def test_a_release_service_that_stays_away_does_not_keep_the_files_out(self):
        self.warm(refused=10**6, limit=0)
        self.assertEqual([(e['stage'], e['event'], e.get('error_kind')) for e in self.events],
                         [('release', 'timeout', 'release_not_serving'), ('warm', 'finished', None)])
        self.assertEqual(self.state, 'finished')

    def test_it_asks_the_address_where_the_release_service_listens(self):
        # The release service opens its port only when it has read all its files (nationalrelease.Start, cmd/maps-release).
        function = re.search(r'^release_serves\(\).*$', SCRIPT, re.M).group(0)
        host, port = re.search(r'/dev/tcp/([a-z]+)/([0-9]+)', function).groups()
        services = json.loads((ROOT/'deploy/compose.production.json').read_text())['services']
        self.assertEqual(services['edge']['environment']['MAPS_RELEASE_STATUS_URL'], f'http://{host}:{port}/status')
        self.assertEqual(services[host]['networks'], services['nominatim']['networks'])
        with socket.create_server(('127.0.0.1', 0)) as open_port:
            for number, serves in ((open_port.getsockname()[1], True), (1, False)):
                asked = function.replace(f'/dev/tcp/{host}/{port}', f'/dev/tcp/127.0.0.1/{number}')
                timeout = '' if shutil.which('timeout') else 'timeout() { shift; "$@"; }\n'  # macOS has none
                self.assertEqual(subprocess.run(['bash', '-c', f'{timeout}{asked}\nrelease_serves'], timeout=10).returncode == 0, serves)

    def test_it_runs_beside_the_service_and_its_end_does_not_end_the_service(self):
        after = SCRIPT.split('api_pid=$!')[1]
        self.assertRegex(after, r'(?m)^warm &$')
        self.assertIn('wait -n "$pg_pid" "$api_pid"', after)
        self.assertLess(after.index('\nwarm &\n'), after.index('wait -n'))

    def test_the_memory_limit_holds_what_is_read(self):
        # The files are 11.8 GB (24 December 2026); the kernel counts them against the container's limit.
        services = json.loads((ROOT/'deploy/compose.production.json').read_text())['services']
        self.assertGreaterEqual(int(services['nominatim']['mem_limit'][:-1]), 12 * 1024)


if __name__ == '__main__':
    unittest.main()
