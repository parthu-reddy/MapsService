"""The phase 2 gate of the shared glass kit: its CSS reader, its colour arithmetic, glass_contrast, tokens_declared,
exports_present and pin_matches. Separate from test_liquid_glass_ux.py because the fixtures are a package and its
stylesheet, not the interaction map. A fake runner stands for node and git: no node, no installed packages and no
network (CP-110)."""
import contextlib
import importlib.util
import io
import json
import subprocess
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
        self.assertIn('#141a21', colours)  # the dark map's land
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


BACKGROUNDS = ('--glass-chrome-bg', '--glass-overlay-bg', '--glass-float-bg')
LINES = ('--glass-chrome-line', '--glass-overlay-line', '--glass-float-line')


def block(rule, selectors=':root, .dark', strong=False, drop=()):
    """One opaque fallback as the theme writes it, without the declarations named in drop."""
    values = {**dict.fromkeys(BACKGROUNDS, 'var(--color-paper)'), '--glass-rim': 'none', '--glass-sheen': 'none',
              **(dict.fromkeys(LINES, 'var(--color-ink)') if strong else {})}
    body = ' '.join(f'{name}: {value};' for name, value in values.items() if name not in drop)
    return f'{rule} {{ {selectors} {{ {body} }} }}\n'


NO_FILTER = '@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px)))'
TRANSPARENCY = '@media (prefers-reduced-transparency: reduce)'
CONTRAST = '@media (prefers-contrast: more)'
FALLBACK_BLOCKS = block(NO_FILTER) + block(TRANSPARENCY) + block(CONTRAST, strong=True)
ROOT_TOKENS = '''@theme static {
  --color-paper: #ffffff; --color-ink: #000000; --color-maps-accent: #205040; --color-maps-accent-ink: #205040;
}
:root {
  --glass-chrome-bg: rgba(255,255,255,.8); --glass-overlay-bg: rgba(255,255,255,.8); --glass-float-bg: rgba(255,255,255,.8);
  --glass-chrome-line: #111111; --glass-overlay-line: #111111; --glass-float-line: #111111;
  --glass-rim: linear-gradient(red, blue); --glass-sheen: radial-gradient(red, blue); --glass-press-scale: .97;
}
'''
DARK_TOKENS = '''.dark {
  --color-paper: #101010; --color-ink: #ffffff; --color-maps-accent: #306050; --color-maps-accent-ink: #90e0c0;
  --glass-chrome-bg: rgba(0,0,0,.8); --glass-overlay-bg: rgba(0,0,0,.8); --glass-float-bg: rgba(0,0,0,.8);
  --glass-chrome-line: #eeeeee; --glass-overlay-line: #eeeeee; --glass-float-line: #eeeeee;
  --glass-rim: linear-gradient(red, blue); --glass-sheen: radial-gradient(red, blue); --glass-press-scale: .97;
}
'''
KIT = ROOT_TOKENS + DARK_TOKENS + FALLBACK_BLOCKS


class Tokens(unittest.TestCase):
    def check(self, built=KIT, source=KIT):
        with tempfile.TemporaryDirectory() as folder:
            for name, text in (('src/theme.css', source), ('dist/labouffe-ui.css', built)):
                if text is not None:
                    (Path(folder) / name).parent.mkdir(parents=True, exist_ok=True)
                    (Path(folder) / name).write_text(text)
            return str([wrong for wrong, _ in gate.check_tokens_declared(Path(folder))[0]])

    def changed(self, old, new, count=1):
        self.assertIn(old, KIT)
        return self.check(built=KIT.replace(old, new, count))

    def test_a_complete_theme_passes(self):
        self.assertEqual(self.check(), '[]')

    def test_both_stylesheets_are_read(self):
        broken = KIT.replace('--glass-press-scale', '--glass-squeeze')
        self.assertIn('src/theme.css: --glass-press-scale is not declared under :root', self.check(source=broken))
        self.assertNotIn('dist/', self.check(source=broken))
        self.assertIn('dist/labouffe-ui.css: --glass-press-scale', self.check(built=broken))
        self.assertIn('dist/labouffe-ui.css cannot be read', self.check(built=None))

    def test_every_new_token_is_needed_under_root_and_under_dark(self):
        for name in ('--glass-float-bg', '--glass-float-line', '--glass-rim', '--glass-sheen', '--glass-press-scale',
                     '--color-maps-accent', '--color-maps-accent-ink'):
            for selector, part in ((':root', ROOT_TOKENS), ('.dark', DARK_TOKENS)):
                with self.subTest(name=name, selector=selector):
                    text = self.check(built=KIT.replace(part, part.replace(f'{name}:', f'{name}-gone:')))
                    self.assertIn(f'{name} is not declared under {selector}', text)

    def test_a_conditional_declaration_does_not_count_as_declared(self):
        moved = KIT.replace(ROOT_TOKENS, f'@media print {{ {ROOT_TOKENS} }}')
        self.assertIn('--glass-press-scale is not declared under :root', self.check(built=moved))

    def test_each_fallback_is_needed(self):
        for name, one in (('no backdrop-filter', block(NO_FILTER)), ('reduced transparency', block(TRANSPARENCY)),
                          ('more contrast', block(CONTRAST, strong=True))):
            for theme in ('light', 'dark'):
                with self.subTest(name=name, theme=theme):
                    text = self.changed(one, '')
                    self.assertIn(f'{name}: --glass-float-bg is not declared for :root', text)
                    self.assertIn(f'{name}, {theme}: --glass-float-bg resolves to rgba', text)

    def test_every_glass_background_rim_and_sheen_is_needed_in_the_block(self):
        for name in (*BACKGROUNDS, '--glass-rim', '--glass-sheen'):
            with self.subTest(name=name):
                text = self.changed(block(TRANSPARENCY), block(TRANSPARENCY, drop=(name,)))
                self.assertIn(f'reduced transparency: {name} is not declared for .dark', text)
                self.assertIn(f'reduced transparency, light: {name} resolves to', text)

    def test_a_fallback_for_root_only_loses_in_a_dark_subtree(self):
        # <html class="dark"> still resolves to paper here, so only the block's own selectors can show it.
        text = self.changed(block(TRANSPARENCY), block(TRANSPARENCY, ':root'))
        self.assertIn('reduced transparency: --glass-float-bg is not declared for .dark', text)
        self.assertNotIn('resolves to', text)
        text = self.changed(block(TRANSPARENCY), block(TRANSPARENCY, '.dark'))
        self.assertIn('reduced transparency: --glass-float-bg is not declared for :root', text)

    def test_a_fallback_before_dark_loses_to_it(self):
        for name, one in (('no backdrop-filter', block(NO_FILTER)), ('reduced transparency', block(TRANSPARENCY)),
                          ('more contrast', block(CONTRAST, strong=True))):
            with self.subTest(name=name):
                early = ROOT_TOKENS + one + DARK_TOKENS + FALLBACK_BLOCKS.replace(one, '')
                text = self.check(built=early)
                self.assertIn(f'{name}, dark: --glass-float-bg resolves to rgba(0,0,0,.8)', text)
                self.assertNotIn(f'{name}, light', text)

    def test_a_translucent_or_other_colour_is_not_the_paper(self):
        for value in ('rgba(255, 255, 255, .99)', '#fefefe'):
            with self.subTest(value=value):
                text = self.changed(block(NO_FILTER), block(NO_FILTER).replace('var(--color-paper)', value, 1))
                self.assertIn(f'no backdrop-filter, light: --glass-chrome-bg resolves to {value}', text)
        see_through = KIT.replace('--color-paper: #101010', '--color-paper: rgba(16,16,16,.5)')
        self.assertIn('no backdrop-filter, dark: --glass-float-bg resolves to', self.check(built=see_through))

    def test_more_contrast_draws_every_line_in_ink(self):
        for name in LINES:
            with self.subTest(name=name):
                text = self.changed(block(CONTRAST, strong=True), block(CONTRAST, strong=True, drop=(name,)))
                self.assertIn(f'more contrast, dark: {name} resolves to #eeeeee, not the opaque --color-ink', text)

    def test_rim_and_sheen_must_be_none(self):
        text = self.changed(block(TRANSPARENCY),
                            block(TRANSPARENCY).replace('--glass-sheen: none', '--glass-sheen: radial-gradient(red, blue)'))
        self.assertIn('reduced transparency, light: --glass-sheen resolves to radial-gradient', text)


class Exports(unittest.TestCase):
    def check(self, answer, declarations=True):
        calls = []

        def run(argv, cwd, stdin=None):
            calls.append((argv, cwd))
            if isinstance(answer, BaseException):
                raise answer
            return subprocess.CompletedProcess(argv, *answer)
        with tempfile.TemporaryDirectory() as folder:
            index = Path(folder) / 'dist/index.d.ts'
            if declarations:
                index.parent.mkdir()
                index.write_text('export {};\n')
            problems = gate.check_exports_present(Path(folder), run, ROOT)[0]
            if declarations:
                self.assertEqual(calls, [(['node', 'scripts/testing/package_exports.mjs', str(index)], ROOT)])
            else:
                self.assertEqual(calls, [])
        return [wrong for wrong, _ in problems]

    def answer(self, values, types=()):
        return 0, json.dumps({'values': list(values), 'types': list(types)}), ''

    def test_every_required_value_passes(self):
        self.assertEqual(self.check(self.answer(gate.REQUIRED_EXPORTS, ['Sheet'])), [])

    def test_the_required_values_are_the_ones_phase_4_needs(self):
        self.assertEqual(set(gate.REQUIRED_EXPORTS), {
            'Sheet', 'IconButton', 'SegmentedControl', 'SearchField', 'Chip', 'ChipRow', 'ContextMenu', 'Switch', 'Tabs',
            'ToastRegion', 'Skeleton', 'ThemeToggle', 'StatusPill', 'createMapPin', 'createMapCallout',
            'createMapPopupContent', 'Surface', 'surfaceStyle', 'Button', 'Overlay', 'SignInSheet'})

    def test_a_missing_name_and_a_type_only_name_are_told_apart(self):
        values = [n for n in gate.REQUIRED_EXPORTS if n not in ('Chip', 'Sheet')]
        self.assertEqual(self.check(self.answer(values, ['Sheet'])),
                         ['Sheet is exported only as a type', 'Chip is not exported'])

    def test_a_runner_that_gives_no_list_fails(self):
        for answer, words in (((1, '', 'package_exports: does not parse'), 'exited 1: package_exports: does not parse'),
                              ((0, 'not json', ''), 'did not answer'), ((0, '[]', ''), 'did not answer'),
                              (FileNotFoundError(), 'node was not found'),
                              (subprocess.TimeoutExpired('node', 1), 'could not run')):
            with self.subTest(words=words):
                self.assertIn(words, str(self.check(answer)))

    def test_a_package_without_declarations_fails_without_running_node(self):
        self.assertIn('dist/index.d.ts does not exist', self.check(self.answer([]), declarations=False))


COMMIT = 'b' * 40
TOOL = gate.labouffe_ui()


class Pin(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.build, self.installed = self.root / 'apps/web/.labouffe-ui', self.root / 'apps/web/node_modules/@labouffe/ui'
        for tree in (self.build, self.installed):
            self.fill(tree)
        self.pin = {**TOOL.SOURCE, 'commit': COMMIT, 'version': '1.0.0', 'tree_sha256': TOOL.tree_sha256(self.build)}
        self.write_pin()

    def fill(self, tree, commit=COMMIT):
        tree.mkdir(parents=True)
        (tree / 'package.json').write_text(json.dumps({'labouffeUiCommit': commit}))

    def write_pin(self):
        (self.root / 'apps/web/labouffe-ui.pin.json').write_text(json.dumps(self.pin))

    def check(self, labouffe=None, head=(0, COMMIT + '\n', '')):
        self.calls = []

        def run(argv, cwd, stdin=None):
            self.calls.append(argv)
            if isinstance(head, BaseException):
                raise head
            return subprocess.CompletedProcess(argv, *head)
        return str([wrong for wrong, _ in gate.check_pin_matches(self.root, run, labouffe)[0]])

    def test_the_pinned_build_installed_passes_without_git(self):
        self.assertEqual(self.check(), '[]')
        self.assertEqual(self.calls, [])

    def test_a_changed_tree_fails(self):
        for tree, name in ((self.build, 'apps/web/.labouffe-ui'), (self.installed, 'apps/web/node_modules/@labouffe/ui')):
            with self.subTest(name=name):
                (tree / 'extra.js').write_text('1')
                self.assertEqual(self.check(), str([f'{name} differs from the pinned tree digest']))
                (tree / 'extra.js').unlink()

    def test_a_link_is_refused_even_to_an_identical_tree(self):
        real = self.root / 'elsewhere'
        self.installed.rename(real)
        self.installed.symlink_to(real)
        self.assertIn('@labouffe/ui is a link, not a directory', self.check())

    def test_a_missing_tree_fails(self):
        (self.build / 'package.json').unlink()
        self.build.rmdir()
        self.assertIn('apps/web/.labouffe-ui is not a directory', self.check())

    def test_the_stamped_commit_must_be_the_pins(self):
        self.pin['commit'] = 'c' * 40
        self.write_pin()
        text = self.check()
        self.assertEqual(text.count('is not stamped with the pinned commit'), 2)

    def test_an_invalid_pin_fails(self):
        for change, words in ((('commit', 'abc'), 'commit_not_full_sha'), (('repository', 'a/b'), 'source_differs')):
            with self.subTest(words=words):
                before = dict(self.pin)
                self.pin[change[0]] = change[1]
                self.write_pin()
                self.assertIn(words, self.check())
                self.pin = before
        (self.root / 'apps/web/labouffe-ui.pin.json').write_text('{')
        self.assertIn('cannot read labouffe-ui.pin.json', self.check())

    def test_the_reviewed_head_must_be_the_pin(self):
        self.assertEqual(self.check('/a/checkout'), '[]')
        self.assertEqual(self.calls, [['git', '-C', str(Path('/a/checkout').resolve()), 'rev-parse',
                                       'origin/codex/maps-production-integration']])
        self.assertIn('but the reviewed head', self.check('/a/checkout', (0, 'd' * 40 + '\n', '')))
        self.assertIn('exited 128', self.check('/a/checkout', (128, '', 'unknown revision')))
        self.assertIn('could not look up', self.check('/a/checkout', OSError('no git')))


class Command(unittest.TestCase):
    NAMES = ['tokens_declared', 'exports_present', 'pin_matches', 'glass_contrast']

    def run_phase2(self, *arguments, root=ROOT):
        def run(argv, cwd, stdin=None):
            return subprocess.CompletedProcess(argv, 1, '', 'fake')
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = gate.main(['phase2', *arguments], root=root, run=run)
        return code, out.getvalue().splitlines()

    def test_every_check_reports_one_line_in_order_and_a_crash_hides_none(self):
        with tempfile.TemporaryDirectory() as folder:
            code, lines = self.run_phase2('--package', folder)
        self.assertEqual(code, 1)
        self.assertEqual([line.split()[1].rstrip(':') for line in lines[:-1]], self.NAMES)
        self.assertEqual(lines[2], 'PASS pin_matches: skipped: --package is a development build')
        self.assertIn('the check crashed: FileNotFoundError', lines[3])

    def test_without_a_package_the_pin_is_checked_and_labouffe_reaches_it(self):
        with tempfile.TemporaryDirectory() as folder:
            code, lines = self.run_phase2('--labouffe', folder, root=Path(folder))
        self.assertEqual(code, 1)
        self.assertIn('FAIL pin_matches: ', lines[2])
        self.assertIn('cannot read labouffe-ui.pin.json', lines[2])
        seen = []
        original = gate.check_pin_matches
        gate.check_pin_matches = lambda root, run, labouffe: (seen.append(labouffe), ([], 'ok'))[1]
        self.addCleanup(setattr, gate, 'check_pin_matches', original)
        self.run_phase2('--labouffe', 'some/dir')
        self.assertEqual(seen, ['some/dir'])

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
