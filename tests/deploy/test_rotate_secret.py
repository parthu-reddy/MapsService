import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'scripts/deploy'))
import rotate_secret as rs  # noqa: E402

TARGET = dict(maps_vault_ocid='ocid1.vault.oc1..v', maps_compartment_ocid='ocid1.compartment.oc1..c')


class Scripts(unittest.TestCase):
    def test_only_runtime_login_passwords_rotate(self):
        for name in ('maps-database-password', 'maps-relay-aes-key', 'maps-store-password', 'anything'):
            with self.assertRaises(SystemExit):
                rs.script('rotate', name, TARGET)
        self.assertEqual(set(rs.ROTATABLE), {'maps-martin-password', 'maps-relay-password', 'maps-areas-password'})

    def test_scripts_are_valid_shell_and_never_print_the_value(self):
        for kind in ('rotate', 'check'):
            text = rs.script(kind, 'maps-martin-password', TARGET)
            subprocess.run(['bash', '-n'], input=text, text=True, check=True)
            self.assertIn('--auth instance_principal', text)
            for line in text.splitlines():
                if 'echo' in line:
                    self.assertNotIn('$value', line)
                    self.assertNotIn('$current', line.split('echo', 1)[1].split('&&')[0].split('||')[-1])
        rotate = rs.script('rotate', 'maps-martin-password', TARGET)
        self.assertIn('openssl rand -hex 32', rotate)          # 64 hex: what vault_secrets.sh hex64 accepts
        self.assertIn('--secret-content-stage CURRENT', rotate)
        update = next(line for line in rotate.splitlines() if 'update-base64' in line)
        self.assertTrue(update.endswith('>/dev/null'), update)
        self.assertIn('/opt/maps/runtime/private/martin_password', rs.script('check', 'maps-martin-password', TARGET))

    def test_missing_vault_identifiers_are_refused(self):
        with self.assertRaises(SystemExit):
            rs.script('rotate', 'maps-martin-password', dict(maps_vault_ocid='x'))


class Verdicts(unittest.TestCase):
    def test_rotate_needs_a_newer_version(self):
        self.assertTrue(rs.verdict('rotate', rs.parse('version_before 1\nversion_after 2\n')))
        self.assertFalse(rs.verdict('rotate', rs.parse('version_before 2\nversion_after 2\n')))
        self.assertFalse(rs.verdict('rotate', rs.parse('version_before 1\n')))
        self.assertFalse(rs.verdict('rotate', rs.parse('failed: secret_missing\n')))

    def test_check_needs_the_runtime_copy_to_match(self):
        self.assertTrue(rs.verdict('check', rs.parse('version_current 2\nruntime_matches_vault yes\n')))
        self.assertFalse(rs.verdict('check', rs.parse('version_current 2\nruntime_matches_vault no\n')))
        self.assertFalse(rs.verdict('check', rs.parse('version_current 2\n')))


if __name__ == '__main__':
    unittest.main()
