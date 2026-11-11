"""Guard operator setup reuse without disturbing the running local fixture."""
import importlib.util
from pathlib import Path
import tempfile
import sys
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
spec=importlib.util.spec_from_file_location('local_routing_fixture',ROOT/'scripts/dev/local_routing_fixture.py')
fixture=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixture)

class RoutingFixture(unittest.TestCase):
    def test_analysis_selection_only_upgrades_known_owned_configuration(self):
        with tempfile.TemporaryDirectory() as raw:
            root=Path(raw);base={'version':1,'graph_release':'sha256:'+'a'*64}
            fixture.matching_json(root/'directions.json',base)
            updated=fixture.analysis_inputs(root,base)
            self.assertTrue(updated['analyses']);self.assertEqual(len(updated['analysis_dem_sha256']),64)
            before=(root/'analysis-dem.json').read_bytes()
            self.assertEqual(fixture.analysis_inputs(root,base),updated)
            self.assertEqual((root/'analysis-dem.json').read_bytes(),before)
            fixture.json.loads(before)['metadata']['synthetic']
            (root/'directions.json').write_text('{"version":2}')
            with self.assertRaises(ValueError,msg='Custom routing configuration overwritten by analysis setup'):fixture.analysis_inputs(root,base)
            self.assertEqual((root/'directions.json').read_text(),'{"version":2}')

    def test_matching_inputs_are_reused_and_conflicts_never_overwrite(self):
        with tempfile.TemporaryDirectory() as raw:
            path=Path(raw)/'input'
            self.assertTrue(fixture.matching_file(path,b'original',True))
            self.assertFalse(fixture.matching_file(path,b'original',True))
            with self.assertRaisesRegex(ValueError,'differs',msg='Conflicting fixture bytes must refuse overwrite'):
                fixture.matching_file(path,b'other',True)
            self.assertEqual(path.read_bytes(),b'original')
            path.chmod(0o644)
            with self.assertRaises(ValueError):fixture.matching_file(path,b'original',True)
            link=Path(raw)/'link';link.symlink_to(path)
            with self.assertRaises(ValueError):fixture.matching_file(link,b'original')

    def test_fresh_role_credentials_survive_the_next_operator_run(self):
        with tempfile.TemporaryDirectory() as raw:
            path=Path(raw)/'result-base-dsn';calls=[]
            def first(query):
                calls.append(query)
                return '0' if query.startswith('SELECT count') else 'true' if query.startswith('SELECT (') else ''
            with patch.object(fixture,'sql',side_effect=first):value=fixture.credentials('unused','route_results_local','maps_route_results',path)
            before=path.read_bytes()
            with patch.object(fixture,'sql',side_effect=['1','true']):
                try:reused=fixture.credentials('unused','route_results_local','maps_route_results',path)
                except ValueError:self.fail('Fresh owned role credential could not be reused')
            self.assertEqual(reused,value);self.assertEqual(path.read_bytes(),before)
            self.assertEqual(sum('CREATE ROLE' in query for query in calls),1)
            self.assertFalse(any('ALTER ROLE' in query or 'DROP ' in query for query in calls))

    def test_existing_roles_require_matching_credentials_and_exact_capability(self):
        with tempfile.TemporaryDirectory() as raw:
            path=Path(raw)/'dsn'
            with patch.object(fixture,'sql',return_value='1'):
                with self.assertRaisesRegex(ValueError,'refusing rotation'):fixture.credentials('unused','route_results_local','maps_route_results',path)
            text='postgres://route_results_local:'+('a'*64)+'@database:5432/maps?sslmode=verify-full&sslrootcert=/run/maps/routing/database-ca.pem'
            path.write_text(text);path.chmod(0o600)
            calls=[]
            def sql(query):
                calls.append(query);return '1' if query.startswith('SELECT count') else 'true'
            with patch.object(fixture,'sql',side_effect=sql):self.assertEqual(fixture.credentials('unused','route_results_local','maps_route_results',path),text)
            self.assertFalse(any('CREATE ROLE' in query or 'ALTER ROLE' in query for query in calls))
            with patch.object(fixture,'sql',side_effect=['1','false']):
                with self.assertRaisesRegex(ValueError,'capability'):fixture.credentials('unused','route_results_local','maps_route_results',path)
            path.write_text(text+'&options=unsafe')
            with patch.object(fixture,'sql',return_value='1'):
                with self.assertRaisesRegex(ValueError,'transport'):fixture.credentials('unused','route_results_local','maps_route_results',path)

if __name__=='__main__':unittest.main()
