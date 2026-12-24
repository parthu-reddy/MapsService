"""What the reviewers of recorded runs share: the full CI run, one test of a browser run, and the page's allowed traffic."""
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/dev'))
_spec = importlib.util.spec_from_file_location('maps_ci', ROOT / 'scripts/dev/ci.py')
ci = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ci)

GRAPHICS_GROWTH = 64 * 1024 * 1024


def full_ci(data):
    """Every stage of ci.py ran, in its order, and passed. A --group run is not a full one."""
    assert data['group'] is None, 'ci_group_only'
    assert [c['stage'] for c in data['commands']] == list(ci.STAGES), 'ci_stages'
    assert all(c['exit_code'] == 0 and not c['timed_out'] for c in data['commands']), 'ci_stage_failed'


def stage_output(report, data, stage):
    """The output file of one stage; ci.py names it by the stage's number in that run."""
    return Path(report).with_name(str([c['stage'] for c in data['commands']].index(stage)) + '.stdout')


def go_passes(report, data):
    rows = [json.loads(line) for line in stage_output(report, data, 'go-race').read_text().splitlines() if line.startswith('{')]
    return {row['Test'] for row in rows if row.get('Action') == 'pass' and 'Test' in row}


def passed_test(report, project, title):
    """The named test ran exactly once in this browser and passed, whatever else the run held."""
    def specs(suite):
        return [*suite.get('specs', []), *[s for nested in suite.get('suites', []) for s in specs(nested)]]
    raw = json.loads(Path(report).with_name('playwright.json').read_text())
    found = [t for s in specs(raw) if s['title'] == title for t in s['tests'] if t['projectName'] == project]
    assert len(found) == 1, f'test_count:{project}:{title}'
    assert [r['status'] for r in found[0]['results']] == ['passed'], f'test_not_passed:{project}:{title}'


def written(report, project, name):
    """The one file of this name that a test wrote in this browser."""
    paths = [p for p in Path(report).parent.rglob(name) if p.parent.name.endswith('-' + project)]
    assert len(paths) == 1, f'packet_count:{project}:{name}'
    return json.loads(paths[0].read_text())


def session_requests(requests):
    """The rule of flows.spec.ts: no write but the area import, and every saved-route read in the cycles follows its own session poll."""
    assert not [r for r in requests if r['method'] in ('POST', 'PUT', 'PATCH', 'DELETE') and '/area-editor/import' not in r['url']], 'unexpected_write'
    in_hand = 0
    for r in requests:
        if r['url'].endswith('/api/v1/auth/session'):
            in_hand = min(2, in_hand + 1)
        elif r['method'] == 'GET' and '/api/v1/saved-routes/' in r['url']:
            assert r['cycle'] < 0 or in_hand > 0, 'saved_route_read_without_poll'
            in_hand = max(0, in_hand - 1)


def graphics_growth(samples):
    """retainedGrowth of retained.ts: the median growth per cycle over every pair of readings, times the cycles between first and last."""
    readings = [(s['cycle'], s['gpu_process_footprint_bytes']) for s in samples]
    assert len(readings) >= 6 and all(b > 0 for _, b in readings) and all(x[0] < y[0] for x, y in zip(readings, readings[1:])), 'graphics_readings'
    rates = sorted((b[1] - a[1]) / (b[0] - a[0]) for i, a in enumerate(readings) for b in readings[i + 1:])
    half = len(rates) // 2
    return (rates[half] if len(rates) % 2 else (rates[half - 1] + rates[half]) / 2) * (readings[-1][0] - readings[0][0])


def selection_reads(p):
    """The rule of route-selection.spec.ts: one read per selection; each further one is a session poll checking the loaded route."""
    assert len(p['reads']) >= 4 and len(p['reads']) - 4 <= p['polls'], 'selection_reads'
    for row in p['rows']:
        assert row['reads'] >= 1 and row['reads'] - 1 <= row['polls'] + 1, 'selection_reads_in_cycle'
