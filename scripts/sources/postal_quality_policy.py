#!/usr/bin/env python3
"""Produce a source-pinned inactive postal candidate with explicit exclusions.

Reuse the complete original geometry review. Never repair source geometry, admit
the source, mutate a release, or describe excluded PINs as complete coverage.
"""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[2]


class Refusal(ValueError):
    pass


def require(value, code):
    if not value:
        raise Refusal(code)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read_reference(root, reference):
    require(isinstance(reference, dict) and set(reference) == {'path', 'sha256'}, 'INVALID_REFERENCE')
    name, expected = reference['path'], reference['sha256']
    require(isinstance(name, str) and not Path(name).is_absolute() and '..' not in Path(name).parts,
            'UNSAFE_REFERENCE')
    path = root / name
    require(path.absolute() == path.resolve() and path.is_file(), 'UNSAFE_REFERENCE')
    require(isinstance(expected, str) and re.fullmatch('[a-f0-9]{64}', expected)
            and sha(path) == expected, 'REFERENCE_CHANGED')
    return path


def partition(index, overlaps, policy):
    """Keep each original range once; exclude both ends of every recorded defect."""
    require(index.get('scope') == 'unadmitted_original_postal_feature_ranges'
            and index.get('production_admitted') is False, 'ORIGINAL_INDEX_REQUIRED')
    require(policy.get('schema_version') == 1 and policy.get('action') == 'quarantine_entire_affected_pin'
            and policy.get('geometry_repair') is False and policy.get('source_admitted') is False,
            'INVALID_QUALITY_POLICY')
    require(policy.get('source_sha256') == index.get('source_sha256'), 'SOURCE_CHANGED')
    rows = index.get('rows')
    require(isinstance(rows, list) and 1 <= len(rows) <= 25000, 'INDEX_BUDGET')
    by_code = {}; end = 0
    for row in rows:
        code = row.get('postal_code')
        require(isinstance(code, str) and re.fullmatch('[1-9][0-9]{5}', code)
                and code not in by_code, 'INVALID_OR_DUPLICATE_PIN')
        require(type(row.get('offset')) is int and type(row.get('bytes')) is int
                and row['offset'] >= end and row['bytes'] > 0
                and row['offset'] + row['bytes'] <= index['source_bytes'], 'INVALID_SOURCE_RANGE')
        require(re.fullmatch('[a-f0-9]{64}', row.get('feature_sha256', '')) is not None,
                'INVALID_FEATURE_HASH')
        end = row['offset'] + row['bytes']; by_code[code] = row
    require(isinstance(overlaps, list) and 1 <= len(overlaps) <= 1000, 'DEFECT_REVIEW_REQUIRED')
    affected = set(); pairs = set()
    for defect in overlaps:
        left, right = defect.get('left'), defect.get('right')
        require(left in by_code and right in by_code and left != right, 'UNKNOWN_DEFECT_PIN')
        pair = tuple(sorted([left, right]))
        require(pair not in pairs and defect.get('relation') in
                {'AREA_OVERLAP', 'CONTAINMENT', 'IDENTICAL_GEOMETRY'}, 'INVALID_DEFECT')
        require(defect.get('source_feature_sha256') ==
                [by_code[left]['feature_sha256'], by_code[right]['feature_sha256']], 'DEFECT_SOURCE_CHANGED')
        pairs.add(pair); affected.update(pair)
    require(policy.get('quarantined_codes') == sorted(affected), 'INCOMPLETE_OR_EXTRA_QUARANTINE')
    allowed = [row for row in rows if row['postal_code'] not in affected]
    excluded = [dict(by_code[code], reason='SOURCE_INTERIOR_OVERLAP') for code in sorted(affected)]
    require(len(allowed) + len(excluded) == len(rows), 'PARTITION_INCOMPLETE')
    return allowed, excluded


def verify_candidate(candidate, index, overlaps, policy):
    allowed, excluded = partition(index, overlaps, policy)
    require(candidate.get('scope') == 'inactive_unadmitted_postal_ranges_with_quality_exclusions'
            and candidate.get('source_admitted') is False
            and candidate.get('production_ready') is False
            and candidate.get('coverage_complete') is False, 'UNSAFE_CANDIDATE_CLAIM')
    require(candidate.get('source_sha256') == index['source_sha256']
            and candidate.get('source_bytes') == index['source_bytes']
            and candidate.get('rows') == allowed and candidate.get('quarantined_rows') == excluded,
            'CANDIDATE_PARTITION_CHANGED')
    return len(allowed), len(excluded)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--policy', type=Path, required=True)
    parser.add_argument('--policy-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); started = time.monotonic()
    out = args.output.absolute()
    require(out.resolve() == out and out.is_relative_to(ROOT / 'evidence') and not out.exists(),
            'UNSAFE_OUTPUT')
    out.mkdir(parents=True)
    report = dict(status='failed', operation='postal_quality_candidate', stage='preflight',
                  run_id=out.name, errors=[], source_admitted=False, production_ready=False,
                  original_P07_T030_complete=False)
    try:
        policy_path = read_reference(ROOT, dict(path=str(args.policy), sha256=args.policy_sha256))
        policy = json.loads(policy_path.read_text())
        paths = {k:read_reference(ROOT, policy[k]) for k in ['index', 'quality_review', 'overlaps']}
        index, review, overlaps = [json.loads(paths[k].read_text()) for k in ['index','quality_review','overlaps']]
        source = read_reference(ROOT, dict(path=policy['source_path'], sha256=policy['source_sha256']))
        require(source.stat().st_size == index['source_bytes'], 'SOURCE_CHANGED')
        require(review.get('status') == 'completed_with_quality_findings' and review.get('errors') == []
                and review.get('index_ranges_complete') is True and review.get('invalid_count') == 0
                and review.get('features_checked') == len(index['rows'])
                and review.get('cross_features', {}).get('interior_overlap_pairs') == len(overlaps),
                'COMPLETE_QUALITY_REVIEW_REQUIRED')
        require(review['inputs_sha256'].get(policy['index']['path']) == policy['index']['sha256']
                and review['inputs_sha256'].get(policy['source_path']) == policy['source_sha256']
                and review['artifacts_sha256'].get('overlaps.json') == policy['overlaps']['sha256'],
                'QUALITY_REVIEW_SOURCE_CHANGED')
        allowed, excluded = partition(index, overlaps, policy)
        candidate = dict(schema_version=1, scope='inactive_unadmitted_postal_ranges_with_quality_exclusions',
                         source_sha256=index['source_sha256'], source_bytes=index['source_bytes'],
                         rows=allowed, quarantined_rows=excluded, source_admitted=False,
                         coverage_complete=False, production_ready=False,
                         restoration='Re-review exact changed original source and regenerate the complete quality evidence; no silent re-inclusion.')
        candidate_path = out/'candidate-ranges.json'
        candidate_path.write_text(json.dumps(candidate, separators=(',', ':'))+'\n')
        counts = verify_candidate(json.loads(candidate_path.read_text()), index, overlaps, policy)
        report.update(status='passed_inactive_quality_candidate', stage='complete',
                      original_features=len(index['rows']), eligible_features=counts[0],
                      quarantined_features=counts[1], quarantined_codes=policy['quarantined_codes'],
                      original_source_unchanged=sha(source) == index['source_sha256'],
                      geometry_repaired=False, active_release_changed=False,
                      scope='Exact inactive range partition only. Excluded codes are unavailable, not directory-only geometry or inferred neighbours. No original-source admission or national completeness claim.',
                      inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in
                                     [Path(__file__).resolve(),policy_path,source,*paths.values()]},
                      artifacts_sha256={candidate_path.name:sha(candidate_path)})
    except Exception as error:
        report['errors'].append(str(error) if isinstance(error, Refusal) else 'QUALITY_POLICY_UNAVAILABLE')
    report.update(elapsed_seconds=time.monotonic()-started,
                  finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    (out/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ['status','operation','stage','run_id','errors','elapsed_seconds']}))
    return report['status'] != 'passed_inactive_quality_candidate'


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Refusal as error:
        print(json.dumps(dict(operation='postal_quality_candidate', stage='preflight',
                              error_kind=str(error), status='failed')))
        raise SystemExit(1)
