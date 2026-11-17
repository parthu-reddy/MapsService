#!/usr/bin/env python3
"""Freeze the P10-T025 delivery batch into execution/CURRENT-BATCH.json.

Reads the frozen baseline ledger and the plan tracker; never edits ledger status.
The outgoing P05 batch plan is preserved at batch-p05-nine/CURRENT-BATCH.json.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
# The ledger bytes are unchanged since 2bef195e: PR #19's review kept 426/87/81.
BASELINE = 'execution/maps-priority/baseline-2bef195e/CURRENT-LEDGER.json'
LEDGER = 'execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json'
TRACKER = 'docs/implementation-plan/PLAN-TRACKER.json'
MAIN = 'b195ce6e227419c2c0015215400973b7bc5a9be4'
SCENARIO = 'P10-T025'
STACK = ('Owned maps-review-pten Java/Go composition through Caddy https://maps-review.test: IdentityService 0a22ab27 and '
         'ApiGateway 9dfb3140 (JARs e8462ad9/acc09b09, each repository\'s Dockerfile), and Go edge, public, routing (maps-graph) '
         'and discovery binaries built from this branch over recorded engine bases; PostGIS, Martin and native routing. '
         'Every actor is a real ordinary-OTP session through the Java path.')
MAPPING = {
    'preconditions:0': [
        STACK,
        'Owner (editor) creates through product routes: (a) a private area whose attributes carry a canary (map: overlay tile '
        'and resource tile; export: document export and an executed export-job artefact; history); (b) a private saved route '
        'from a real calculation with 21 path annotations carrying a canary (route: saved-route document and revision, '
        'path-revision inspection with its sealed continuation cursor, graph-pinned saved-route-roads); (c) a private road '
        'note carrying a canary on a private road section (map: section inspection and section record list; record, '
        'revision and history).',
        'Owner grants the recipient through POST /api/v1/resource-grants/{area|saved_route|metadata}/{id}. The recipient '
        'warms every representation; record exact URLs, ETags, sealed cursors, the staged selection token, path revision '
        'and graph/profile/catalogue pins, statuses and Cache-Control.',
        'Fixture rows (no product route exists): Maps actor role rows, the seed road read grant, and the recipient\'s read '
        'on the parent road section (delivery grants accept only area, saved_route and metadata). The measured grants and '
        'revocations use the owner route only.',
    ],
    'steps:0': [
        'Revocation variant: owner revokes each grant through the owner route; the committed epoch is read independently '
        'from spatial/routing resource_authorities and permission_events. Recipient immediately replays the identical '
        'requests with the same session, old If-None-Match ETags, the old sealed cursor, the same path revision and staged '
        'selection token; ungranted editor replays the recipient\'s captured URLs and cursor; anonymous and owner controls.',
        'Publication-withdrawal variant ("issue new requests as public"): publish then withdraw a metadata record and '
        'repeat anonymous/public reads. Needs an approved MFA publisher (access.allowed requires publisher && mfa; Java '
        'sessions carry mfa=false) and Gateway admission of POST /api/v1/road-metadata/records/{id}/(publish|withdraw) '
        '(absent from MapsRoutes.classify; the Go edge does not mount it either).',
    ],
    'expected:0': [
        'The first replay after each revoke response, with no wait, omits every canary and record ID or is a non-disclosing '
        '404; every warm and replay response carries private, no-store (frozen contract: no shared private response cache, '
        'grants checked every request, docs/implementation-plan/02-ARCHITECTURE-AND-CONTRACTS.md Cache and tile security).',
    ],
    'expected:1': [
        'Cross-actor: the ungranted editor replaying the recipient\'s URLs, ETags and cursor gets nothing; owner keeps 200. '
        'Old ETag replay never yields 304. Road-note history and revision, area history and saved-route revisions all '
        'recheck permission and return 404 after revoke.',
    ],
    'expected:2': [
        'Epoch rises by exactly one per revoke before projection. The same path revision, the graph-pinned saved-route-roads '
        'projection, the staged route-inspection token and the old cursor never return the private notes after revoke; '
        'the owner\'s pinned reads still succeed.',
    ],
}


def procedure_hash(procedure):
    raw = json.dumps(procedure, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def main():
    baseline_bytes = (ROOT/BASELINE).read_bytes()
    baseline = json.loads(baseline_bytes)
    assert baseline_bytes == (ROOT/LEDGER).read_bytes(), 'active ledger moved since the frozen baseline'
    tracker = {row['id']: row for row in json.loads((ROOT/TRACKER).read_text())['work_packages']}
    row = next(r for r in baseline['rows'] if r['scenario_id'] == SCENARIO)
    original = row['original_procedure']
    assert row['status'] != 'passed'
    keys = {kind+':'+str(i) for kind in ['preconditions', 'steps', 'expected'] for i in range(len(original[kind]))}
    assert set(MAPPING) == keys, keys ^ set(MAPPING)
    target = {
        'scenario_id': SCENARIO,
        'owner': row['owner'],
        'original_procedure': original,
        'original_procedure_sha256': procedure_hash(original),
        'dependencies': {wid: tracker[wid]['dependencies'] for wid in original['work_package_ids']},
        'implementation_scope': [
            'Add tests/e2e/maps-live/metadata-revocation.spec.ts against actual ingress; reuse fixtures.ts and the P11-T011/XC-T001 patterns.',
            'Trace and fix any Maps-owned Go/TypeScript defect it exposes, extending the existing Go regression suites; record Java-only gaps in docs/integration/JAVA-CHANGE-REQUIREMENTS.md.',
        ],
        'acceptance_mapping': {key: {'remaining_checks': value} for key, value in MAPPING.items()},
        'remaining_work': MAPPING['steps:0'] + MAPPING['expected:0'] + MAPPING['expected:1'] + MAPPING['expected:2'],
        'existing_evidence': {'existing_test_keys': row['existing_test_keys'], 'inherited_gap': row['inherited_gap'],
                              'reused_patterns': ['evidence/P11/P11-T011/manifest.json', 'evidence/P15/scenarios/XC-T001/manifest.json']},
        'supporting_reports': [],
    }
    plan = {
        'schema_version': 1,
        'batch_id': 'maps-p10-t025-after-pr19',
        'status': 'unfinished',
        'ledger_path': LEDGER,
        'tracker_path': TRACKER,
        'baseline_ledger': {'path': BASELINE, 'sha256': hashlib.sha256(baseline_bytes).hexdigest()},
        'baseline_counts': {key: baseline[key] for key in ['current_passed', 'new_passed', 'remaining']},
        'baseline_main': MAIN,
        'previous_batch': {'plan': 'execution/maps-priority/batch-p05-nine/CURRENT-BATCH.json',
                           'checkpoint': 'execution/maps-priority/batch-p05-nine/CHECKPOINT.json',
                           'open_targets': ['P05-T001', 'P05-T003', 'P05-T010', 'P05-T012', 'P05-T014', 'P05-T015', 'P05-T017', 'P05-T021', 'P05-T025'],
                           'note': 'The nine P05 targets stay open on the shared actor precondition (PR #19 review, CP-046).'},
        'verification': {'heavy_concurrency': 1, 'shared_gates': 'once_after_related_changes'},
        'review': 'execution/maps-priority/p10-t025/PREFLIGHT.md',
        'targets': [target],
    }
    (ROOT/'execution/CURRENT-BATCH.json').write_text(json.dumps(plan, indent=1, ensure_ascii=False)+'\n')
    print('targets', [SCENARIO])


if __name__ == '__main__':
    main()
