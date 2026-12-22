"""The phase 2 gate of the shared glass kit: its CSS reader, its colour arithmetic and glass_contrast. Separate from
test_liquid_glass_ux.py because the fixtures are a package and its stylesheet, not the interaction map. No node, no
installed packages and no network (CP-110)."""
import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('liquid_glass_ux', ROOT / 'scripts/testing/liquid_glass_ux.py')
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

THEME = '''
@theme static {
  --color-paper: #ffffff;
  --color-paper-sunken: #f7f7f7;
  --color-ink: #000000;
  --color-ink-2: #333333;
  --color-action-ink: #550011;
  --color-danger: #550011;
  --color-maps-accent: #205040;
  --color-maps-accent-ink: #205040;
}
:root {
  --blur-chrome: blur(22px) saturate(180%);
  --blur-overlay: blur(28px) saturate(185%);
  --glass-overlay-bg: rgba(255, 255, 255, .9);
  --glass-float-bg: rgba(255, 255, 255, .9);
  --glass-sheen: radial-gradient(at 50% 0%, rgba(255, 255, 255, .10), transparent 70%);
}
.dark {
  --color-paper: #101010;
  --color-paper-sunken: #181818;
  --color-ink: #ffffff;
  --color-ink-2: #cccccc;
  --color-action-ink: #ffaabb;
  --color-danger: #ffaabb;
  --color-maps-accent-ink: #90e0c0;
  --glass-overlay-bg: rgba(16, 16, 16, .9);
  --glass-float-bg: rgba(16, 16, 16, .9);
  --glass-sheen: radial-gradient(at 50% 0%, rgba(255, 255, 255, .06), transparent 70%);
}
'''
BACKDROPS = {'#ffffff': 'streets roads', '#14232e': 'dark background', '#e0bc79': 'streets roads-major'}


class Reader(unittest.TestCase):
    def test_comments_strings_nesting_and_parentheses(self):
        css = '''/* .a { --x: 1 } */ .a, .b:is(.c, .d) { --x: "}; /* no */"; background: url(a;b{c) }
                 @media (min-width: 1px) { .e { --y: 2; .f { --z: 3 } } }'''
        self.assertEqual(gate.css_declarations(css), [
            ((), ('.a', '.b:is(.c', '.d)'), '--x', '"}; /* no */"'),
            ((), ('.a', '.b:is(.c', '.d)'), 'background', 'url(a;b{c)'),
            (('@media (min-width: 1px)',), ('.e',), '--y', '2'),
            (('@media (min-width: 1px)',), ('.f',), '--z', '3')])

    def test_unbalanced_css_is_refused(self):
        for css in ('.a { --x: 1', '.a { } }', '.a { --x: ) }', '.a { --x: "1 }'):
            with self.subTest(css=css), self.assertRaises(ValueError):
                gate.css_declarations(css)

    def test_an_unlayered_value_beats_a_layered_one_written_later(self):
        css = gate.css_declarations(':root{--a:1} @layer theme{:root{--a:2}} .dark{--a:3}')
        self.assertEqual(gate.token_values(css, False)[1]('--a'), '1')
        self.assertEqual(gate.token_values(css, True)[1]('--a'), '3')

    def test_a_conditional_value_counts_only_in_its_own_fallback(self):
        css = gate.css_declarations('''.dark{--g:dark} @media (prefers-reduced-transparency: reduce){:root,.dark{--g:solid}}
            @media (prefers-contrast: more){:root{--g:strong}} @media print{:root{--g:paper}}''')
        self.assertEqual(gate.token_values(css, True)[1]('--g'), 'dark')
        self.assertEqual(gate.token_values(css, True, 'reduced transparency')[1]('--g'), 'solid')
        self.assertEqual(gate.token_values(css, False, 'more contrast')[1]('--g'), 'strong')

    def test_var_is_substituted_and_a_cycle_is_refused(self):
        css = gate.css_declarations(':root{--a:var(--b);--b:var(--none, #fff);--c:var(--d);--d:var(--c);--e:var(--gone)}')
        value = gate.token_values(css, False)[1]
        self.assertEqual(value('--a'), '#fff')
        for name in ('--c', '--e'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                value(name)


class Colours(unittest.TestCase):
    def test_every_notation_the_theme_or_its_build_uses(self):
        for text, expected in (('#fff', (255, 255, 255, 1)), ('#10203040', (16, 32, 48, 64 / 255)), ('transparent', (0, 0, 0, 0)),
                               ('rgba(1, 2, 3, .5)', (1, 2, 3, .5)), ('rgb(1 2 3 / 50%)', (1, 2, 3, .5))):
            with self.subTest(text=text):
                self.assertEqual(gate.colour(text), expected)
        for text in ('red', '#12345', 'oklch(1 0 0)', 'rgb(1,2)'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                gate.colour(text)

    def test_contrast_matches_published_wcag_values(self):
        self.assertAlmostEqual(gate.contrast((0, 0, 0), (255, 255, 255)), 21)
        self.assertAlmostEqual(gate.contrast(gate.colour('#767676'), gate.colour('#ffffff')), 4.54, places=2)

    def test_saturate_keeps_grey_and_pushes_colour_apart(self):
        self.assertEqual([round(v) for v in gate.saturated((90, 90, 90), 1.8)], [90, 90, 90, 1])
        r, _, b = gate.saturated((200, 150, 100), 1.8)[:3]
        self.assertGreater(r - b, 100)

    def test_the_map_colours_come_from_both_real_styles(self):
        colours = gate.map_colours(ROOT)
        self.assertEqual({w.split()[0] for w in colours.values()}, {'streets', 'dark'})
        self.assertIn('#14232e', colours)
        self.assertIn('#ffffff', colours)


class Contrast(unittest.TestCase):
    def check(self, *changes, backdrops=BACKDROPS):
        css = THEME
        for old, new in changes:
            self.assertIn(old, css)
            css = css.replace(old, new)
        return gate.check_glass_contrast(css, backdrops)[0]

    def test_readable_glass_passes(self):
        self.assertEqual(self.check(), [])

    def test_a_lower_alpha_fails_and_names_the_pair_and_the_place(self):
        for theme, old, new in (('light', 'float-bg: rgba(255, 255, 255, .9)', 'float-bg: rgba(255, 255, 255, .3)'),
                                ('dark', 'float-bg: rgba(16, 16, 16, .9)', 'float-bg: rgba(16, 16, 16, .3)')):
            with self.subTest(theme=theme):
                text = str(self.check((old, new)))
                self.assertIn(f'{theme}: --color-ink-2 on --glass-float-bg is ', text)
                self.assertIn('over dark background' if theme == 'light' else 'over streets roads', text)

    def test_the_overlay_glass_is_checked_too(self):
        self.assertIn('--color-ink on --glass-overlay-bg', str(self.check(('overlay-bg: rgba(16, 16, 16, .9)', 'overlay-bg: rgba(16, 16, 16, .1)'))))

    def test_a_bright_sheen_counts_against_light_text(self):
        self.assertIn('dark: ', str(self.check(('rgba(255, 255, 255, .06)', 'rgba(255, 255, 255, .6)'))))

    def test_the_saturate_filter_is_applied_to_the_map(self):
        # This olive passes as it is and fails once saturate() has brightened its green.
        css = (('float-bg: rgba(16, 16, 16, .9)', 'float-bg: rgba(16, 16, 16, 0)'), ('rgba(255, 255, 255, .06)', 'transparent'),
               ('--color-ink-2: #cccccc', '--color-ink-2: #ffffff'))
        plain = css + (('--blur-chrome: blur(22px) saturate(180%)', '--blur-chrome: blur(22px)'),)
        olive = {'#407a20': 'a park'}

        def ink(problems):
            return [p for p, _ in problems if p.startswith('dark: --color-ink on --glass-float-bg')]
        self.assertEqual(ink(self.check(*plain, backdrops=olive)), [])
        self.assertEqual(len(ink(self.check(*css, ('saturate(180%)', 'saturate(900%)'), backdrops=olive))), 1)

    def test_white_on_the_accent_fill_is_checked(self):
        self.assertIn('#ffffff on --color-maps-accent', str(self.check(('--color-maps-accent: #205040', '--color-maps-accent: #90e0c0'))))

    def test_a_missing_token_or_no_map_colours_is_a_failure(self):
        self.assertIn('--glass-sheen is not declared', str(self.check(('--glass-sheen', '--glass-shine'))))
        self.assertIn('no fill or line colour', str(self.check(backdrops={})))


class Command(unittest.TestCase):
    def test_phase2_reads_the_package_it_is_given(self):
        with tempfile.TemporaryDirectory() as folder:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = gate.main(['phase2', '--package', folder], root=ROOT)
            self.assertEqual(code, 1)
            self.assertIn('FAIL glass_contrast', out.getvalue())
            (Path(folder) / 'src').mkdir()
            (Path(folder) / 'src/theme.css').write_text(THEME)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                gate.main(['phase2', '--package', folder], root=ROOT)
            self.assertIn('PASS glass_contrast', out.getvalue())


if __name__ == '__main__':
    unittest.main()
