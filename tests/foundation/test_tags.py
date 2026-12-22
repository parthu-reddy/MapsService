"""Every browser test has feature tags, the tags cover what the test really does, and a change chooses the right tests."""
import contextlib
import io
import re
import shlex
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/e2e'))
import tags  # noqa: E402

# Words on a feature's own controls or addresses. A test that uses them must carry the tag, or a change to that feature would skip it.
MARKERS = {
    'areas': r"[Oo]pen area studio|'Area studio'|'Private areas'|Saved area revision|Load selected area|/area-editor/",
    'postal': r"Explore PIN boundary|'Postal (status|explorer)'|Postal page count|'Indian PIN'",
    'search': r"'Search places'|'Search status'|'Location search'|Selected search detail",
    'routes': r"'Calculate directions'|'Directions status'|Selected route summary|Load saved route|Saved route identity",
    'roads': r"Open road selector|Road catalogue|Road start percent",
    'metadata': r"New metadata record|'Metadata editor'|Inspect matching metadata|Load metadata record",
    'terrain': r"'Hillshade'",
    'session': r"name: ?'Sign (in|out)'|/auth/session",
    'links': r"Create public view link|Public view link",
    'location': r"'Locate me'",
}
TITLE = r'''^\s*(?:for\s*\(.*?\)\s*)?test(?:\.(?:only|skip|fixme|fail|slow))?\(\s*(['"`])(.*?)\1'''


def titles(text):
    return [title for _, title in re.findall(TITLE, text, re.M)]


def used(text):
    """The features whose own controls a piece of test code uses."""
    return {feature for feature, marker in MARKERS.items() if re.search(marker, text)}


def used_by_test(text):
    """Title -> features, following the file's own top-level helpers."""
    blocks = re.split(r'^(?=(?:export )?(?:async )?(?:function|const|test|for)\b)', text, flags=re.M)
    named = {found[1]: block for block in blocks if (found := re.match(r'(?:export )?(?:async )?(?:function|const) (\w+)', block))}

    def reach(block, seen):
        found = used(block)
        for name in set(re.findall(r'\b(\w+)\b', block)) & set(named)-seen-{'test'}:
            seen.add(name)
            found |= reach(named[name], seen)
        return found
    return {titles(block)[0]: reach(block, set()) for block in blocks if titles(block)}


class Tags(unittest.TestCase):
    def specs(self):
        return {str(path.relative_to(tags.E2E)).removesuffix('.spec.ts'): path.read_text() for path in sorted(tags.E2E.rglob('*.spec.ts'))
                if 'node_modules' not in path.parts and path.parts[len(tags.E2E.parts)] != tags.LIVE}

    def test_a_browser_test_cannot_be_added_without_tags(self):
        specs = self.specs()
        self.assertEqual(set(tags.SPECS), set(specs), 'give every spec its features in SPECS in scripts/e2e/tags.py')
        for spec, has in tags.SPECS.items():
            if isinstance(has, dict):
                found = titles(specs[spec])
                self.assertTrue(found, spec)
                for title in found:
                    self.assertEqual(sum(title.startswith(start) for start in has), 1, f'{spec}: {title}')
                for start in has:
                    self.assertTrue(any(title.startswith(start) for title in found), f'{spec}: no test begins with {start!r}')
        for test, features in tags.tests().items():
            self.assertTrue(features, test)

    def test_the_tags_cover_the_controls_a_test_uses(self):
        for spec, text in self.specs().items():
            has = tags.SPECS[spec]
            if isinstance(has, dict):
                for title, features in used_by_test(text).items():
                    own, = (value for start, value in has.items() if title.startswith(start))
                    with self.subTest(spec=spec, title=title):
                        self.assertLessEqual(features, own)
            else:
                with self.subTest(spec=spec):
                    self.assertLessEqual(used(text), has)

    def test_every_marker_is_still_in_some_test(self):
        everything = '\n'.join(path.read_text() for path in tags.E2E.rglob('*.spec.ts') if 'node_modules' not in path.parts)
        self.assertEqual(used(everything), set(MARKERS))

    def test_owned_patterns_still_match_files(self):
        """A renamed folder must not silently stop choosing its tag."""
        tracked = [str(path.relative_to(ROOT)) for folder in ('apps/web/src', 'internal') for path in (ROOT/folder).rglob('*') if path.is_file()]
        for pattern, tag in tags.OWNED:
            self.assertTrue(any(map(pattern.match, tracked)), tag)


class Selection(unittest.TestCase):
    def chosen(self, *paths):
        chosen, shared = tags.affected(paths)
        self.assertIsNone(shared)
        return {spec for spec, _ in chosen}

    def test_a_change_to_a_test_or_its_helper_chooses_only_what_uses_it(self):
        self.assertEqual(self.chosen('tests/e2e/search/search.spec.ts'), {'search/search'})
        self.assertEqual(self.chosen('tests/e2e/workflows/retained.ts'), {'workflows/flows', 'workflows/route-selection'})
        self.assertEqual(self.chosen('tests/e2e/areas/drawing.ts'), {'areas/studio', 'areapublication/publication', 'compatibility/client', 'privateareas/overlays', 'savedareas/saved'})
        self.assertEqual(self.chosen('tests/e2e/voiceover/area.json'), {'voiceover/fixture', 'voiceover/journeys'})
        self.assertEqual(self.chosen('tests/e2e/workflows.config.ts'), {'workflows/flows', 'workflows/route-selection', 'workflows/browser-profile'})

    def test_a_feature_change_chooses_the_tests_with_its_tag(self):
        self.assertEqual(self.chosen('internal/terrain/a.go'), {'terrain/terrain'})
        self.assertEqual(self.chosen('apps/web/src/roads/RoadPanel.tsx'), {'private-projections/projections', 'roads/selection'})
        chosen, _ = tags.affected(['internal/postal/a.go'])
        self.assertIn((tags.WORKFLOWS, 'PIN boundary and corner filter'), chosen)
        self.assertNotIn((tags.WORKFLOWS, 'long session retains saved route'), chosen)
        self.assertEqual(self.chosen('docs/a.md', 'internal/roads/store_test.go', 'tests/foundation/test_tags.py'), set())

    def test_a_change_to_a_runner_chooses_the_suites_it_runs(self):
        self.assertEqual({spec.split('/')[0] for spec in self.chosen(tags.METADATA_PROBE)}, {'compatibility', 'metadata', 'voiceover', 'workflows'})
        self.assertEqual({spec.split('/')[0] for spec in self.chosen('scripts/mapexperience/probe.py')},
                         {'areapublication', 'areas', 'compatibility', 'mapexperience', 'metadata', 'postalexplorer', 'privateareas', 'roads', 'savedareas', 'terrain', 'voiceover', 'workflows'})
        self.assertEqual({spec.split('/')[0] for spec in self.chosen('scripts/compatibility/voiceover.py')}, {'voiceover'})
        self.assertEqual(self.chosen('scripts/e2e/review_stack.py', 'scripts/e2e/tags.py'), set())

    def test_shared_or_unknown_files_choose_everything(self):
        for path in ('tests/e2e/recording.ts', 'tests/e2e/serve-workspace.mjs', 'tests/e2e/session-app/index.html', 'tests/e2e/package.json', 'apps/web/src/map/Workspace.tsx', 'internal/brand-new/a.go', 'go.mod'):
            self.assertEqual(tags.affected(['internal/terrain/a.go', path]), (list(tags.tests()), path), path)

    def test_a_helper_that_a_suite_set_up_also_uses_is_shared(self):
        helper = tags.E2E/'both.ts'
        with patch.object(tags, 'imports', return_value={tags.E2E/'areas.config.ts': {helper}, tags.E2E/'search/search.spec.ts': {helper}}):
            self.assertIsNone(tags.specs_of('tests/e2e/both.ts'))

    def test_the_printed_command_runs_exactly_the_chosen_tests(self):
        chosen, _ = tags.affected(['internal/postal/a.go'])
        command = shlex.split(tags.commands(chosen)['workflows'])
        pattern = re.compile(command[command.index('--grep')+1])
        text = (tags.E2E/'workflows').glob('*.spec.ts')
        self.assertEqual({title for path in text for title in titles(path.read_text()) if pattern.search(title)},
                         {'PIN boundary and corner filter remain release bound through style and public link reload',
                          'cold warm viewports and neighbour route edit journeys retain network CPU measurements'})

    def test_the_spoken_journeys_are_never_suggested_as_a_command(self):
        for paths in (['tests/e2e/voiceover/journeys.spec.ts'], ['internal/postal/a.go'], ['go.mod']):
            chosen, _ = tags.affected(paths)
            self.assertEqual(tags.commands(chosen)['voiceover'], 'python3 scripts/compatibility/voiceover.py check', paths)

    def test_every_command_names_a_script_that_exists(self):
        for suite, command in tags.RUN.items():
            self.assertTrue((ROOT/command.split()[0]).is_file(), suite)
            self.assertTrue(any(spec.startswith(suite+'/') for spec in tags.SPECS), suite)

    def test_the_command_line_names_tests_and_commands(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            tags.main(['--tag', 'terrain'])
        self.assertIn('scripts/mapexperience/probe.py --terrain', out.getvalue())
        self.assertIn('review_stack.py run --tag terrain', out.getvalue())


if __name__ == '__main__':
    unittest.main()
