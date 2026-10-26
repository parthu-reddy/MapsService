"""Executable P00 contract checks and decision examples.

These tools validate the engineering contract. They are not the application's
JWT verifier, PostGIS implementation, routing engine or production gatekeeper.
"""
from __future__ import annotations

import copy
import datetime as dt
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import re


class ContractError(ValueError):
    def __init__(self, code: str, detail: str, status: int = 422):
        self.code, self.detail, self.status = code, detail, status
        super().__init__(f'{code}: {detail}')


def strict_json(text: str):
    def pairs(values):
        result = {}
        for key, value in values:
            if key in result:
                raise ContractError('MALFORMED_REQUEST', f'duplicate JSON key {key!r}', 400)
            result[key] = value
        return result

    def constant(value):
        raise ContractError('MALFORMED_REQUEST', f'non-JSON numeric token {value}', 400)

    try:
        return json.loads(text, object_pairs_hook=pairs, parse_constant=constant,
                          parse_int=Decimal, parse_float=Decimal)
    except (json.JSONDecodeError, RecursionError, ValueError) as exc:
        if isinstance(exc, ContractError):
            raise
        raise ContractError('MALFORMED_REQUEST', 'invalid or excessively nested JSON', 400) from exc


def load_contracts(root: Path) -> dict:
    return {path.name.split('.')[0]: json.loads(path.read_text())
            for path in sorted((root / 'config/contracts').glob('*.v1.json'))}


def graph_errors(tasks: list[dict]) -> list[str]:
    errors = []
    by_id = {row['id']: row for row in tasks}
    if len(by_id) != len(tasks):
        errors.append('duplicate work-package ID')
    active, visited = [], set()

    def visit(identifier):
        if identifier in active:
            errors.append('cycle: ' + ' -> '.join(active + [identifier]))
            return
        if identifier in visited:
            return
        active.append(identifier)
        for predecessor in by_id[identifier]['dependencies']:
            if predecessor not in by_id:
                errors.append(f'{identifier}: missing predecessor {predecessor}')
            else:
                visit(predecessor)
                if by_id[identifier]['scope'] == 'core' and by_id[predecessor]['scope'] != 'core':
                    errors.append(f'{identifier}: core depends on future {predecessor}')
        active.pop()
        visited.add(identifier)

    for identifier in by_id:
        visit(identifier)
    return errors


def validate_bundle(root: Path, bundle: dict | None = None) -> list[str]:
    bundle = load_contracts(root) if bundle is None else bundle
    errors = []
    manifest = bundle['requirements']
    requirements = manifest['requirements']
    requested = manifest['requested_features']
    if sorted(r['id'] for r in requirements) != [f'R{i:02d}' for i in range(1, 38)]:
        errors.append('R01–R37 requirement coverage differs')
    if sorted(r['id'] for r in requested) != [f'U{i:02d}' for i in range(1, 53)]:
        errors.append('U01–U52 requested-feature coverage differs')
    tracker = json.loads((root / 'docs/implementation-plan/PLAN-TRACKER.json').read_text())
    unit_ids = {u['id'] for u in tracker['implementation_units']}
    by_req = {r['id']: r for r in requirements}
    for row in requirements:
        if not row['acceptance_suite'] or not row['implementation_owner_ids'] or not set(row['implementation_owner_ids']) <= unit_ids:
            errors.append(f'{row["id"]}: missing owner or acceptance suite')
    for field, original in [('requirements', tracker['requirements']), ('requested_features', tracker['requested_feature_items'])]:
        current = {r['id']: r for r in manifest[field]}
        for row in original:
            for key, value in row.items():
                if key != 'status' and current.get(row['id'], {}).get(key) != value:
                    errors.append(f'{row["id"]}: original {key} lost or changed')
    for rid in ['R28', 'R33', 'R34', 'R35', 'R36']:
        if by_req.get(rid, {}).get('origin') != 'hosting_recommendation':
            errors.append(f'{rid}: hosting recommendation misattributed')
    if by_req.get('R20', {}).get('origin') != 'user_clarification':
        errors.append('R20: arbitrary metadata clarification lost')
    if manifest['production_ready'] is not False:
        errors.append('requirements contract cannot establish production readiness')
    for name, feature in manifest['future_capabilities'].items():
        if feature['state'] != 'not_activated' or not feature['gate']:
            errors.append(f'{name}: future activation claimed without feature evidence')
    for name, expected in manifest['source_sha256'].items():
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != expected:
            errors.append(f'{name}: original source digest differs')
    graph = bundle['task-graph']['tasks']
    errors.extend(graph_errors(graph))
    actual_graph = {w['id']: w['dependencies'] for w in tracker['work_packages']}
    if {w['id']: w['dependencies'] for w in graph} != actual_graph:
        errors.append('frozen graph differs from main plan work/dependencies')
    workload = bundle['workloads']
    if sum(workload['dynamic_mix_percent'].values()) != 100:
        errors.append('dynamic request mixture does not sum to 100%')
    if sum(workload['source_smoke_rps'].values()) != 500:
        errors.append('source smoke mixture does not sum to 500 RPS')
    operands = ['measurement_boundary', 'workload_tier', 'cache_state', 'payload',
                'machine_profile', 'client_location', 'adopted_as']
    for target in workload['latency_targets']:
        if any(not target.get(key) for key in operands) or target.get('p95_ms', 0) <= 0:
            errors.append(f'{target["id"]}: incomplete measurement operands')
    if workload['capacity_status'] != 'not_rated' or any(t['capacity_claim'] for t in workload['tiers']):
        errors.append('unmeasured capacity rating claimed')
    for blocker in bundle['blockers']['blockers']:
        if blocker['status'] == 'open' and (not blocker['affected_work_packages'] or not blocker['default']):
            errors.append(f'{blocker["id"]}: missing affected gate/default')
    return errors


def permission_decision(actor: dict, action: str, resource: dict | None = None) -> bool:
    """P00 review-table oracle; identities are already verified examples."""
    resource = resource or {}
    role = actor.get('role', 'anonymous')
    if role not in {'anonymous', 'viewer', 'unapproved', 'editor', 'publisher', 'operator'}:
        return False
    if actor.get('revoked') is True or actor.get('expired') is True:
        return False
    authenticated = bool(actor.get('id')) and actor.get('verified') is True
    if action in {'read', 'export'} and resource.get('visibility') == 'public' and resource.get('publication') == 'published':
        return True
    if not authenticated:
        return False
    if action in {'approve_editor', 'administer_sources'}:
        return role == 'operator'
    editor = role in {'editor', 'publisher'} and actor.get('approved') is True
    if action == 'create':
        return editor
    owner = resource.get('owner_id') == actor['id']
    grants = resource.get('grants', {}).get(actor['id'], [])
    if action in {'read', 'export'}:
        return owner or action in grants
    if not editor:
        return False
    if action == 'edit':
        return owner or 'edit' in grants
    if action in {'grant', 'revoke'}:
        return owner
    if action in {'publish', 'withdraw', 'approve_routing_control'}:
        return role == 'publisher' and (owner or ('publish' in grants and 'read' in grants))
    return False


def classify_relation(facts: dict) -> str:
    """Classify supplied exact fixture predicates; does not compute topology."""
    line, gap = facts['common_line_m'], facts['gap_m']
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0 for v in [line, gap]):
        raise ContractError('INVALID_FACTS', 'line/gap must be finite nonnegative metric values')
    if gap > 0 and (line > 0 or facts.get('point_contact')):
        raise ContractError('INVALID_FACTS', 'positive gap conflicts with exact contact')
    if facts.get('identical'):
        return 'IDENTICAL'
    if facts.get('contains'):
        return 'CONTAINS'
    if facts.get('within'):
        return 'WITHIN'
    if facts.get('interior_overlap'):
        return 'OVERLAP_DEFECT'
    if line > 0:
        return 'EDGE_NEIGHBOUR'
    if facts.get('point_contact'):
        return 'POINT_CONTACT'
    if 0 < gap <= 3:
        return 'PROXIMITY_DIAGNOSTIC'
    return 'DISJOINT'


def coverage_decision(*, covered: bool, matches: list[str], whole_area_covered: bool = True) -> dict:
    if not covered or not whole_area_covered:
        return {'code': 'OUT_OF_COVERAGE', 'clip': False, 'matches': []}
    unique = sorted(set(matches))
    return {'code': 'AMBIGUOUS_MATCH' if len(unique) > 1 else 'COVERED',
            'clip': False, 'matches': unique}


def limit_error(limits: dict, name: str, value: int) -> dict | None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return {'http_status': 400, 'code': 'MALFORMED_REQUEST'}
    if value <= limits['limits'][name]:
        return None
    request_byte_limits={'area_request_compressed_bytes','area_request_uncompressed_bytes','metadata_record_bytes'}
    return limits['errors']['byte_budget' if name in request_byte_limits else 'computation_budget']


def validate_metadata(text: str, bundle: dict) -> dict:
    policy = bundle['metadata']; limits = bundle['limits']
    try:
        size = len(text.encode('utf-8'))
    except UnicodeError as exc:
        raise ContractError('MALFORMED_REQUEST', 'invalid Unicode', 400) from exc
    if error := limit_error(limits, 'metadata_record_bytes', size):
        raise ContractError(error['code'], 'metadata record byte budget exceeded', error['http_status'])
    record = strict_json(text)
    if not isinstance(record, dict) or any(key not in record for key in policy['required_envelope']):
        raise ContractError('MALFORMED_REQUEST', 'missing metadata envelope', 400)
    if (record['subject_kind'] not in policy['subject_kinds']
            or any(not isinstance(record[k], str) or not record[k].strip() for k in ['subject_id','subject_revision'])
            or not isinstance(record['attributes'], dict)):
        raise ContractError('MALFORMED_REQUEST', 'invalid metadata envelope', 400)
    attributes = record['attributes']
    if error := limit_error(limits, 'metadata_top_level_fields', len(attributes)):
        raise ContractError(error['code'], 'metadata field count exceeded', error['http_status'])

    def walk(value, depth):
        if isinstance(value, (dict, list)):
            if limit_error(limits, 'metadata_nesting_depth', depth):
                raise ContractError('TOO_COMPLEX', 'metadata nesting exceeded')
            if isinstance(value, list) and limit_error(limits, 'metadata_array_items', len(value)):
                raise ContractError('TOO_COMPLEX', 'metadata array budget exceeded')
            if isinstance(value, dict):
                for key in value:
                    walk(key, depth)
            for child in value.values() if isinstance(value, dict) else value:
                walk(child, depth + 1 if isinstance(child, (dict, list)) else depth)
        elif isinstance(value, str):
            try:
                length = len(value.encode('utf-8'))
            except UnicodeError as exc:
                raise ContractError('MALFORMED_REQUEST', 'invalid Unicode', 400) from exc
            if limit_error(limits, 'metadata_string_utf8_bytes', length):
                raise ContractError('TOO_COMPLEX', 'metadata string budget exceeded')
        elif isinstance(value, Decimal):
            if (not value.is_finite() or abs(value) > Decimal('1.7976931348623157e308')
                    or (value == value.to_integral_value() and abs(value) > Decimal(9007199254740991))):
                raise ContractError('UNSAFE_NUMBER', 'unsafe numeric value; encode large identifiers as strings')

    walk(attributes, 0)
    return record


def eligible_routing_control(record: dict, *, authorised: bool, compatible: bool,
                             effective: bool, bundle: dict) -> bool:
    """Contract example only; no engine execution/compilation is implemented."""
    return (record.get('record_type') == 'routing_control'
            and record.get('kind') in bundle['metadata']['routing_controls']['supported_kinds']
            and record.get('approval') == 'approved'
            and authorised is True and compatible is True and effective is True)


def source_gate(*, acquired: bool, permission: bool, quality: bool, provenance: bool) -> dict:
    return {'production_admitted': all(v is True for v in [acquired, permission, quality, provenance]),
            'local_synthetic_allowed': True}


def safe_artifact(root: Path, name: str) -> Path:
    if not isinstance(name, str) or not name or Path(name).is_absolute() or '..' in Path(name).parts:
        raise ContractError('INVALID_EVIDENCE', 'evidence must be a project-relative path')
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ContractError('INVALID_EVIDENCE', 'evidence path escaped the workspace')
    return path


def evidence_errors(root: Path, manifest: dict, current_inputs: dict[str, str], *, digest_file=None) -> list[str]:
    # Multi-proof callers may share a stat-keyed, stability-checked observer.
    # All path, schema and digest comparisons below remain mandatory.
    if digest_file is None:
        def digest_file(path):
            with path.open('rb') as stream:
                return hashlib.file_digest(stream, 'sha256').hexdigest()
    errors = []
    required = {'schema_version','id','status','scope','command','started_at_utc','finished_at_utc','inputs_sha256','artifacts','limitations'}
    if set(manifest) != required or type(manifest.get('schema_version')) is not int or manifest['schema_version'] != 1:
        return ['manifest schema fields/version invalid']
    if (not isinstance(manifest['id'], str) or not manifest['id'].strip()
            or manifest['status'] != 'passed' or not isinstance(manifest['scope'], str) or not manifest['scope'].strip()
            or not isinstance(manifest['command'], list) or not manifest['command']
            or any(not isinstance(s, str) or not s.strip() for s in manifest['command'])
            or not isinstance(manifest['limitations'], list)
            or any(not isinstance(s, str) for s in manifest['limitations'])):
        errors.append('completion requires passed scoped evidence and an actual command')
    if (not isinstance(current_inputs, dict) or not isinstance(manifest['inputs_sha256'], dict)
            or manifest['inputs_sha256'] != current_inputs or not current_inputs):
        errors.append('stale or missing input digests')
    try:
        times = [dt.datetime.fromisoformat(manifest[key].replace('Z','+00:00')) for key in ['started_at_utc','finished_at_utc']]
        if any(t.utcoffset() != dt.timedelta(0) for t in times) or times[1] < times[0]:
            errors.append('invalid UTC evidence interval')
    except (ValueError, TypeError, AttributeError):
        errors.append('invalid UTC evidence timestamps')
    if not isinstance(manifest['artifacts'], list) or not manifest['artifacts']:
        return errors + ['missing actual artifact']
    for artifact in manifest['artifacts']:
        try:
            if not isinstance(artifact, dict) or set(artifact) != {'path','sha256'}:
                raise ContractError('INVALID_EVIDENCE','invalid artifact fields')
            path = safe_artifact(root, artifact['path'])
            if not path.is_file() or digest_file(path) != artifact['sha256']:
                errors.append('missing or changed artifact: '+artifact['path'])
        except (ContractError, OSError, TypeError, ValueError):
            errors.append('invalid evidence artifact')
    for name, digest in current_inputs.items() if isinstance(current_inputs, dict) else []:
        try:
            path = safe_artifact(root, name)
            if not re.fullmatch('[a-f0-9]{64}', digest) or not path.is_file() or digest_file(path) != digest:
                errors.append('changed actual input: '+name)
        except (ContractError, OSError, TypeError, ValueError):
            errors.append('invalid input digest/path')
    return errors


def lessons_allowed(status: str, completed_at: str | None, acceptance_passed: bool) -> bool:
    try:
        completed = dt.datetime.fromisoformat(completed_at.replace('Z','+00:00'))
        valid_time = completed.utcoffset() == dt.timedelta(0)
    except (AttributeError, TypeError, ValueError):
        valid_time = False
    return status in {'implementation_complete','locally_verified','staging_accepted','production_validated'} and valid_time and acceptance_passed is True


def resume_checkpoint(path: Path) -> dict:
    value = json.loads(path.read_text())
    required = {'schema_version','current_task_id','failed_checks','external_blockers','active_release','next_safe_action'}
    if (set(value) != required or type(value['schema_version']) is not int or value['schema_version'] != 1
            or not isinstance(value['current_task_id'], str) or not re.fullmatch(r'P\d{2}-W\d{2}', value['current_task_id'])
            or any(not isinstance(value[k], list) or any(not isinstance(s, str) for s in value[k]) for k in ['failed_checks','external_blockers'])
            or value['active_release'] is not None and not isinstance(value['active_release'], str)
            or not isinstance(value['next_safe_action'], str) or not value['next_safe_action'].strip()):
        raise ContractError('INVALID_CHECKPOINT','missing resume context')
    return copy.deepcopy(value)
