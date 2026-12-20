"""publish-images runs only for a commit with a successful foundation-checks run, judged by each run's own conclusion."""
import json
import os
import re
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STEP = 'Publish only main, and only a commit whose foundation checks passed'


def gate_script():
    text = (ROOT/'.github/workflows/publish-images.yml').read_text()
    block = text.split(f'- name: {STEP}', 1)[1].split('run: |\n', 1)[1].split('      - id: java', 1)[0]
    return textwrap.dedent(block)


def run_gate(conclusions, ref='refs/heads/main'):
    """Run the step with a `gh` whose status filter lags, as GitHub's did on 20 December 2026: it lists nothing."""
    with tempfile.TemporaryDirectory() as folder:
        runs = [dict(conclusion=c) for c in conclusions]
        Path(folder, 'all.json').write_text(json.dumps(dict(total_count=len(runs), workflow_runs=runs)))
        Path(folder, 'filtered.json').write_text(json.dumps(dict(total_count=0, workflow_runs=[])))
        stub = Path(folder, 'gh')
        stub.write_text(f'#!/bin/sh\ncase "$2" in *status=*) f=filtered ;; *) f=all ;; esac\nexec jq -r "$4" "{folder}/$f.json"\n')
        stub.chmod(0o755)
        env = dict(os.environ, PATH=f'{folder}:{os.environ["PATH"]}', GITHUB_REF=ref, GITHUB_SHA='a'*40, GITHUB_REPOSITORY='o/r')
        return subprocess.run(['bash', '-e', '-c', gate_script()], env=env, capture_output=True, text=True).returncode


class PublishGate(unittest.TestCase):
    def test_a_passed_commit_publishes_although_the_status_filter_lags(self):
        self.assertEqual(run_gate(['failure', 'success']), 0)

    def test_without_a_successful_run_nothing_is_published(self):
        for conclusions in ([], ['failure'], ['cancelled', None]):
            with self.subTest(conclusions):
                self.assertEqual(run_gate(conclusions), 1)

    def test_only_main_publishes(self):
        self.assertEqual(run_gate(['success'], ref='refs/heads/other'), 1)


if __name__ == '__main__':
    unittest.main()
