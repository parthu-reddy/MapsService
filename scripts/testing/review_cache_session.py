#!/usr/bin/env python3
"""Review original bounded cache/session procedures from actual native/browser runs."""
import argparse
import datetime as dt
import json
import math
from pathlib import Path
import time

from audit_prerequisites import ObservedFiles

ROOT = Path(__file__).resolve().parents[2]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--cache', required=True)
    ap.add_argument('--browser', action='append', required=True)
    ap.add_argument('--selection-browser', action='append', required=True)
    ap.add_argument('--ci', required=True)
    ap.add_argument('--default-build', required=True)
    ap.add_argument('--output', type=Path, required=True)
    a = ap.parse_args()
    out = a.output.resolve()
    out.relative_to(ROOT / 'evidence')
    out.mkdir(parents=True, exist_ok=False)
    files, visited = ObservedFiles(ROOT), {}
    start, stage = time.monotonic(), 'closure'

    def read(name):
        if name in visited:
            return visited[name]
        path = files.path(name)
        path.relative_to(ROOT / 'evidence')
        data = json.loads(path.read_text())
        assert (data.get('status') == 'passed' or data.get('passed') is True) and not data.get('errors'), 'nonpassing_report:' + name
        inputs = dict(data['inputs_sha256'])
        artifacts = {name: files.sha(name)}
        for key, digest in inputs.items():
            assert files.sha(key) == digest, 'input_changed:' + key
        for key, digest in data['artifacts_sha256'].items():
            key = str((path.parent / key).resolve().relative_to(ROOT))
            assert files.sha(key) == digest, 'artifact_changed:' + key
            artifacts[key] = digest
        for child in filter(None, [data.get('browser_report'), *data.get('browser_reports', [])]):
            child = child if child.endswith('/report.json') else child + '/report.json'
            part = read(child)
            inputs.update(part['inputs']); artifacts.update(part['artifacts'])
        if data.get('stats'):
            assert data['stats']['expected'] > 0 and all(data['stats'][k] == 0 for k in ['unexpected', 'skipped', 'flaky']), 'incomplete_browser'
        result = dict(data=data, inputs=inputs, artifacts=artifacts)
        visited[name] = result
        return result

    def packet(report, pattern):
        paths = list((ROOT / report).parent.rglob(pattern))
        assert len(paths) == 1, 'packet_count:' + pattern
        return json.loads(paths[0].read_text())

    try:
        cache, ci = read(a.cache), read(a.ci)
        assert len(ci['data']['commands']) == 14 and all(x['exit_code'] == 0 for x in ci['data']['commands']), 'shared_ci_incomplete'
        assert 'scripts/dev/maplibre-assets.mjs' in ci['inputs'], 'missing_build_plugin_identity'
        # Retained output of the ordinary CI build, before later fixture builds.
        default = read(a.default_build)
        assert default['data']['ci_report'] == a.ci
        bundles = [ROOT / k for k in default['artifacts'] if k.endswith('.js')]
        assert bundles and all('__mapsResourceSnapshot' not in p.read_text() for p in bundles), 'default_build_exposes_observer'
        stage = 'cache_criteria'
        assert 'SeededColdWarmHotspotGeographicDistributions' in cache['data']['cases_passed']
        p = packet(a.cache, 'cache-variants.json')
        assert p['seed'] == 14003 and p['capacity_rated'] is False
        corpus = p['corpus']
        assert len(corpus) == 12 and len({x['Path'] for x in corpus}) == 12
        assert {tuple(x['Location']) for x in corpus} == {(1, 1), (5, 1), (10.5, 1.5)}
        for x in corpus:
            expected = {'123456': ['234567', '567890'] if x['Corners'] else ['234567'], '234567': ['123456'], '567890': ['123456'] if x['Corners'] else []}[x['Code']]
            assert x['Expected'] == expected
        variants = p['variants']
        assert set(variants) == {'cold', 'warm', 'hotspot'}
        assert variants['cold']['sequence'] == variants['warm']['sequence']
        for name, expected_hits in [('cold', 0), ('warm', 96), ('hotspot', 84)]:
            v = variants[name]
            assert v['requests'] == v['correct'] == len(v['samples']) == len(v['sequence']) == 96
            assert v['errors'] == 0 and v['hits'] == expected_hits and v['misses'] == 96 - expected_hits
            assert v['hit_ratio'] == expected_hits / 96
            for i, sample in enumerate(v['samples']):
                assert sample['index'] == i and sample['corpus'] == v['sequence'][i]
                assert sample['status'] == 200 and sample['correct'] and sample['elapsed_us'] > 0
                assert sample['body_sha256'] == p['body_oracles'][corpus[sample['corpus']]['Path']]
            assert sum(x['cache_hit'] for x in v['samples']) == expected_hits
            latencies = sorted(x['elapsed_us'] for x in v['samples'])
            for percentile in [50, 75, 95, 99]:
                assert v['latency_us']['p' + str(percentile)] == latencies[math.ceil(percentile * 96 / 100) - 1]
            assert v['latency_us']['max'] == max(latencies)
        assert variants['hotspot']['sequence'].count(0) > 60 and set(variants['hotspot']['sequence'][:12]) == set(range(12))
        stage = 'session_criteria'
        assert len(a.browser) == 2
        parts, bases = [], set()
        for name in a.browser:
            parent = read(name)
            child_name = parent['data']['browser_report']
            browser = visited[child_name]
            b = browser['data']; bases.add(b['selection']['base'])
            assert b['selection']['projects'] == ['chromium-desktop'] and b['selection']['resource_observer'] == 'owned-test'
            assert b['stats']['expected'] == 2
            raw = json.loads((ROOT / child_name).with_name('playwright.json').read_text())

            def specs(suite):
                return suite.get('specs', []) + [s for nested in suite.get('suites', []) for s in specs(nested)]

            cases = specs(raw)
            assert {x['title'] for x in cases} == {'long session retains saved route and draft through style remount and native context recovery', 'private saved path uses current native store and survives style and reload without entering a link'}
            assert all(x['ok'] and all(len(t['results']) == 1 and t['results'][0]['status'] == 'passed' for t in x['tests']) for x in cases)
            p = packet(child_name, 'long-session-resources.json')
            assert p['cycles'] == 24 and p['native_context_losses'] == 3
            assert p['budgets'] == dict(retained_heap_growth_bytes=12582912, dom_listener_growth=20, dom_node_growth=100, map_listener_growth=4, gpu_object_growth_per_kind=8, browser_gpu_process_rss_growth_bytes=67108864)
            rows = p['samples']; assert [x['cycle'] for x in rows] == [3, 7, 11, 15, 19, 23]
            base = rows[0]
            for r in rows:
                assert r['webgl'] == r['canvases'] == len(r['maps']) == 1
                for k in ['workers', 'keydown', 'blobURLs']:
                    assert r[k] == base[k]
                for k in ['sources', 'layers']:
                    assert r['maps'][0][k] == base['maps'][0][k]
                assert r['maps'][0]['listeners'] <= base['maps'][0]['listeners'] + 4
                assert r['heap'] <= base['heap'] + 12582912
                assert r['dom']['jsEventListeners'] <= base['dom']['jsEventListeners'] + 20
                assert r['dom']['nodes'] <= base['dom']['nodes'] + 100
                assert r['gpu_process_rss_bytes'] > 0 and r['gpu_process_rss_bytes'] <= base['gpu_process_rss_bytes'] + 67108864
                for kind in ['Buffer', 'Texture', 'Program']:
                    assert r['gpu'][kind] <= base['gpu'][kind] + 8
            assert not [r for r in p['requests'] if r['method'] in ['POST', 'PUT', 'PATCH', 'DELETE'] or '/api/v1/saved-routes/' in r['url']]
            parts.append(parent)
        assert bases == {'/', '/maps-service/'}
        assert len(a.selection_browser) == 2
        bases = set()
        for name in a.selection_browser:
            parent = read(name); child_name = parent['data']['browser_report']; b = visited[child_name]['data']
            bases.add(b['selection']['base'])
            assert b['selection']['projects'] == ['chromium-desktop'] and b['selection']['resource_observer'] == 'owned-test'
            assert b['stats']['expected'] == 1
            raw = json.loads((ROOT / child_name).with_name('playwright.json').read_text()); cases = specs(raw)
            assert len(cases) == 1 and cases[0]['title'] == 'repeated saved route selection releases prior state with one request per action'
            assert cases[0]['ok'] and all(len(t['results']) == 1 and t['results'][0]['status'] == 'passed' for t in cases[0]['tests'])
            p = packet(child_name, 'route-selection-resources.json'); rows = p['rows']; base = rows[0]
            assert [r['cycle'] for r in rows] == [0, 1, 2, 3] and len(p['reads']) == 4
            assert not p['mutations'] and not p['errors'] and all(r['status'] == 200 for r in p['reads'])
            for r in rows:
                assert r['reads'] == 1 and r['maps'] == base['maps'] and len(r['maps']) == 1
                for k in ['workers', 'keydown', 'blobURLs']:
                    assert r['resources'][k] == base['resources'][k]
                assert r['resources']['webgl'] == r['resources']['canvases'] == 1
                for kind in ['Buffer', 'Texture', 'Program']:
                    assert r['resources']['gpu'][kind] <= base['resources']['gpu'][kind] + 8
                assert r['heap'] <= base['heap'] + 12582912 and r['dom']['nodes'] <= base['dom']['nodes'] + 100
                assert r['dom']['jsEventListeners'] <= base['dom']['jsEventListeners'] + 20
            parts.append(parent)
        assert bases == {'/', '/maps-service/'}
        stage = 'write_proofs'
        common_inputs = dict(ci['inputs'])
        common_inputs[str(Path(__file__).relative_to(ROOT))] = files.sha(str(Path(__file__).relative_to(ROOT)))
        for cid, selected in [('P14-T003', [cache]), ('P14-T016', parts)]:
            inputs, artifacts = dict(common_inputs), {**ci['artifacts'], **default['artifacts']}
            for part in selected:
                inputs.update(part['inputs']); artifacts.update(part['artifacts'])
            proof = dict(status='passed', errors=[], scenario_id=cid, inputs_sha256=inputs, artifacts=[dict(path=n, sha256=h) for n, h in sorted(artifacts.items())], scope='Complete original declared local fixture procedure, not Java integration, physical VRAM/eight-hour soak, source/India admission, rated capacity or production acceptance.', production_ready=False)
            (out / (cid + '.json')).write_text(json.dumps(proof, indent=2) + '\n')
        assert not files.stable_errors(), 'files_changed_during_review'
        result = dict(status='passed', errors=[], scenario_ids=['P14-T003', 'P14-T016'], production_ready=False)
    except (OSError, ValueError, AssertionError, KeyError, TypeError) as e:
        result = dict(status='failed', errors=[type(e).__name__ + ':' + str(e)], stage=stage, production_ready=False)
    result.update(operation='cache_session_review', run_id=out.name, created_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), duration_seconds=time.monotonic() - start)
    (out / 'report.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))
    return result['status'] != 'passed'


if __name__ == '__main__':
    raise SystemExit(main())
