#!/usr/bin/env python3
"""Review complete local search-ambiguity and compressed-input procedures.

This verifies retained execution and all declared bytes, never changes scenario
status and never claims Java ingress, source admission or other batch targets.
"""
import argparse
import datetime as dt
import json
from pathlib import Path
import time

from audit_prerequisites import ObservedFiles

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--search', required=True)
    parser.add_argument('--compression', required=True)
    parser.add_argument('--cache', help='Actual Valkey outage, native metadata authority and reduced-pool report')
    parser.add_argument('--outbox', help='Native metadata worker crash/reverse-delivery report')
    parser.add_argument('--security-inventory')
    parser.add_argument('--ingestion')
    parser.add_argument('--metadata-browser')
    parser.add_argument('--ci')
    parser.add_argument('--external-test-identity', action='append', default=[], help='Exact historical external test bytes plus a fresh byte-identical owning executable')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.relative_to(ROOT / 'evidence')
    output.mkdir(parents=True, exist_ok=False)
    files = ObservedFiles(ROOT)
    accepted = {}
    identities = {}
    for identity_path in args.external_test_identity:
        identity = json.loads(files.path(identity_path).read_text())
        identities[identity['native_report']] = (identity_path, identity)
    started = time.monotonic()
    stage = 'report_closure'

    def read(name):
        if name in accepted:
            return accepted[name]
        path = files.path(name)
        path.relative_to(ROOT / 'evidence')
        data = json.loads(path.read_text())
        assert (data.get('status') == 'passed' or data.get('passed') is True or str(data.get('outcome','')).startswith('passed_')) and not data.get('errors'), 'report_not_passed'
        inputs = dict(data['inputs_sha256'])
        artifacts = {name: files.sha(name)}
        for key, digest in list(inputs.items()):
            if files.sha(key) == digest:
                continue
            assert name in identities and key in {'internal/areas/compressed_native_integration_test.go', 'internal/postal/cache_native_integration_test.go', 'internal/metadata/native_integration_test.go', 'internal/metadata/outbox_crash_native_integration_test.go'}, 'input_drift:' + key
            identity_path, identity = identities[name]
            assert identity['status'] == 'passed' and not identity['errors']
            for identity_input, expected in identity.get('inputs_sha256', {}).items():
                assert files.sha(identity_input) == expected, 'identity_input_changed:' + identity_input
            inputs.update(identity.get('inputs_sha256', {}))
            assert identity['native_report'] == name
            assert identity['current_sha256'] == identity['executed_sha256']
            binary_names = {'routing.test', 'discovery.test', 'areas.test', 'postal.test'}
            binaries = data.get('binary_sha256', data.get('binaries_sha256', {}))
            assert identity['executed_sha256'] in {h for k,h in binaries.items() if k in binary_names}
            if 'changed_external_tests' in identity:
                item = identity['changed_external_tests'][key]
                historical = item['historical_source']
                assert item['current_sha256'] == files.sha(key) and item['sha256'] == digest
            else:
                assert identity['changed_external_test'] == key
                historical = identity['historical_source']
            assert files.sha(historical) == digest
            inputs[key] = files.sha(key)
            inputs[historical] = digest
            artifacts[identity_path] = files.sha(identity_path)
            identity_dir = files.path(identity_path).parent
            for item, expected in identity['artifacts_sha256'].items():
                relative = str((identity_dir / item).relative_to(ROOT))
                assert files.sha(relative) == expected
                artifacts[relative] = expected
        for key, digest in data['artifacts_sha256'].items():
            relative = str((path.parent / key).resolve().relative_to(ROOT))
            assert files.sha(relative) == digest, 'artifact_drift:' + relative
            artifacts[relative] = digest
        runtime = ROOT / data.get('runtime_directory', '.')
        for group in ['retained_files_sha256', 'candidate_files_sha256']:
            for key, digest in data.get(group, {}).items():
                relative = str((runtime / key).resolve().relative_to(ROOT))
                assert files.sha(relative) == digest, 'retained_artifact_drift:' + relative
                artifacts[relative] = digest
        children = [data.get('routing_report'), data.get('browser_report'), *data.get('browser_reports', [])]
        for child in filter(None, children):
            child = child if child.endswith('/report.json') else child + '/report.json'
            part = read(child)
            inputs.update(part['inputs'])
            artifacts.update(part['artifacts'])
        if data.get('stats'):
            stats = data['stats']
            assert stats['expected'] > 0 and all(stats[k] == 0 for k in ['unexpected', 'skipped', 'flaky']), 'browser_not_complete'
        result = dict(data=data, inputs=inputs, artifacts=artifacts)
        accepted[name] = result
        return result

    try:
        search = read(args.search)
        compression = read(args.compression)
        stage = 'search_criteria'
        assert 'EnglishSameNameStateAndTypoUncertainty' in search['data']['cases_passed']
        observations = json.loads((ROOT / args.search).with_name('results').joinpath('same-name-policy.json').read_text())
        assert len(observations) == 4
        for row in observations:
            page = row['response']
            assert page['ranking_policy'] == 'english-source-one-edit-v1'
            assert page['interpretation']['ambiguity'] == 'not_resolved'
            assert page['interpretation']['confidence'] == 'unassessed'
            assert page['interpretation']['address_verified'] is False
            assert [f['id'] for f in page['features'][:len(row['expected_prefix'])]] == row['expected_prefix']
        route = accepted[search['data']['routing_report']]
        assert len(route['data']['browser_reports']) == 2
        for child in route['data']['browser_reports']:
            browser = accepted[child]
            assert browser['data']['stats']['expected'] == 1
            packets = list((ROOT / child).parent.rglob('same-name-browser.json'))
            assert len(packets) == 1
            assert len(json.loads(packets[0].read_text())) == 5
        stage = 'compression_criteria'
        assert compression['data']['restart_recovery_passed']
        assert 'CompressedIngressAndDirectServiceBeforeIdentitySQL' in compression['data']['revision_cases_passed']
        packet = json.loads((ROOT / args.compression).with_name('results').joinpath('compressed-ingress.json').read_text())
        assert packet['expanded_bytes'] == packet['limit_bytes'] + 1 == 10000001
        assert packet['compressed_bytes'] * 100 < packet['limit_bytes']
        assert packet['state_before'] == packet['state_after'] and len(packet['state_before']) == 6
        assert packet['identity_calls'] == packet['sql_acquires_delta'] == 0
        assert packet['final_heap_bytes'] <= packet['warmed_heap_bytes'] + packet['retained_heap_bound_bytes']
        rows = packet['observations']
        dimensions = {(r['round'], r['transport'], r['path'], r['chunked']) for r in rows}
        assert len(rows) == len(dimensions) == 48
        assert {r['transport'] for r in rows} == {'direct', 'ingress'}
        assert {r['round'] for r in rows} == {0, 1, 2}
        assert len({r['path'] for r in rows}) == 4
        assert all(r['status'] == 413 and len(r['request_id']) == 32 for r in rows)
        assert len({r['request_id'] for r in rows}) == 48
        parts = [('P11-T010', search), ('XC-T011', compression)]
        if args.cache:
            stage = 'cache_criteria'
            cache = read(args.cache)
            packet = json.loads((ROOT / args.cache).with_name('results').joinpath('cache-authority.json').read_text())
            assert packet['authority_epoch'] >= 3 and packet['post_revoke_denials'] == 32
            assert packet['concurrent_private_readers'] == 8 and packet['postal_live_arrivals'] > 1
            assert packet['private_cache_policy'] == 'private, no-store'
            assert packet['pool_acquired'] == 0 and packet['pool_total'] <= packet['pool_max'] == 2
            burst = json.loads((ROOT / args.cache).with_name('results').joinpath('cold-burst.json').read_text())
            assert burst['pool_limit'] == 2 and burst['final_acquired'] == 0
            assert burst['statuses']['200'] > 0 and burst['statuses']['503'] > 0
            assert len(burst['arrivals']) == 20
            assert all(row['status'] in [200,503] and row['correlated'] and row['elapsed_ms'] <= 3500 for row in burst['arrivals'])
            parts.append(('P15-T017', cache))
        if args.outbox:
            stage = 'outbox_criteria'
            outbox = read(args.outbox)
            assert 'OutboxWorkerCrashReverseDeliveryAndCurrentWithdrawal' in outbox['data']['integration_cases_passed']
            packet = json.loads((ROOT / args.outbox).with_name('outbox-crash.json').read_text())
            assert packet['worker_killed_after_effect_before_ack'] and packet['backlog'] == 0
            assert packet['durable_effects'] == 2 and packet['public_visible'] is False
            assert packet['final_revision'] == packet['expected_withdrawn_revision'] == 4
            assert packet['failed_attempts_visible'] == 1
            assert packet['user_state_before_replay'] == packet['user_state_after_replay'], 'duplicate_domain_effect'
            events = packet['source_events']
            assert len(events) >= 4 and packet['reverse_deliveries'] == 3 * len(events)
            assert {event['revision'] for event in events} == {1,2,3,4}
            assert packet['dead_letter_policy'].startswith('No automatic dead letter or retry loop;')
            parts.append(('XC-T004', outbox))
        if args.security_inventory:
            stage = 'enabled_input_security_criteria'
            assert args.ingestion and args.metadata_browser and args.ci, 'missing_security_proofs'
            inventory = json.loads(files.path(args.security_inventory).read_text())
            assert inventory['status'] == 'reviewed' and len(inventory['surfaces']) == 8
            for key, expected in inventory['inputs_sha256'].items():
                assert files.sha(key) == expected, 'inventory_input_changed:' + key
            for row in inventory['surfaces']:
                assert row['enabled_policy'] and row['existing_test'] and all(key in inventory['inputs_sha256'] for key in row['paths'])
            ingestion = read(args.ingestion)
            assert {'P04T004DisabledArchivesAndNoRemoteFetch', 'P04T003CompressedAndAcquiredBoundaries', 'P04T002MalformedAndAtomicRollback'} <= set(ingestion['data']['cases_passed'])
            editor = read(args.metadata_browser)
            child = accepted[editor['data']['browser_report']]
            assert child['data']['stats']['expected'] == 1
            browser_raw = json.loads((ROOT / editor['data']['browser_report']).with_name('playwright.json').read_text())
            def browser_specs(suite):
                return [*suite.get('specs', []), *[spec for nested in suite.get('suites', []) for spec in browser_specs(nested)]]
            specs = browser_specs(browser_raw)
            assert len(specs) == 1 and specs[0]['title'] == 'arbitrary metadata round trips exact values and remains inert across save reload and close', 'wrong_stored_content_journey'
            assert specs[0]['ok'] and all(result['status'] == 'passed' for test in specs[0]['tests'] for result in test['results']), 'stored_content_journey_not_passed'
            ci = read(args.ci)
            assert len(ci['data']['commands']) == 14 and all(row['exit_code'] == 0 for row in ci['data']['commands'])
            unit_log = (ROOT / ci['data'].get('original_ci', args.ci)).with_name('9.stdout')
            passed = {row.get('Test') for line in unit_log.read_text().splitlines() if line.startswith('{') for row in [json.loads(line)] if row.get('Action') == 'pass'}
            assert {'TestAreaAbuseBeforeNativeWorkOverHTTP', 'TestAssetHTTPConditionalCORSAndDeniedPaths', 'TestAssetManifestAndURLGuards', 'TestAnalysisStrictRequestsAndBudgetBeforeDependencyWork', 'TestResourcesRequireExplicitTrustedComposition', 'TestOptionalTypedTemplatesAndNoCoercion'} <= passed
            inputs = dict(inventory['inputs_sha256'])
            inputs[args.security_inventory] = files.sha(args.security_inventory)
            artifacts = {args.security_inventory: files.sha(args.security_inventory)}
            for part in [ingestion, editor, compression, search, ci]:
                inputs.update(part['inputs']); artifacts.update(part['artifacts'])
            parts.append(('P15-T006', dict(inputs=inputs, artifacts=artifacts)))
        stage = 'proof_output'
        assert not files.stable_errors(), 'files_changed_during_review'
        for identity, part in parts:
            inputs = dict(part['inputs'])
            inputs[str(Path(__file__).relative_to(ROOT))] = files.sha(str(Path(__file__).relative_to(ROOT)))
            data = dict(status='passed', errors=[], scenario_id=identity, inputs_sha256=inputs,
                        artifacts=[dict(path=n, sha256=h) for n, h in sorted(part['artifacts'].items())],
                        scope='Complete declared isolated Go/native/browser procedure; no Java ingress, source/India, rated deployment or production claim.', production_ready=False)
            (output / (identity + '.json')).write_text(json.dumps(data, indent=2) + '\n')
        result = dict(status='passed', errors=[], scenario_ids=[identity for identity,_ in parts], batch_complete=False, production_ready=False)
    except (OSError, ValueError, AssertionError, KeyError, TypeError) as error:
        result = dict(status='failed', errors=[type(error).__name__ + ':' + str(error)], stage=stage, batch_complete=False, production_ready=False)
    result.update(operation='search_compression_review', run_id=output.name, created_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), duration_seconds=time.monotonic()-started)
    (output / 'report.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))
    return result['status'] != 'passed'


if __name__ == '__main__':
    raise SystemExit(main())
