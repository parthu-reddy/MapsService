"""The tile profile, its schema and the two styles agree on what is in the tiles and from which zoom. Text and tables only."""
import importlib.util
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('mapassets_build', ROOT / 'scripts/mapassets/build.py')
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)
PROFILE = (ROOT / 'pipelines/national-basemap/NationalMapsProfile.java').read_text()
LAYERS = json.loads((ROOT / 'pipelines/national-basemap/schema.v1.json').read_text())['layers']
LAST = 14  # the archive's last zoom: a layer drawn from 15 is drawn from the zoom 14 tile
STATES_LISTED_FROM = 3  # useMapStyle.readStates lists the states in the loaded tiles; all of India opens at 3 on a phone


def table(name):
    """A `Map<String, Integer>` of the profile."""
    body = re.search(rf'Map<String, Integer> {name} = Map\.\w+\((.*?)\);', PROFILE, re.S)[1]
    return {key: int(zoom) for key, zoom in re.findall(r'"(\w+)", (\d+)', body)}


def drawn_from(layers, source, field):
    """{value of `field`: first zoom any layer of this style draws it at}. The value None is a layer without such a filter."""
    out = {}
    for layer in layers:
        if layer.get('source-layer') != source:
            continue
        names = [None]
        text = json.dumps(layer.get('filter', []))
        found = re.search(rf'\["in", \["get", "{field}"\], \["literal", (\[[^]]*\])\]\]', text)
        if found:
            names = json.loads(found[1])
        for name in names:
            out[name] = min(out.get(name, 99), layer.get('minzoom', 0))
    return out


class Agreement(unittest.TestCase):
    def starts(self, source, field):
        found = [drawn_from(build.national_layers(theme), source, field) for theme in ('streets', 'dark')]
        self.assertEqual(*found)
        return {name: min(zoom, LAST) for name, zoom in found[0].items()}

    def test_the_profile_and_the_schema_hold_the_same_zooms(self):
        self.assertEqual(table('ROADS'), LAYERS['roads']['minzoom_by_class'])
        self.assertEqual(table('PLACES'), LAYERS['labels']['minzoom_by_class'])
        self.assertEqual(table('BOUNDARIES'), LAYERS['boundaries']['minzoom_by_admin_level'])
        buildings, pois = re.search(r'BUILDINGS = (\d+), POIS = (\d+);', PROFILE).groups()
        self.assertEqual((int(buildings), int(pois)), (LAYERS['buildings']['minzoom'], LAYERS['pois']['minzoom']))
        for name in ('roads', 'labels', 'boundaries'):
            by = next(value for key, value in LAYERS[name].items() if key.startswith('minzoom_by_'))
            self.assertEqual(LAYERS[name]['minzoom'], min(by.values()), name)
        self.assertEqual({row['maxzoom'] for row in LAYERS.values()}, {LAST})

    def test_a_road_class_starts_exactly_where_a_style_first_draws_it(self):
        self.assertEqual(LAYERS['roads']['minzoom_by_class'], self.starts('roads', 'class'))

    def test_a_boundary_starts_where_it_is_drawn_and_a_state_where_the_page_lists_it(self):
        wanted = self.starts('boundaries', 'admin_level')
        self.assertLess(STATES_LISTED_FROM, wanted['4'])
        self.assertEqual(LAYERS['boundaries']['minzoom_by_admin_level'], {**wanted, '4': STATES_LISTED_FROM})

    def test_buildings_places_and_fills_start_where_they_are_drawn(self):
        for name in ('buildings', 'pois', 'land', 'water'):
            with self.subTest(name):
                self.assertEqual(LAYERS[name]['minzoom'], min(self.starts(name, 'class').values()))

    def test_no_name_is_drawn_that_starts_later_than_its_own_density_rule(self):
        """A place name may start in the tiles after its style layer does: that is how small places wait. Never before."""
        starts = self.starts('labels', 'class')
        self.assertEqual(set(starts), set(LAYERS['labels']['minzoom_by_class']))
        for name, zoom in LAYERS['labels']['minzoom_by_class'].items():
            self.assertGreaterEqual(zoom, starts[name], name)

    def test_the_sea_is_drawn_by_every_water_layer_and_named_in_both_files(self):
        self.assertIn('SEA = "sea"', PROFILE)
        self.assertIn('class sea', LAYERS['water']['selection'])
        for theme in ('streets', 'dark'):
            water = [layer for layer in build.national_layers(theme) if layer.get('source-layer') == 'water']
            self.assertTrue(water and all('filter' not in layer for layer in water))


if __name__ == '__main__':
    unittest.main()
