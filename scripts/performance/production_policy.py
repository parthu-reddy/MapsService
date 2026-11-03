#!/usr/bin/env python3
"""Validate delegated production targets; this never awards a capacity rating."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import secrets
import time

ROOT = Path(__file__).resolve().parents[2]
POLICY = 'config/operator/production-workload.v1.json'
WORKLOAD = 'config/contracts/workloads.v1.json'
TARGET = 'config/acceptance-deployment-target.json'


def positive(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def validate_policy(policy, workloads, target):
    errors = []
    try:
        if policy['status'] != 'adopted_target_unrated' or policy['validation']['capacity_rated'] is not False or policy['validation']['production_ready'] is not False:
            errors.append('unmeasured_rating_claim')
        if policy['provisioning_authorized'] is not False or policy['budget_approved'] is not False:
            errors.append('unauthorized_provisioning_or_budget')
        tier = next(t for t in workloads['tiers'] if t['id'] == policy['workload']['tier'])
        for key in ['dynamic_rps', 'logical_tile_rps']:
            if policy['workload'][key] != tier[key] or not positive(policy['workload'][key]):
                errors.append('workload_target_drift')
        if policy['workload']['concurrent_interactive_sessions'] != tier['concurrent_sessions']:
            errors.append('session_target_drift')
        mix = policy['workload']['dynamic_mix_percent']
        if mix != workloads['dynamic_mix_percent'] or sum(mix.values()) != 100:
            errors.append('operation_mix_drift')
        expected = {k: policy['workload']['dynamic_rps'] * fraction / 100 for k, fraction in mix.items()}
        if policy['workload']['dynamic_operation_rps'] != expected:
            errors.append('operation_rate_mismatch')
        for key in ['cpu_cores', 'ram_gb', 'disk_gb']:
            if policy['environment'][key] != target[key]:
                errors.append('deployment_target_drift')
        isolation = policy['build_isolation']
        if not positive(isolation['p95_increase_fraction_max']) or isolation['p95_increase_fraction_max'] > .20:
            errors.append('interference_limit_relaxed')
        if not isolation['absolute_latency_targets'] or isolation['correctness_acl_errors_max'] != 0 or isolation['acknowledged_writes_lost_max'] != 0 or isolation['normal_traffic_429_max'] != 0 or isolation['automatic_candidate_retries'] != 0:
            errors.append('safety_invariant_relaxed')
        if isolation['unexpected_5xx_timeout_fraction_max_exclusive'] != workloads['additional_targets']['dynamic_5xx_timeout_fraction_max_exclusive']:
            errors.append('error_budget_drift')
        bounds = isolation['same_host_eligibility']
        maxima = dict(builder_cpu_max=1, builder_memory_gib_max=4, builder_scratch_gib_max=20, serving_resource_utilization_fraction_max=.70)
        if any(not positive(bounds[k]) or bounds[k] > maximum for k, maximum in maxima.items()) or not positive(bounds['free_disk_fraction_min']) or bounds['free_disk_fraction_min'] < .20:
            errors.append('build_resource_reserve_relaxed')
        if policy['validation']['rated_minutes'] < 30 or policy['validation']['soak_hours'] < 8 or policy['validation']['source_500_rps_smoke'] != workloads['source_smoke_rps']:
            errors.append('mandatory_load_gate_relaxed')
        if workloads['capacity_status'] != 'not_rated' or not policy['authority']['user_instruction']:
            errors.append('authority_or_capacity_state_invalid')
    except (KeyError, TypeError, ValueError, StopIteration):
        errors.append('invalid_policy_document')
    return sorted(set(errors))


def interference_decision(baseline_p95, loaded_p95, absolute_p95_limits, max_increase=.20, *, correct=True):
    """Each endpoint must meet both relative interference and absolute limits."""
    reasons = []
    if not baseline_p95 or set(baseline_p95) != set(loaded_p95) or set(baseline_p95) != set(absolute_p95_limits):
        reasons.append('incomplete_endpoint_population')
    elif not positive(max_increase) or max_increase > .20 or any(not positive(v) for values in [baseline_p95, loaded_p95, absolute_p95_limits] for v in values.values()):
        reasons.append('invalid_measurement_operand')
    else:
        if any(loaded_p95[k] > baseline_p95[k] * (1 + max_increase) for k in baseline_p95):
            reasons.append('relative_interference_exceeded')
        if any(loaded_p95[k] > absolute_p95_limits[k] for k in baseline_p95):
            reasons.append('absolute_latency_exceeded')
    if correct is not True:
        reasons.append('correctness_or_acl_failure')
    return dict(eligible=not reasons, reasons=reasons, capacity_rated=False, production_ready=False)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    started=time.monotonic();run_id=secrets.token_hex(16);stage='input';inputs={}
    try:
        output = args.output.resolve(); output.relative_to(ROOT/'evidence')
        if output.exists(): raise ValueError('output_already_exists')
        inputs = {n: hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in [POLICY, WORKLOAD, TARGET, str(Path(__file__).relative_to(ROOT))]}
        policy, workloads, target = [json.loads((ROOT/n).read_text()) for n in [POLICY, WORKLOAD, TARGET]]
        stage='validation';errors = validate_policy(policy, workloads, target)
        if policy['references'] != {n: inputs[n] for n in [WORKLOAD, TARGET]}:
            errors.append('source_contract_hash_drift')
        result = dict(status='failed' if errors else 'passed', errors=errors, scope='Adopted production acceptance target validation only. No load execution, capacity rating, launch, source admission or Java acceptance.',
                      operator_workload_input='provided_by_explicit_user_delegation', capacity_rated=False, production_ready=False, inputs_sha256=inputs,
                      operation='production_workload_policy',stage=stage,run_id=run_id,duration_seconds=time.monotonic()-started,error_kind='invalid_policy' if errors else 'none')
        output.parent.mkdir(parents=True, exist_ok=True); output.write_text(json.dumps(result, indent=2)+'\n')
        print(json.dumps(dict(status=result['status'], output=str(output.relative_to(ROOT)), errors=errors, operation=result['operation'],stage=stage,run_id=run_id,duration_seconds=result['duration_seconds'],error_kind=result['error_kind'])))
        return bool(errors)
    except (OSError,ValueError,KeyError,TypeError):
        print(json.dumps(dict(status='failed',errors=['policy_input_or_output_unavailable'],operation='production_workload_policy',stage=stage,run_id=run_id,duration_seconds=time.monotonic()-started,error_kind='policy_input_or_output_unavailable',production_ready=False)))
        return 1


if __name__ == '__main__': raise SystemExit(main())
