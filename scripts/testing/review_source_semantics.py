#!/usr/bin/env python3
"""Retain the original four-topic semantics review without promoting underlying features."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts/testing'), str(ROOT / 'scripts/implementation')]
from audit_prerequisites import ObservedFiles
from review_maps_core import audit_manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    out.relative_to(ROOT)
    out.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    now = lambda:dt.datetime.now(dt.timezone.utc).isoformat()
    sha = lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    names = ['Self-Hosted Maps Server Prompt.md', 'maps-deep-research-report.md',
        'docs/implementation-plan/01-SOURCE-REVIEW.md', 'docs/implementation-plan/03-DATA-AND-GEOSPATIAL.md',
        'docs/implementation-plan/06-DECISIONS-RISKS-ESTIMATES.md',
        'docs/implementation-plan/09-REQUESTED-FEATURE-CHECKLIST.md',
        'docs/implementation-plan/16-ACCEPTANCE-SCOPE-AND-DEPLOYMENT.md',
        'docs/architecture/0005-workload-and-limits.md', 'config/contracts/workloads.v1.json',
        'docs/implementation-plan/PLAN-TRACKER.json', 'execution/STATE.json',
        'phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/checklist.md',
        'phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/source-review-2026-10-19.md',
        'phased-plan/05_MetadataAndSavedRoutes/OG23_TypedRoutingControls/implementation.md',
        'evidence/P04/postal-source-runs/20261026T021923.422764Z/report.json',
        'evidence/acceptance/next18/20261030T040914.109098Z/resume/20261030T084837.089030Z/HANDOFF.md']
    names.append(str(Path(__file__).relative_to(ROOT)))
    files = ObservedFiles(ROOT)
    report = dict(status='running', operation='source_semantics_review', stage='four_topic_audit',
        run_id=out.name, started_at_utc=now(), errors=[], inputs_sha256={}, production_ready=False)
    try:
        report['stage'] = 'source_snapshots'
        # Preserve the reviewed version of mutable state/documents before later acceptance updates.
        snapshots = {}
        for name in names:
            path = ROOT / name
            digest = files.sha(name)
            target = out / 'sources' / (name + '.snapshot')
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(path.read_bytes())
            if sha(target) != digest:
                raise ValueError('unstable_source')
            snapshots[name] = dict(path=str(target.relative_to(ROOT)), sha256=digest)
            report['inputs_sha256'][str(target.relative_to(ROOT))] = digest
        report['inputs_sha256'][str(Path(__file__).relative_to(ROOT))] = sha(Path(__file__))
        for name in ['scripts/testing/audit_prerequisites.py', 'scripts/implementation/review_maps_core.py']:
            report['inputs_sha256'][name] = files.sha(name)
        state = json.loads((ROOT / 'execution/STATE.json').read_text())
        workload = json.loads((ROOT / 'config/contracts/workloads.v1.json').read_text())
        report['stage'] = 'original_workload_contract'
        targets = {r['id']:r['source_stretch_ms'] for r in workload['latency_targets'] if 'source_stretch_ms' in r}
        original_targets = dict(immutable_tile_hit=10, dynamic_public_mvt=50, postal_neighbours=5, short_route=100)
        if any(targets.get(name) != value for name, value in original_targets.items()) or workload['status'] != 'adopted_engineering_defaults_unrated' or any(t['capacity_claim'] for t in workload['tiers']):
            raise ValueError('original_performance_targets_or_rating_changed')
        pending = ['P07-T030', 'P09-T030', 'P14-T004', 'P14-T005', 'P14-T007', 'P14-T021', 'P15-T022']
        report['stage'] = 'underlying_open_obligations'
        if any(state['scenarios'].get(i, {}).get('status') == 'passed' for i in pending):
            raise ValueError('underlying_open_feature_requires_new_review')
        gates = ['G-POSTAL-SOURCE', 'G-DATA-RIGHTS', 'G-COVERAGE-SOURCE', 'G-DEM-SOURCE', 'G-PRODUCTION-WORKLOAD-BUDGET']
        if any(state['external_gates'][g]['status'] != 'open' for g in gates):
            raise ValueError('source_or_rating_gate_requires_new_review')
        proofs = {}
        report['stage'] = 'selected_proof_integrity'
        for identity in ['P07-T005', 'P07-T006', 'P07-T007', 'P10-T050', 'XC-T027']:
            record = state['scenarios'][identity]
            path = record['evidence_path']
            manifest = json.loads((ROOT / path).read_text())
            if record['status'] != 'passed' or audit_manifest(files, manifest):
                raise ValueError('invalid_selected_prerequisite')
            proofs[identity] = dict(path=path, sha256=files.sha(path), scope=manifest['scope'],
                limitations=manifest['limitations'], result='Existing scoped proof bytes audited; no native/browser rerun.')
        csv = 'phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/resources/5c2f62fe-5afa-4119-a499-fec9d604d5bd.csv'
        report['stage'] = 'source_inventory'
        source = json.loads((ROOT / 'evidence/P04/postal-source-runs/20261026T021923.422764Z/report.json').read_text())
        if files.sha(csv) != source['inputs_sha256'][csv] or source['independent_oracle'] != dict(
                selected_pins=['212108','242021','243727','243751','335073','509129','799156','799157','799281'],
                directory_rows=165627, offices=81, boundaries=9, source_geometry_and_properties_preserved=True, all_office_statuses_unknown=True):
            raise ValueError('source_inventory_changed')
        report['inputs_sha256'][csv] = files.sha(csv)
        topics = [
            dict(id='adjacency_vs_proximity', owners=['OG11','OG12','OG31'],
                original='Original postal request combines exact shared borders, corner distinctions and a 3m gap/overlap fallback (source lines39-45,293-330).',
                decision='C06/C07 and U16-U19 explicitly propose exact neighbours/common-line metres plus separately labelled near-contact diagnostics. The proposal is visible; a combined tolerance-neighbour interpretation is not user-approved by a passing exact-topology fixture.',
                actual='Existing P07-T005/T006/T007 and XC-T027 scoped topology/diagnostic proofs are hash-audited. Actual India boundary/coverage source acceptance P07-T030 remains pending.',
                disposition='Exact and near-contact meanings remain separate. India/source-dependent acceptance and any semantic approval remain open; no requested fallback disappears as a completed feature.'),
            dict(id='partial_routing_controls', owners=['OG14','OG23','OG31'],
                original='Original profile, avoidance and metadata-related route customisation is retained as R37/U39; arbitrary descriptive fields cannot silently execute as routing policy.',
                decision='U39 and X10 require actual pre-pathfinding native effects; unsupported required controls remain feasibility blockers. Source-grounded legality and profile/time/graph certification remain mandatory.',
                actual='P10-T050 scoped native strongest-preference/hard-legality proof is hash-audited. Current owning records keep matching_with_active_controls=false; timed routing remains unavailable and isochrone control support is bounded/inactive. Actual source corpus P09-T030 is pending.',
                disposition='No generic all-control/Java/source/India claim. Unsupported active-control map matching, full protected product integration and future source-dependent activation remain visibly unfinished.'),
            dict(id='original_performance_goals', owners=['OG28','OG32'],
                original='Original cached-tile10ms/dynamic-MVT50ms/adjacency5ms/routing100ms values and 500rps mixture remain distinct from engineering p95/p99 proposals.',
                decision='U44 and ADR0005 explicitly preserve original stretch values; adopted_engineering_defaults_unrated and every tier capacity_claim=false remain verified.',
                actual='Neither new benchmark diagnostics nor current local backup RPO establishes rated Maps capacity. Existing measured viewport frame p95=83.4/116.7ms does not meet the33ms reference in its recorded software-rendered fixture. Rated/soak/cost scenarios remain pending.',
                disposition='No summary percentile, tiny fixture or lower engineering goal satisfies the original target. Missing operands, admitted workload, regional deployment/operator budget and full affected server/client measurements stay open.'),
            dict(id='dataset_counts', owners=['OG02','OG06','OG11','OG31'],
                original='Original19312postalpolygons and namedBengaluruneighbours are snapshot claims, not universal coverage invariants.',
                decision='C02/U14 require source/release identity and separate feature/PIN/part/office counts. Received data and source admission are separate.',
                actual='Existing full read-only inventory records19312features and19312distinctPINs in each originalGeoJSON,21204polygonparts,514holes and3340177coordinatepositions. The separately hash-verified CSV inventory is165627officerows/19586validPINs. Selected inactive native proof covers9boundaries/14parts/81offices, not national acceptance. All figures name different measured units/scopes.',
                disposition='19,312 matching a historical source claim does not prove complete, current, topologically valid or legally admitted India coverage. Actual source/rights/coverage/DEM gates remain open; supplied uploads are not requested again.'),
        ]
        report.update(status='passed', topics=topics, selected_proofs=proofs, reviewed_sources=snapshots,
            underlying_pending_original_ids=pending, open_gate_statuses={g:state['external_gates'][g]['status'] for g in gates},
            original_performance_stretch_ms=targets,
            scope='Complete original P15-T029 four-topic source-semantics review only. It records unmet requirements and proposed amendments; it is not full P15-W07/dossier/feature, source, Java, capacity or production acceptance.')
        if files.stable_errors():
            raise ValueError('source_changed_during_review')
        report['stage'] = 'review_complete'
    except (KeyError, ValueError, OSError, TypeError) as exc:
        report['status'] = 'failed'
        causes = {'unstable_source', 'original_performance_targets_or_rating_changed',
                  'underlying_open_feature_requires_new_review', 'source_or_rating_gate_requires_new_review',
                  'invalid_selected_prerequisite', 'source_inventory_changed', 'source_changed_during_review'}
        report['errors'].append(str(exc) if type(exc) is ValueError and str(exc) in causes else 'source_or_evidence_review_failed')
    report.update(finished_at_utc=now(), duration_seconds=time.monotonic() - started,
        error_kind='none' if report['status'] == 'passed' else 'source_or_evidence_review_failed',
        artifacts_sha256={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file()})
    (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(status=report['status'], evidence=str(out.relative_to(ROOT)), errors=report['errors'])))
    return report['status'] != 'passed'


if __name__ == '__main__':
    raise SystemExit(main())
