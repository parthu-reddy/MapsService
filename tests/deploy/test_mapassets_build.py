"""The national map styles the bundle build writes (scripts/mapassets/build.py). The layers need no glyph or font files;
only the full build does, and it is skipped without them."""
import importlib.util
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/mapassets'))
import build  # noqa: E402

spec = importlib.util.spec_from_file_location('map_style', ROOT / 'scripts/testing/map_style.py')
map_style = importlib.util.module_from_spec(spec)
spec.loader.exec_module(map_style)

THEMES = ('streets', 'dark')
SOURCE_LAYERS = set(json.loads((ROOT / 'pipelines/basemap/schema.v1.json').read_text(encoding='utf-8'))['layers'])
HIGHWAYS = re.findall(r"'([a-z_]+)'", re.search(r'export const HIGHWAYS = \[(.*?)\]',
                                                 (ROOT / 'apps/web/src/map/model.ts').read_text(encoding='utf-8'))[1])
NAME = ['coalesce', ['get', 'name:en'], ['get', 'name'], '']


def filtered(layer):
    """The classes of a layer filtered to ['in', ['get', 'class'], ['literal', [...]]]."""
    operator, value, (literal, names) = layer['filter']
    assert (operator, value, literal) == ('in', ['get', 'class'], 'literal'), layer['id']
    return names


class StreetsLayers(unittest.TestCase):
    theme = 'streets'

    def setUp(self):
        self.layers = build.national_layers(self.theme)
        self.ids = [layer['id'] for layer in self.layers]

    def test_the_server_accepts_the_shape(self):
        self.assertEqual(len(SOURCE_LAYERS), 7)
        layers = self.layers
        ids = self.ids
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(9 <= len(layers) <= 32, len(layers))  # validateStyle, internal/mapassets/assets.go
        self.assertEqual((layers[0]['id'], layers[0]['type']), ('background', 'background'))
        self.assertEqual({layer.get('source') for layer in layers[1:]}, {'basemap'})
        self.assertEqual({layer['source-layer'] for layer in layers[1:]}, SOURCE_LAYERS)
        self.assertIn('pois', ids)  # apps/web/src/map/filters.ts hides it by this id

    def test_every_road_class_the_visitor_can_filter_is_drawn_over_its_casing(self):
        layers = self.layers
        ids = self.ids
        roads = [layer for layer in layers if re.fullmatch(r'roads-(?!shadow|shine)[a-z]+', layer['id'])]
        self.assertEqual({(layer['type'], layer['source-layer']) for layer in roads}, {('line', 'roads')})
        self.assertEqual(sorted(name for layer in roads for name in filtered(layer)), sorted(HIGHWAYS))
        for road in roads:
            casing = road['id'] + '-casing'
            self.assertIn(casing, ids)
            self.assertLess(ids.index(casing), ids.index(road['id']))
            self.assertEqual(filtered(layers[ids.index(casing)]), filtered(road))
            self.assertGreaterEqual(layers[ids.index(casing)]['minzoom'], road['minzoom'])
        minzoom = {name: layer['minzoom'] for layer in roads for name in filtered(layer)}
        self.assertLess(minzoom['motorway'], minzoom['primary'])
        self.assertLess(minzoom['primary'], minzoom['residential'])
        self.assertLess(minzoom['residential'], minzoom['footway'])

    def test_each_administrative_level_is_drawn_once_and_the_country_first(self):
        layers = self.layers
        found = {}
        for layer in layers:
            if layer.get('source-layer') == 'boundaries':
                levels = layer['filter'][2][2][1]
                self.assertEqual(layer['filter'], ['all', ['==', ['get', 'class'], 'administrative'],
                                                   ['in', ['get', 'admin_level'], ['literal', levels]]])
                for level in levels:
                    self.assertNotIn(level, found)
                    found[level] = layer['minzoom']
        self.assertEqual(sorted(found, key=int), [str(level) for level in range(2, 11)])
        self.assertEqual([found[level] for level in sorted(found, key=int)], sorted(found.values()))

    def test_labels_prefer_english_and_places_are_placed_before_roads(self):
        layers = self.layers
        labels = [(at, layer) for at, layer in enumerate(layers) if layer['type'] == 'symbol']
        for _, layer in labels:
            self.assertEqual(layer['layout']['text-field'], NAME, layer['id'])
        places = [at for at, layer in labels if layer['source-layer'] == 'labels']
        roads = [at for at, layer in labels if layer['source-layer'] == 'roads']
        self.assertTrue(places and roads)
        self.assertGreater(min(places), max(roads))  # MapLibre places the last layer's labels first

    def test_only_named_places_of_interest_from_street_zoom_with_an_icon_that_exists(self):
        theme = self.theme
        layers = self.layers
        ids = self.ids
        pois = layers[ids.index('pois')]
        self.assertEqual(pois['filter'], ['any', ['has', 'name'], ['has', 'name:en']])
        self.assertGreaterEqual(pois['minzoom'], 15)
        chosen = set(map_style.values(pois['layout']['icon-image'], 17))
        self.assertIn('restaurant' + ('-dark' if theme == 'dark' else ''), chosen)
        self.assertEqual({name.endswith('-dark') for name in chosen}, {theme == 'dark'})
        for scale in (1, 2):
            self.assertLessEqual(chosen, set(build.icons.sheet(scale)[3]))

    def test_every_colour_is_named_and_nothing_is_fetched_from_elsewhere(self):
        theme = self.theme
        layers = self.layers
        colours = {value for layer in layers for name, paint in layer['paint'].items() if name.endswith('-color')
                   for zoom in range(23) for value in map_style.values(paint, zoom)}
        named = set(build.PALETTE[theme].values())
        # A curve between two stops gives a blend; the national layers have none.
        self.assertLessEqual(colours, named)
        self.assertNotIn('://', json.dumps(layers))


class DarkLayers(StreetsLayers):
    theme = 'dark'


@unittest.skipUnless(build.glyphs.available(), 'the locked glyph ranges (.tools/mapassets/glyphs, not in git) are only on '
                     'the operator machine; scripts/mapassets/glyphs.py generate recreates them')
class Bundle(unittest.TestCase):
    def styles(self, source=None):
        with tempfile.TemporaryDirectory() as folder:
            build.build(Path(folder) / 'bundle', source)
            return {theme: json.loads((Path(folder) / f'bundle/styles/{theme}.json').read_text(encoding='utf-8'))
                    for theme in THEMES}

    def test_the_national_bundle_holds_the_finished_styles_and_the_fixture_its_own(self):
        national, synthetic = self.styles('0' * 64), self.styles()
        for theme in THEMES:
            self.assertEqual(national[theme]['layers'], build.national_layers(theme))
            self.assertEqual(national[theme]['metadata']['synthetic'], False)
            self.assertIn('OpenStreetMap', national[theme]['sources']['basemap']['attribution'])
            self.assertEqual([layer['id'] for layer in synthetic[theme]['layers']],
                             ['background', 'land', 'water', 'buildings', 'boundaries', 'roads', 'road-labels',
                              'place-labels', 'pois'])


if __name__ == '__main__':
    unittest.main()
