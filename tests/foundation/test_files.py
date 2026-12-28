import hashlib
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/lib'))
import files  # noqa: E402

TIMES = "import sys; sys.path.insert(0, 'scripts/lib'); import files, time; print(files.stamp(), files.now(), time.strftime('%Y%m%d', time.gmtime()))"


class FilesTests(unittest.TestCase):
    def test_a_file_has_the_hash_of_its_bytes_by_path_or_name(self):
        data = os.urandom(3 << 20)  # longer than one read
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'archive'
            path.write_bytes(data)
            self.assertEqual([files.sha256(path), files.sha256(str(path))], [hashlib.sha256(data).hexdigest()]*2)
            path.write_bytes(b'')
            self.assertEqual(files.sha256(path), hashlib.sha256(b'').hexdigest())

    def test_times_are_utc(self):
        # In a zone 14 hours ahead, local time and UTC never show the same hour.
        done = subprocess.run([sys.executable, '-c', TIMES], cwd=ROOT, env=dict(os.environ, TZ='Pacific/Kiritimati'), capture_output=True, text=True, check=True)
        stamp, now, day = done.stdout.split()
        self.assertRegex(stamp, r'^\d{8}T\d{6}Z$')
        self.assertTrue(now.endswith('+00:00'))
        self.assertEqual(stamp[:11], now[:13].replace('-', ''))
        self.assertLessEqual(stamp[:8], day)

    def test_a_free_port_can_be_taken(self):
        with socket.socket() as listener:
            listener.bind(('127.0.0.1', files.free_port()))

    def test_only_a_process_that_exists_is_alive(self):
        child = subprocess.Popen([sys.executable, '-c', ''])
        child.wait()
        self.assertEqual([files.alive(os.getpid()), files.alive(1), files.alive(child.pid)], [True, True, False])  # 1 is another user's

    def test_facts_keep_only_lines_with_a_key(self):
        self.assertEqual(files.facts('arch=arm64\nnoise\nurl=a=b\nempty=\n'), {'arch': 'arm64', 'url': 'a=b', 'empty': ''})


if __name__ == '__main__':
    unittest.main()
