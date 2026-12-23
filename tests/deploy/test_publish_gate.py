"""publish-images publishes only the commit that was asked for, and only from main. Its checks are a job of the same run."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STEP = 'Publish only the commit that was asked for, from main'
SHA = 'ab12' * 10


def load_workflow():
    out = subprocess.run(['ruby', '-ryaml', '-rjson', '-e', 'puts JSON.dump(YAML.load_file(ARGV[0]))',
                          str(ROOT/'.github/workflows/publish-images.yml')], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


class PublishGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workflow = load_workflow()
        cls.gate = cls.workflow['jobs']['gate']
        cls.step, = [step for step in cls.gate['steps'] if step.get('name') == STEP]

    def run_gate(self, commit, ref='refs/heads/main'):
        """Run the step's own script. A `gh` that records being called stands first on PATH."""
        with tempfile.TemporaryDirectory() as folder:
            stub, called = Path(folder, 'gh'), Path(folder, 'called')
            stub.write_text(f'#!/bin/sh\ntouch "{called}"\n')
            stub.chmod(0o755)
            env = dict(os.environ, PATH=f'{folder}{os.pathsep}{os.environ["PATH"]}', GITHUB_REF=ref, GITHUB_SHA=SHA,
                       COMMIT=commit)
            code = subprocess.run(['bash', '-e', '-c', self.step['run']], env=env, capture_output=True, text=True).returncode
            self.assertFalse(called.exists())
            return code

    def test_the_commit_asked_for_publishes_from_main(self):
        self.assertEqual(self.run_gate(SHA), 0)

    def test_any_other_commit_is_refused(self):
        for commit in ('c' * 40, '', SHA[:12], SHA + 'a', SHA.upper(), ' ' + SHA, '*'):
            with self.subTest(commit=commit):
                self.assertEqual(self.run_gate(commit), 1)

    def test_only_main_publishes(self):
        self.assertEqual(self.run_gate(SHA, ref='refs/heads/other'), 1)

    def test_the_commit_is_required_and_reaches_the_script_only_as_a_variable(self):
        # Ruby reads the key `on` as true.
        asked = self.workflow['true']['workflow_dispatch']['inputs']['commit']
        self.assertEqual((asked['required'], asked['type']), (True, 'string'))
        self.assertEqual(self.step['env'], {'COMMIT': '${{ inputs.commit }}'})
        self.assertNotIn('${{', self.step['run'])
        self.assertEqual({'if', 'continue-on-error'} & set(self.step), set())

    def test_the_gate_needs_no_permission_or_token_of_its_own(self):
        self.assertNotIn('permissions', self.gate)
        self.assertNotIn('github.token', json.dumps(self.gate))
        self.assertEqual(self.workflow['permissions'], {'contents': 'read'})


if __name__ == '__main__':
    unittest.main()
