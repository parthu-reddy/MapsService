"""Read-only audit reuse contracts, separate from APFS mutation safety."""
from pathlib import Path
import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

# Resolved, so paths have no symlinked prefix (macOS /var -> /private/var) on any platform.
REAL_TMP = os.path.realpath(tempfile.gettempdir())
# reclaim_builds checks BSD file flags (st_flags), which exist only on macOS.
BSD_FLAGS = unittest.skipUnless(sys.platform == 'darwin', 'reclaim_builds BSD st_flags contract')

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/maintenance'))
spec = importlib.util.spec_from_file_location('audit_builds', ROOT/'scripts/maintenance/audit_builds.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class AuditReuseSafety(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir=REAL_TMP)
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for name in ('audit_builds.py','reclaim_builds.py','cleanup.py'):
            path = self.root/'scripts/maintenance'/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('# isolated audit fixture\n')
        self.source = self.binary('20261020T000000.000000Z')
        self.target = self.binary('20261020T010000.000000Z')

    def binary(self, stamp):
        path = self.root/'.tools/mapexperience'/stamp/'maps-public'
        path.parent.mkdir(parents=True)
        path.write_bytes(b'independently specified duplicate contents\n'*128)
        path.chmod(0o755)
        os.utime(path, (time.time()-7200,)*2)
        return path

    def record_sharing(self):
        path = self.root/'evidence/maintenance/build-reclaim-runs/20261021T000000.000000Z/files.jsonl'
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({'source':str(self.source.relative_to(self.root)),
                                    'path':str(self.target.relative_to(self.root)),
                                    'sha256':audit.reclaim.sha(self.source)})+'\n')

    def run_audit(self):
        with patch.object(audit,'ROOT',self.root), patch.object(audit,'__file__',str(self.root/'scripts/maintenance/audit_builds.py')), patch.object(sys,'argv',['audit_builds.py']), contextlib.redirect_stdout(io.StringIO()):
            audit.main()
        path=max((self.root/'evidence/maintenance/storage-review').glob('*/report.json'), key=lambda p:p.parent.name)
        return json.loads(path.read_text())

    @BSD_FLAGS
    def test_committed_source_and_target_do_not_repeat_without_new_copy(self):
        fresh=self.run_audit()
        self.assertEqual(fresh['duplicate_groups'],1)
        self.assertEqual(fresh['duplicate_logical_bytes'],self.source.stat().st_size)
        self.record_sharing()
        repeated=self.run_audit()
        self.assertEqual(repeated['duplicate_groups'],0)
        self.assertEqual(repeated['duplicate_logical_bytes'],0)
        self.assertTrue(self.source.is_file())
        self.assertTrue(self.target.is_file())

    @BSD_FLAGS
    def test_new_copy_uses_one_known_representative_even_if_source_was_retired(self):
        self.record_sharing()
        new=self.binary('20261022T000000.000000Z')
        report=self.run_audit()
        self.assertEqual(report['duplicate_logical_bytes'],new.stat().st_size)
        paths=report['groups'][0]['paths']
        self.assertEqual(len(paths),2)
        self.assertIn(str(new.relative_to(self.root)),paths)
        self.source.unlink()
        after=self.run_audit()
        self.assertEqual(after['duplicate_logical_bytes'],new.stat().st_size)
        self.assertEqual(set(after['groups'][0]['paths']),{str(self.target.relative_to(self.root)),str(new.relative_to(self.root))})


if __name__ == '__main__':
    unittest.main()
