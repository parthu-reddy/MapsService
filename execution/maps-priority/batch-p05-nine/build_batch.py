#!/usr/bin/env python3
"""Freeze the nine-procedure P05 delivery batch into execution/CURRENT-BATCH.json.

Reads the frozen baseline ledger and the plan tracker; never edits ledger status.
Run once at preflight. Re-running is safe while the frozen baseline is unchanged.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASELINE = 'execution/maps-priority/baseline-2bef195e/CURRENT-LEDGER.json'
LEDGER = 'execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json'
TRACKER = 'docs/implementation-plan/PLAN-TRACKER.json'
SHARED = ('Shared controls: make delivery-test (pinned Keycloak HTTPS BFF + least-privilege PostGIS) signs in anonymous, '
          'viewer, editor A, editor B, MFA publisher and separately revoked viewer and issues a scoped jobs:execute machine '
          'credential, with public, A-private and explicitly granted records.')
JAVA = ('Java/Go composition: owned maps-review-pnine stack (IdentityService 0a22ab27, ApiGateway 9dfb3140, branch-built Go '
        'edge) issues ordinary OTP sessions for viewer, editor A, editor B and a revoked user, an approved separate publisher '
        'account, and a real scoped machine credential row that the person ingress must refuse.')
COMMAND = ('python3 .tools/p05-review/run.py runs one owned stack and two pinned Chromium runs of '
           'tests/e2e/maps-live/p05-authorization.spec.ts via scripts/e2e/maps_session.py; make delivery-test supplies the shared controls.')

MAPPING = {
    'P05-T001': {
        'steps:0': 'Anonymous context reads the real public map, public tile and PIN fixtures through ingress within the documented quota, then submits an otherwise valid area create without identity.',
        'expected:0': 'Public reads 200 with no private bytes; anonymous create 401; independently counted spatial.area_records, spatial.permission_events and platform outbox rows unchanged; an authorized create with the same payload succeeds as a positive control.',
    },
    'P05-T003': {
        'steps:0': 'Editor A PUTs their own area with the current If-Match, Origin, CSRF and Idempotency-Key; editor B PUTs A\'s ID with B\'s own valid session, CSRF and the current revision.',
        'expected:0': 'A gets 200 and revision 2; B gets the documented non-disclosing 404 equal to an unknown ID; stored name/geometry/revision still equal A\'s committed update and no permission/outbox/area event was attributed to B.',
    },
    'P05-T010': {
        'steps:0': 'Capture the pre-login __Host-maps-login- cookie, sign in with OTP, inspect the rotated __Host-maps- cookie attributes, replay the pre-login cookie from a separate jar, read with the post-login cookie, log out and replay that exact captured cookie.',
        'expected:0': 'Pre-login identifier is removed and refused after login; post-login cookie is Secure, HttpOnly, SameSite=Strict, host-only, path /; it reads 200 before logout and is refused 401 on protected reads and writes after logout. Redacted cookie fingerprints only.',
    },
    'P05-T012': {
        'steps:0': 'With a current editor cookie, send an otherwise valid area create with missing CSRF, a foreign CSRF from another actor, and a hostile Origin with the correct CSRF; then the same-origin valid proof.',
        'expected:0': 'All three CSRF attempts 403 with no persisted area/outbox/audit change; same-origin control 200 and exactly one new row; real browser cross-origin fetch blocked by the Gateway origin enforcement.',
    },
    'P05-T014': {
        'steps:0': 'Editor B requests A\'s private area ID and an unknown UUID across /api/v1/areas/{id}, /api/v1/resources/{id}, history and export; A reads the same ID successfully.',
        'expected:0': 'Identical status, Cache-Control and normalized safe error body (request correlation removed); neither contains A\'s geometry, attributes, owner subject, revision or history.',
    },
    'P05-T015': {
        'steps:0': 'A\'s private polygon lies inside independently computed tile 14/11723/7596; A decodes the MVT; B and anonymous request the API tile, the overlay tile and public tiles with forged role/owner query and headers; probe Martin catalogue and guessed sources from inside the owned network and through ingress.',
        'expected:0': 'A\'s decoded tile contains the expected ID and geometry; B/anonymous decoded outputs contain no private ID or properties; Martin catalogue lists only the public allowlist and guessed private source paths 404; ingress does not route Martin.',
    },
    'P05-T017': {
        'steps:0': 'A creates revisions 1-3 and an export job artefact; B requests history, export document and job download ungranted; A grants B; B captures successful export/history/job URLs; A revokes; B replays those exact URLs with the same session and conditional/cache headers.',
        'expected:0': 'Ungranted and post-revoke replays are non-disclosing 404 with private no-store; no historical name, attribute or geometry canary and no stale artefact bytes are returned; the owner still reads them.',
    },
    'P05-T021': {
        'steps:0': 'A grants B read; B warms resource document, resource tile, private search and history; A revokes through the owner mutation route; the committed authorization epoch is read independently from spatial.permission_events; B immediately repeats all four reads with conditional requests.',
        'expected:0': 'Direct document/tile/history reads 404 without bytes, search omits the item, owner retains 200, and the new epoch equals the grant epoch + 1.',
    },
    'P05-T025': {
        'steps:0': 'With healthy protected access and the independent public client rendered, pause the owned Identity container, record the edge validation cache policy, issue a fresh protected read and independent public asset requests, then resume.',
        'expected:0': 'Protected read fails closed (503 AUTHORITY_UNAVAILABLE, no private bytes, not anonymous 200/401-public), public tiles/style/assets still render, recovery returns 200 for the same session, and owned fixture cleanup is verified.',
    },
}
PRECONDITION_EXTRA = {
    'P05-T001': 'Anonymous requests use the real public map tile/style routes and the synthetic PIN route through ingress.',
    'P05-T003': 'Editor A owns the area; no grant to B exists (independently checked in spatial.resource_grants).',
    'P05-T010': 'Pre-login cookie and post-login cookie are captured by Playwright in separate jars; values stay in memory.',
    'P05-T012': 'Current editor cookie, foreign CSRF from a second editor, hostile same-site origin page.',
    'P05-T014': 'B has no grant on A\'s private area; unknown ID shares the UUID format.',
    'P05-T015': 'Private polygon intersects one independently computed z14 tile; B has no grant.',
    'P05-T017': 'A-private area with three revisions and a completed export job artefact.',
    'P05-T021': 'B granted read/export through the owner route, then all four read paths warmed.',
    'P05-T025': 'Owned review Identity container pausable; edge has no positive validation cache for protected authority.',
}


def procedure_hash(procedure):
    raw = json.dumps(procedure, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def main():
    baseline_bytes = (ROOT/BASELINE).read_bytes()
    baseline = json.loads(baseline_bytes)
    tracker = {row['id']: row for row in json.loads((ROOT/TRACKER).read_text())['work_packages']}
    rows = {row['scenario_id']: row for row in baseline['rows']}
    targets = []
    for scenario, steps in MAPPING.items():
        row = rows[scenario]
        original = row['original_procedure']
        assert row['status'] != 'passed', scenario
        mapping = {
            'preconditions:0': {'remaining_checks': [SHARED, JAVA]},
            'preconditions:1': {'remaining_checks': [PRECONDITION_EXTRA[scenario]]},
            'preconditions:2': {'remaining_checks': [COMMAND]},
        }
        for key, text in steps.items():
            mapping[key] = {'remaining_checks': [text]}
        keys = {kind+':'+str(i) for kind in ['preconditions', 'steps', 'expected'] for i in range(len(original[kind]))}
        assert set(mapping) == keys, (scenario, keys ^ set(mapping))
        targets.append({
            'scenario_id': scenario,
            'owner': row['owner'],
            'original_procedure': original,
            'original_procedure_sha256': procedure_hash(original),
            'dependencies': {wid: tracker[wid]['dependencies'] for wid in original['work_package_ids']},
            'implementation_scope': [
                'Add the original assertion to tests/e2e/maps-live/p05-authorization.spec.ts against actual ingress and fix any Go edge, Gateway or browser defect it exposes.',
                'Record the composition that proves each criterion; reuse the shared delivery fixture for MFA publisher and machine controls.',
            ],
            'acceptance_mapping': mapping,
            'remaining_work': [steps['steps:0'], steps['expected:0']],
            'existing_evidence': {'existing_test_keys': row['existing_test_keys'], 'inherited_gap': row['inherited_gap']},
            'supporting_reports': [],
        })
    plan = {
        'schema_version': 1,
        'batch_id': 'maps-p05-nine-after-pr18',
        'status': 'unfinished',
        'ledger_path': LEDGER,
        'tracker_path': TRACKER,
        'baseline_ledger': {'path': BASELINE, 'sha256': hashlib.sha256(baseline_bytes).hexdigest()},
        'baseline_counts': {key: baseline[key] for key in ['current_passed', 'new_passed', 'remaining']},
        'baseline_main': '2bef195e53be641d21b78fec78767ae53757cd34',
        'previous_batch': {'plan': 'execution/maps-priority/batch-seven/CURRENT-BATCH.json',
                           'checkpoint': 'execution/maps-priority/batch-seven/CHECKPOINT.json',
                           'open_targets': ['XC-T021'],
                           'note': 'XC-T021 stays open; its delegated worker contract belongs with P05-T018/T019/T020.'},
        'verification': {'heavy_concurrency': 1, 'shared_gates': 'once_after_related_changes'},
        'review': 'execution/maps-priority/batch-p05-nine/PREFLIGHT.md',
        'targets': targets,
    }
    (ROOT/'execution/CURRENT-BATCH.json').write_text(json.dumps(plan, indent=1, ensure_ascii=False)+'\n')
    print('targets', [t['scenario_id'] for t in targets])


if __name__ == '__main__':
    main()
