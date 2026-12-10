"""Local fixture lifecycle keeps enabled features in the same Compose project."""
import importlib.util
from pathlib import Path
import tempfile
import contextlib
import io
import unittest
import json
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('local_stack', ROOT/'scripts/dev/local_identity_stack.py')
stack = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stack)


class LocalFeatureComposition(unittest.TestCase):
    def test_analysis_workers_are_explicit_isolated_and_retained(self):
        with tempfile.TemporaryDirectory() as raw, patch.object(stack,'RUNTIME',Path(raw)):
            env=Path(raw)/'compose.env';overlay=ROOT/'deploy/compose.local-analyses.json'
            self.assertNotIn(overlay,stack.compose_command())
            env.write_text('MAPS_LOCAL_ANALYSES=synthetic-v1\n')
            with self.assertRaises(ValueError):stack.compose_command()
            env.write_text('MAPS_SYNTHETIC_ROUTING_RELEASE=sha256:'+'a'*64+'\nMAPS_LOCAL_ANALYSES=synthetic-v1\n')
            self.assertIn(overlay,stack.compose_command(),'Enabled analysis workers lost from normal lifecycle')
            config=json.loads(overlay.read_text())
            self.assertTrue(config['networks']['analyses']['internal'])
            for name in ['matrix','isochrones','match','optimise']:
                worker=config['services']['analysis-'+name]
                self.assertNotIn('ports',worker,'Native worker exposed on host')
                self.assertEqual(worker['networks'],['analyses'],'Native worker shares application/data network')
                self.assertEqual(worker['mem_limit'],'256m');self.assertEqual(worker['cpus'],1)
                self.assertEqual(len(worker['volumes']),1,'Native worker received credentials')
                self.assertTrue(worker['volumes'][0].endswith(':/data:ro'),'Native graph is writable')
                self.assertIn('--native-transport',worker['entrypoint'])

    def test_features_survive_normal_operations_only_with_an_exact_pin(self):
        for feature in ['postal','discovery','routing']:
            with self.subTest(feature=feature), tempfile.TemporaryDirectory() as raw, patch.object(stack,'RUNTIME',Path(raw)):
                env=Path(raw)/'compose.env';file=ROOT/('deploy/compose.synthetic-routing.json' if feature=='routing' else f'deploy/compose.local-{feature}.json');key='MAPS_SYNTHETIC_'+feature.upper()+'_RELEASE='
                self.assertNotIn(file,stack.compose_command())
                pin='sha256:'+'a'*64 if feature=='routing' else '91000000-0000-4000-8000-000000000040'
                env.write_text(key+pin+'\n')
                self.assertIn(file,stack.compose_command(),'Enabled feature lost from local stack lifecycle')
                for pin in ['../other','','91000000-0000-4000-8000-000000000040\n'+key+'another']:
                    env.write_text(key+pin+'\n')
                    with self.assertRaises(ValueError):stack.compose_command()

    def test_web_build_reuses_exact_synthetic_map_and_optional_terrain(self):
        import json,hashlib
        with tempfile.TemporaryDirectory() as raw,patch.object(stack,'RUNTIME',Path(raw)):
            root=Path(raw);(root/'private').mkdir();(root/'public-maps/snapshot').mkdir(parents=True);(root/'map-assets/bundle').mkdir(parents=True)
            origin='https://maps.test';(root/'private/java-adapter.json').write_text(json.dumps({'public_origin':origin}))
            snapshot=b'{"synthetic":true,"production_admitted":false}';bundle=b'{"synthetic":true,"production_admitted":false,"fixture":"assets"}'
            (root/'public-maps/snapshot/manifest.json').write_bytes(snapshot);(root/'map-assets/bundle/manifest.json').write_bytes(bundle)
            tile=origin+'/public/'+hashlib.sha256(snapshot).hexdigest()+'/basemap.json'
            (root/'public-maps/public.json').write_text(json.dumps({'public_url':origin+'/'}));(root/'map-assets/assets.json').write_text(json.dumps({'public_url':origin+'/','tilejson':tile}))
            (root/'compose.env').write_text('MAPS_TERRAIN_CONFIG=/run/maps/terrain/config.json\n')
            captured=[];commands=[]
            def run(*args,**kwargs):
                commands.append([str(a) for a in args])
                if 'env' in kwargs:captured.append(kwargs['env'])
                return ''
            with patch.object(stack,'run',side_effect=run),contextlib.redirect_stdout(io.StringIO()):stack.web()
            # The pinned shared sign-in package is verified before vite bundles it.
            self.assertEqual([c[1:] for c in commands[:1]],[[str(ROOT/'scripts/dev/labouffe_ui.py'),'check']])
            self.assertEqual(commands[1][0],'node_modules/.bin/vite')
            self.assertEqual(captured[0].get('VITE_TERRAIN_CAPABILITIES'),'/terrain/capabilities.json','Configured terrain omitted from served web build')
            release=hashlib.sha256(bundle+('\n'+tile+'\n'+origin+'/').encode()).hexdigest()
            self.assertEqual(captured[0].get('VITE_PUBLIC_MAP_RELEASE'),origin+'/assets/'+release+'/release.json')
            (root/'map-assets/assets.json').write_text(json.dumps({'public_url':'https://other.test/','tilejson':tile}))
            with patch.object(stack,'run',side_effect=run):
                with self.assertRaises(ValueError):stack.web()
            (root/'map-assets/assets.json').write_text(json.dumps({'public_url':origin+'/','tilejson':tile}))
            (root/'map-assets/bundle/manifest.json').write_text('{"synthetic":false,"production_admitted":false}')
            with patch.object(stack,'run',side_effect=run):
                with self.assertRaises(ValueError):stack.web()

    def test_down_removes_only_the_labelled_feature_volume(self):
        for feature,key in [('postal','MAPS_SYNTHETIC_POSTAL_INPUTS'),('discovery','MAPS_LOCAL_DISCOVERY_INPUTS'),('routing','MAPS_SYNTHETIC_ROUTING_INPUTS')]:
            for owned in [True,False]:
                with self.subTest(feature=feature,owned=owned), tempfile.TemporaryDirectory() as raw, patch.object(stack,'RUNTIME',Path(raw)):
                    root=Path(raw);volume=f'maps-local-identity-{feature}-inputs'
                    pin='sha256:'+'a'*64 if feature=='routing' else '91000000-0000-4000-8000-000000000040'
                    (root/'compose.env').write_text(f'MAPS_SYNTHETIC_{feature.upper()}_RELEASE={pin}\n{key}={volume}\n')
                    calls=[]
                    def run(*args,**kwargs):
                        calls.append(args)
                        return '{"maps.local.feature":"'+(feature if owned else 'other')+'"}'
                    with patch.object(stack,'run',side_effect=run),contextlib.redirect_stdout(io.StringIO()):
                        if owned:stack.down(None)
                        else:
                            with self.assertRaises(ValueError):stack.down(None)
                    removed=[args for args in calls if args[:3]==('docker','volume','rm')]
                    self.assertEqual(removed,[('docker','volume','rm',volume)] if owned else [],'Owned feature credential volume leaked or unowned volume removed')


if __name__ == '__main__':
    unittest.main()
