import hashlib,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/basemap'))
sys.path.insert(0,str(ROOT/'scripts/compatibility'))
from archive_run import resolve
import matrix

def build(root,stamp,status='passed'):
    run=root/'evidence/P06/archive-runs'/stamp/'build-a';(run/'archive').mkdir(parents=True)
    (run/'archive/basemap.mbtiles').write_bytes(stamp.encode())
    digest=hashlib.sha256((root/'input').read_bytes()).hexdigest()
    (run/'report.json').write_text(json.dumps(dict(status=status,archive=dict(sha256=hashlib.sha256(stamp.encode()).hexdigest()),inputs_sha256={'input':digest})))
    return run/'report.json'

class ArchiveRun(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.root=Path(d.name).resolve();(self.root/'input').write_text('one')
    def test_newest_current_build_wins_and_stale_or_failed_ones_are_passed_over(self):
        old=build(self.root,'20260101');build(self.root,'20260102','failed');newest=build(self.root,'20260103')
        self.assertEqual(resolve(root=self.root),newest)
        (newest.parent/'archive/basemap.mbtiles').write_bytes(b'changed')
        self.assertEqual(resolve(root=self.root),old)
        (self.root/'input').write_text('two')
        with self.assertRaisesRegex(ValueError,'no current W01 archive'):resolve(root=self.root)
    def test_a_named_stale_build_is_refused_not_replaced(self):
        named=build(self.root,'20260101');build(self.root,'20260102')
        (named.parent/'archive/basemap.mbtiles').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'stale W01 archive'):resolve(named,root=self.root)
    def test_matrix_hands_the_named_archive_to_every_probe(self):
        self.assertEqual(matrix.child_argv('/maps-service/',Path('/x/report.json'))[-4:],['--base','/maps-service/','--archive-report','/x/report.json'])

if __name__=='__main__':unittest.main()
