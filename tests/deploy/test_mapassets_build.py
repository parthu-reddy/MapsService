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
SOURCE_LAYERS = set(json.loads((ROOT / 'pipelines/national-basemap/schema.v1.json').read_text(encoding='utf-8'))['layers'])
HIGHWAYS = re.findall(r"'([a-z_]+)'", re.search(r'export const HIGHWAYS = \[(.*?)\]',
                                                 (ROOT / 'apps/web/src/map/model.ts').read_text(encoding='utf-8'))[1])
NAME = ['coalesce', ['get', 'name:en'], ['get', 'name'], '']


def evaluate(expression, feature, zoom):
    """The value of a label's text for one feature: the few operators build.TWO_LINES is made of."""
    if not isinstance(expression, list):
        return expression
    operator, *rest = expression
    at = lambda part: evaluate(part, feature, zoom)  # noqa: E731
    if operator == 'step':
        assert rest[0] == ['zoom']
        return at(rest[1] if zoom < rest[2] else rest[3])
    if operator == 'case':
        return at(next((rest[i + 1] for i in range(0, len(rest) - 1, 2) if at(rest[i])), rest[-1]))
    if operator == 'coalesce':
        return next((found for found in map(at, rest) if found is not None), None)
    text = lambda value: '' if value is None else str(value)  # noqa: E731
    return {'get': lambda: feature.get(rest[0]), 'has': lambda: rest[0] in feature, '==': lambda: at(rest[0]) == at(rest[1]),
            'any': lambda: any(map(at, rest)), 'all': lambda: all(map(at, rest)), '+': lambda: sum(map(at, rest)),
            'to-string': lambda: text(at(rest[0])), 'concat': lambda: ''.join(text(at(part)) for part in rest)}[operator]()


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
            # States are gone before the zoom of the second line.
            self.assertEqual(layer['layout']['text-field'], NAME if layer['id'] == 'states' else build.TWO_LINES, layer['id'])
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


class LocalNames(unittest.TestCase):
    """The second label line. The features are as the national tiles of 28 October 2026 hold them."""
    def test_the_local_name_is_a_second_line_from_zoom_14_and_never_a_guess(self):
        cases = {
            'one regional name': ({'name': 'Rajaji Nagar', 'name:ta': 'இராஜாஜி நகர்'}, 'இராஜாஜி நகர்'),
            'a regional name before Hindi': ({'name': 'Grand Road', 'name:hi': 'बड़ादांडा', 'name:or': 'ବଡ଼ଦାଣ୍ଡ'}, 'ବଡ଼ଦାଣ୍ଡ'),
            'Hindi alone': ({'name': 'Karampura Flyover', 'name:hi': 'करमपुरा फ्लाईओवर'}, 'करमपुरा फ्लाईओवर'),
            'the English name first': ({'name': 'ਗੋਬਿੰਦਗੜ ਕਿਲ੍ਹਾ', 'name:en': 'Gobindgarh Fort'}, 'ਗੋਬਿੰਦਗੜ ਕਿਲ੍ਹਾ'),
            'several regional names': ({'name': 'Kolkata', 'name:en': 'Kolkata', 'name:bn': 'কলকাতা', 'name:ta': 'கொல்கத்தா', 'name:hi': 'कोलकाता'}, None),
            'no other name': ({'name': 'Church Street'}, None),
            'the same name again': ({'name': 'கம்பர் அரங்கம்', 'name:ta': 'கம்பர் அரங்கம்'}, None),
            'English only': ({'name:en': 'Canara Bank'}, None),
            'Urdu, which is left out': ({'name': 'Charminar', 'name:ur': 'چار مینار'}, None),
        }
        for what, (feature, second) in cases.items():
            with self.subTest(what):
                first = feature.get('name:en', feature.get('name'))
                self.assertEqual(evaluate(build.TWO_LINES, feature, 13), first)
                self.assertEqual(evaluate(build.TWO_LINES, feature, 14), first if second is None else f'{first}\n{second}')

    def test_every_language_of_the_second_line_has_a_pinned_font_and_every_font_a_language(self):
        schema = json.loads((ROOT / 'pipelines/national-basemap/schema.v1.json').read_text(encoding='utf-8'))
        self.assertEqual({f'name:{code}' for code in ['hi', 'ur', *build.REGIONAL]},
                         set(re.findall(r'name:[a-z]{2}', json.dumps(schema))) - {'name:en'})
        pinned = {row['file'] for row in json.loads((build.FONTS / 'font-lock.json').read_text(encoding='utf-8'))['files']}
        self.assertEqual(pinned, {*build.glyphs.FILES, 'OFL.txt'})
        for script, block in build.glyphs.SCRIPTS.items():
            first, last = (int(end, 16) for end in block.removeprefix('U+').split('-'))
            covered = build.glyphs.cmap(build.FONTS / f'NotoSans{script}-Regular.ttf')
            # A font of another script has no letter of this block. KA is the 22nd place of every one of them.
            self.assertGreater(len([point for point in range(first, last + 1) if point in covered]), 60, script)
            self.assertIn(first + 0x15, covered, script)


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
            self.assertEqual(list(national[theme]['font-faces']), build.STACK[1:])
            self.assertIn('OpenStreetMap', national[theme]['sources']['basemap']['attribution'])
            self.assertEqual([layer['id'] for layer in synthetic[theme]['layers']],
                             ['background', 'land', 'water', 'buildings', 'boundaries', 'roads', 'road-labels',
                              'place-labels', 'pois'])


if __name__ == '__main__':
    unittest.main()
