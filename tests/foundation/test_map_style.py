"""The map style's checks, and the named values and icons they judge. No packages, glyph files or network (CP-110)."""
import contextlib
import copy
import importlib.util
import io
import json
import struct
import tempfile
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('map_style', ROOT / 'scripts/testing/map_style.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
build = check.module('scripts/mapassets/build.py')
icons = build.icons
SCHEMA = json.loads((ROOT / 'pipelines/national-basemap/schema.v1.json').read_text())['layers']
# The accents of the package pinned on 23 December 2026. The script itself reads the installed one.
CSS = ''':root { --color-maps-accent: #245d50; --color-maps-accent-ink: #245d50; }
.dark { --color-maps-accent: #2f7a69; --color-maps-accent-ink: #7fcfba; }'''


class Checks(unittest.TestCase):
    def setUp(self):
        self.styles = {theme: {'layers': copy.deepcopy(build.national_layers(theme))} for theme in check.THEMES}

    def paint(self, theme, id, **paint):
        layer = next(row for row in self.styles[theme]['layers'] if row['id'] == id)
        layer['paint'].update({name.replace('_', '-'): value for name, value in paint.items()})
        return layer

    def contrast(self):
        return str(check.check_style_contrast(self.styles, CSS)[0])

    def conflict(self):
        return str(check.check_no_saturated_conflict(self.styles, CSS)[0])

    def test_the_named_values_pass(self):
        self.assertEqual((self.contrast(), self.conflict()), ('[]', '[]'))

    def test_a_low_contrast_label_fails(self):
        self.paint('streets', 'pois', text_color='#9aa1ab')
        self.assertIn("a label is", self.contrast())
        self.assertIn("'pois'", self.contrast())

    def test_a_label_is_held_to_every_fill_and_not_only_its_halo(self):
        self.paint('streets', 'water', fill_color='#5f8fae')
        self.assertIn('on water at z10', self.contrast())
        self.assertNotIn('its halo', self.contrast())

    def test_a_label_is_held_to_every_branch_of_a_fill(self):
        self.paint('dark', 'land', fill_color=['match', ['get', 'class'], 'landuse:grass', '#7f9a80', '#141a21'])
        self.assertIn('on land at z10', self.contrast())

    def test_a_label_against_its_halo(self):
        self.paint('dark', 'places', text_halo_color='#aab2bc')
        self.assertIn('on its halo', self.contrast())

    def test_a_label_that_fades_out_at_one_zoom_fails_there(self):
        self.paint('streets', 'places', text_color=['interpolate', ['linear'], ['zoom'], 14, '#27303a', 17, '#c0c4c9'])
        self.assertIn('at z17', self.contrast())
        self.assertNotIn('at z14', self.contrast())

    def test_a_label_without_a_halo_or_with_see_through_text_fails(self):
        self.paint('streets', 'places', text_halo_width=0)
        self.assertIn('halo of 0 px', self.contrast())
        self.paint('streets', 'places', text_opacity=.4)
        with self.assertRaisesRegex(ValueError, 'see-through'):
            self.contrast()

    def test_a_road_that_hides_the_route_line_fails(self):
        self.paint('streets', 'roads-major', line_color='#8a7a3a')
        self.assertIn('the route line is', self.contrast())

    def test_a_dark_road_as_light_as_a_label_fails(self):
        self.paint('dark', 'roads-local', line_color='#e4e8ee')
        self.assertIn('a road is as light as the label', self.contrast())

    def test_a_style_with_no_label_or_road_at_a_zoom_fails(self):
        for layer in self.styles['streets']['layers']:
            if layer['type'] == 'symbol' or layer.get('source-layer') == 'roads':
                layer['minzoom'] = 12
        self.assertIn('shows no label at z10', self.contrast())
        self.assertIn('shows no road at z10', self.contrast())

    def test_a_road_near_the_accent_fails(self):
        self.paint('streets', 'roads-major', line_color='#2c6a5a')
        self.assertIn('from --color-maps-accent', self.conflict())
        self.assertIn("'roads-major'", self.conflict())

    def test_a_fill_near_the_accent_between_the_label_zooms_fails(self):
        self.paint('dark', 'water', fill_color=['step', ['zoom'], '#1a364d', 12, '#2f7a69', 13, '#1a364d'])
        self.assertIn('#2f7a69 is 0.0 from --color-maps-accent', self.conflict())

    def test_a_saturated_red_fails(self):
        self.paint('streets', 'roads-major-casing', line_color='#d8452f')
        self.assertIn('#d8452f is a saturated red', self.conflict())

    def test_a_theme_without_the_accent_fails(self):
        with self.assertRaisesRegex(ValueError, 'does not declare --color-maps-accent-ink'):
            check.check_style_contrast(self.styles, ':root { --color-maps-accent: #245d50; }')

    def test_the_command_judges_a_given_bundle_and_names_an_expression_it_cannot_read(self):
        self.paint('dark', 'water', fill_color=['to-color', ['get', 'colour']])
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / 'styles').mkdir()
            (Path(folder) / 'src').mkdir()
            (Path(folder) / 'src/theme.css').write_text(CSS)
            for theme, style in self.styles.items():
                (Path(folder) / f'styles/{theme}.json').write_text(json.dumps(style))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = check.main(['--bundle', folder, '--package', folder])
        self.assertEqual((code, out.getvalue().count('FAIL')), (1, 2))
        self.assertIn('cannot evaluate ["to-color"', out.getvalue())


class Maths(unittest.TestCase):
    def test_expressions(self):
        def at(zoom, *expression):
            return check.values(list(expression), zoom)
        curve = ['interpolate', ['exponential', 2], ['zoom'], 10, 1, 12, 7]
        self.assertEqual([at(z, *curve)[0] for z in (9, 10, 11, 12, 20)], [1, 1, 3, 7, 7])
        self.assertEqual(at(11, 'interpolate', ['linear'], ['zoom'], 10, 1, 12, 7), [4])
        self.assertEqual(check.gate().colour(at(11, 'interpolate', ['linear'], ['zoom'], 10, '#000000', 12, '#204060')[0]), (16, 32, 48, 1))
        self.assertEqual([at(z, 'step', ['zoom'], 'a', 12, 'b', 14, 'c')[0] for z in (11, 12, 14)], ['a', 'b', 'c'])
        self.assertEqual(at(5, 'match', ['get', 'class'], ['x', 'y'], 'a', 'z', ['literal', 'b'], 'c'), ['a', 'b', 'c'])
        self.assertEqual(at(5, 'case', ['has', 'name'], 'a', 'b'), ['a', 'b'])
        self.assertEqual(at(5, 'coalesce', 'a', 'b'), ['a', 'b'])
        for unknown in (['get', 'colour'], ['step', ['get', 'rank'], 1, 2, 3], ['interpolate', ['cubic-bezier', 0, 0, 1, 1], ['zoom'], 1, 2]):
            with self.assertRaisesRegex(ValueError, 'cannot evaluate'):
                check.values(unknown, 5)

    def test_ciede2000_matches_published_pairs(self):
        # Sharma, Wu and Dalal (2005), table 1: pairs that reach the hue wrap, the rotation term and a grey.
        for one, two, want in [((50, 2.6772, -79.7751), (50, 0, -82.7485), 2.0425), ((50, -1, 2), (50, 0, 0), 2.3669),
                               ((50, 2.5, 0), (50, 0, -2.5), 4.3065), ((50, 2.5, 0), (73, 25, -18), 27.1492),
                               ((60.2574, -34.0099, 36.2677), (60.4626, -34.1751, 39.4387), 1.2644),
                               ((22.7233, 20.0904, -46.6940), (23.0331, 14.9730, -42.5619), 2.0373),
                               ((90.8027, -2.0831, 1.4410), (91.1528, -1.6435, .0447), 1.4441)]:
            self.assertAlmostEqual(check.ciede2000(one, two), want, places=4)

    def test_lab_of_known_colours(self):
        for colour, want in [((255, 255, 255), (100, 0, 0)), ((255, 0, 0), (53.24, 80.09, 67.20)), ((0, 0, 255), (32.30, 79.19, -107.86))]:
            for got, expected in zip(check.lab(colour), want):
                self.assertAlmostEqual(got, expected, places=1)


class NamedValues(unittest.TestCase):
    def test_both_themes_name_the_same_colours(self):
        self.assertEqual(set(build.PALETTE['streets']), set(build.PALETTE['dark']))

    def test_every_road_class_of_the_tiles_has_one_width_ramp_that_only_grows(self):
        found = [name for road in build.ROADS for name in road['classes']]
        self.assertEqual(sorted(found), sorted(SCHEMA['roads']['minzoom_by_class']))
        for road in build.ROADS:
            zooms, widths = list(road['width']), list(road['width'].values())
            self.assertEqual((zooms, widths), (sorted(zooms), sorted(widths)), road['id'])
        at17 = [road['width'][17] for road in build.ROADS]
        self.assertEqual(at17, sorted(at17, reverse=True))

    def test_every_place_class_of_the_tiles_has_one_label(self):
        found = [name for label in build.LABELS if label['source'] == 'labels' for name in label['classes']]
        self.assertEqual(sorted(found), sorted(SCHEMA['labels']['minzoom_by_class']))

    def test_the_national_layers_read_all_seven_tile_layers_within_the_style_limit(self):
        for theme in check.THEMES:
            layers = build.national_layers(theme)
            self.assertEqual({row['source-layer'] for row in layers if 'source-layer' in row}, set(SCHEMA))
            self.assertLessEqual(len(layers), 32)  # maxStyleLayers, internal/mapassets/assets.go


class Icons(unittest.TestCase):
    def pixels(self, scale):
        """(rows of RGBA, index), decoded from the PNG itself."""
        png, index = build.sprite(scale)
        self.assertEqual(png[:8], b'\x89PNG\r\n\x1a\n')
        at, body = 8, {}
        while at < len(png):
            size = struct.unpack('>I', png[at:at + 4])[0]
            kind, data = png[at + 4:at + 8], png[at + 8:at + 8 + size]
            self.assertEqual(struct.unpack('>I', png[at + 8 + size:at + 12 + size])[0], zlib.crc32(kind + data))
            body[kind], at = data, at + 12 + size
        width, height = struct.unpack('>II', body[b'IHDR'][:8])
        raw = zlib.decompress(body[b'IDAT'])
        self.assertEqual(len(raw), height * (4 * width + 1))
        rows = [raw[y * (4 * width + 1) + 1:(y + 1) * (4 * width + 1)] for y in range(height)]
        return rows, index

    def test_both_sizes_hold_every_icon_for_both_maps_in_its_own_cell(self):
        for scale in (1, 2):
            rows, index = self.pixels(scale)
            self.assertEqual(set(index), {name + end for name in icons.ICONS for end in ('', '-dark')})
            self.assertEqual(len({(cell['x'], cell['y']) for cell in index.values()}), len(index))
            for name, cell in index.items():
                size = icons.CELL * scale
                self.assertEqual((cell['width'], cell['height'], cell['pixelRatio']), (size, size, scale))
                found = {tuple(rows[cell['y'] + y][4 * (cell['x'] + x):][:4]) for y in range(size) for x in range(size)}
                glyph = icons.FAMILIES[icons.ICONS[name.removesuffix('-dark')][0]][name.endswith('-dark')][1]
                self.assertIn((*icons.rgb(glyph), 255), found, f'{name} at {scale}x')
                self.assertTrue(any(0 < p[3] < 60 and max(p[:3]) < 60 for p in found), f'{name} at {scale}x has no soft shadow')
                self.assertEqual(rows[cell['y']][4 * cell['x']:][:4], bytes(4), name)  # the corner is clear

    def test_a_glyph_stands_out_from_the_glass_and_a_disc_from_the_accent(self):
        gate = check.gate()
        for family, themes in icons.FAMILIES.items():
            for dark, (bead, glyph) in enumerate(map(icons.rgb, pair) for pair in themes):
                # Everywhere a glyph can reach, sheen and glow included.
                least = min(gate.contrast(glyph, icons.glass(dark, bead, glyph, x / 2, y / 2))
                            for x in range(12, 37) for y in range(12, 37) if (x / 2 - 12) ** 2 + (y / 2 - 12) ** 2 <= 36)
                self.assertGreaterEqual(least, 3, family)  # WCAG 1.4.11, for symbols
                for accent in check.accents(CSS, bool(dark)).values():
                    for colour in (bead, glyph):
                        self.assertGreaterEqual(check.ciede2000(check.lab(colour), check.lab(accent)), check.DIFFERENCE, family)

    def test_each_class_has_one_icon_and_every_icon_and_family_is_used(self):
        listed = [name for names in icons.CLASSES.values() for name in names]
        self.assertEqual(len(listed), len(set(listed)))
        self.assertEqual(set(icons.CLASSES) | {icons.SHOP, 'poi'}, set(icons.ICONS))
        for theme, end in (('streets', ''), ('dark', '-dark')):
            chosen = next(row for row in build.national_layers(theme) if row['id'] == 'pois')['layout']['icon-image']
            self.assertEqual(set(check.values(chosen, 17)), {name + end for name in icons.ICONS})
        self.assertEqual({family for family, _ in icons.ICONS.values()}, set(icons.FAMILIES))


if __name__ == '__main__':
    unittest.main()
