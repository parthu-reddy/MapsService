"""Every container of the server runs with the least rights it works with. scripts/deploy/database_rights_drill.py starts the two that
need some rights, on the pinned image, with and without each of them."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SERVICES = json.loads((ROOT/'deploy/compose.production.json').read_text())['services']
# Everything else has no capability. `secrets-init` gives each service its own copy of its files: it changes owner (CHOWN) and
# mode (FOWNER), and reads files that belong to the deploy user and nobody else may read (DAC_OVERRIDE; Docker on a Mac does
# not enforce that, so the drill cannot show it there). The database image looks through its volume as root, gives it to
# `postgres` and becomes `postgres` before it serves anything.
CAPABILITIES = {'proxy': ['NET_BIND_SERVICE'], 'secrets-init': ['CHOWN', 'DAC_OVERRIDE', 'FOWNER'],
                'database': ['CHOWN', 'DAC_OVERRIDE', 'SETGID', 'SETUID']}


class ContainerRights(unittest.TestCase):
    def test_every_container_has_exactly_the_rights_it_needs(self):
        for name, service in SERVICES.items():
            with self.subTest(name):
                self.assertEqual(service.get('cap_drop'), ['ALL'])
                self.assertEqual(service.get('cap_add', []), CAPABILITIES.get(name, []))
                self.assertEqual(service.get('security_opt'), ['no-new-privileges:true'])
                self.assertIs(service.get('read_only'), True)
                self.assertFalse({'privileged', 'pid', 'ipc', 'devices', 'userns_mode'} & set(service))
        self.assertLessEqual(set(CAPABILITIES), set(SERVICES))

    def test_the_deploy_copies_nothing_into_a_read_only_container(self):
        """`docker cp` is refused there, also for a folder in memory, so the deploy would stop after the database restarted."""
        copies = re.compile(r"""\$C cp .*|(?:docker|compose)\b['", ]+cp\b.*(?:database|DATABASE).*""")
        self.assertTrue(copies.search("run(*compose, 'cp', tool, 'database:/tmp/x')") and copies.search("call('docker','cp',a,P+'-database-1:'+b)"))
        for path in sorted((ROOT/'scripts').rglob('*.py')):
            self.assertEqual(copies.findall(path.read_text()), [], path)
        self.assertIn("exec -T database sh -c 'umask 077; cat > /tmp/maps-db", (ROOT/'scripts/deploy/stack.py').read_text())

    def test_the_folder_that_programs_run_from_is_only_the_one_of_the_deploy_tool(self):
        found = {(name, mount.split(':')[0]) for name, service in SERVICES.items() for mount in service.get('tmpfs', [])
                 if 'noexec' not in mount.split(':')[1].split(',')}
        self.assertEqual(found, {('database', '/tmp'), ('nominatim', '/tmp'), ('proxy', '/config')})


if __name__ == '__main__':
    unittest.main()
