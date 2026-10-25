"""Image cleanup ownership/reference boundaries, separate from filesystem/volume cleanup."""
from pathlib import Path
import datetime as dt
import importlib.util
import sys
import unittest
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts/maintenance'))
spec=importlib.util.spec_from_file_location('cleanup_images',ROOT/'scripts/maintenance/cleanup_images.py');cleanup=importlib.util.module_from_spec(spec);spec.loader.exec_module(cleanup)
NOW=dt.datetime(2026,10,24,5,tzinfo=dt.timezone.utc)
def image(identity,repo='mapsservice-foundation',created='2026-10-22T00:00:00Z'):
 return dict(id=identity,tags=[repo+':'+identity*24],digests=[repo+'@sha256:'+identity*64],created=created,bytes=100)
class ImageCleanupSafety(unittest.TestCase):
 def test_old_build_only_keeps_newest_and_any_container_or_protected_reference(self):
  old,new=image('a'),image('b',created='2026-10-23T00:00:00Z')
  self.assertEqual(cleanup.candidates([old,new],set(),set(),NOW),[old])
  for used,protected in [({'a'},set()),(set(),{'a'}),(set(),{old['tags'][0]})]:self.assertEqual(cleanup.candidates([old,new],used,protected,NOW),[])
 def test_pinned_unknown_shared_and_unhashed_images_are_preserved(self):
  old,new=image('a'),image('b',created='2026-10-23T00:00:00Z')
  for changed in [dict(tags=['postgis/postgis:18-3.6']),dict(tags=['another-project:'+('a'*24)]),dict(tags=['mapsservice-foundation:current']),dict(tags=[]),dict(tags=[*old['tags'],'other-project:shared']),dict(digests=['other-project@sha256:'+('a'*64)])]:
   with self.subTest(changed=changed):self.assertEqual(cleanup.candidates([{**old,**changed},new],set(),set(),NOW),[])
 def test_recent_build_kept_and_operator_repository_has_its_own_newest(self):
  old,new=image('a','mapsservice-dev-db'),image('b','mapsservice-dev-db',created='2026-10-23T00:00:00Z');recent=image('c',created='2026-10-24T04:30:00Z')
  newer=image('d',created='2026-10-24T04:45:00Z')
  self.assertEqual(cleanup.candidates([old,new,recent,newer],set(),set(),NOW),[old])
  boundary={**recent,'created':'2026-10-24T04:00:00Z'}
  self.assertEqual(cleanup.candidates([old,new,boundary,newer],set(),set(),NOW),[old,boundary])
if __name__=='__main__':unittest.main()
