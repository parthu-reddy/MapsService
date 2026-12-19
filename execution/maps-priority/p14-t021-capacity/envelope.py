#!/usr/bin/env python3
"""P14-T021: the capacity and cost envelope, re-derived from recorded runs. Nothing is measured here.

    python3 execution/maps-priority/p14-t021-capacity/envelope.py            # print the draft, write nothing
    python3 execution/maps-priority/p14-t021-capacity/envelope.py --record   # evidence, only when every gate holds

The rating is the offer rate of a recorded run that passed for at least 30 minutes (P14-T005). A failed run, a smoke or
a calibration never raises it. Soak (P14-T007), step stress (P14-T006), build interference (P14-T018) and the scale
drill (P14-T020) are included when their manifests exist and are named as limits when they do not.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SID = 'P14-T021'
PLAN = Path('execution/maps-priority/p14-t021-capacity')
EVIDENCE = Path('evidence/P14/P14-T021')
RATED = Path('evidence/P14/P14-T005/rated-load-histograms.json')
MANIFESTS = {name: Path(f'evidence/P14/{name}/manifest.json') for name in ('P14-T004', 'P14-T005', 'P14-T006', 'P14-T007', 'P14-T018', 'P14-T020')}
BROWSER = {name: Path(f'evidence/P14/scenarios/{name}/manifest.json') for name in ('P14-T014', 'P14-T016')}
SMOKE = Path('evidence/P14/P14-T004/500rps-smoke-report.json')
WORKLOAD = Path('config/operator/production-workload.v1.json')
TARGET = Path('config/acceptance-deployment-target.json')
HOST = Path('config/deploy/oracle-staging.json')
INVENTORY = PLAN/'inventory.json'
COSTS = Path('config/operator/capacity-cost.v1.json')
RATED_SECONDS_MIN = 1800
NOT_CLAIMED = ('national dynamic capacity beyond the recorded cases', 'funded high availability', 'any rating above the rated offer rate')


def read(root, path):
    file = root/path
    return json.loads(file.read_text()) if file.is_file() else None


def passed(manifest):
    return bool(manifest) and (manifest.get('status') or manifest.get('verdict')) == 'passed'


def egress(endpoints, seconds):
    """Response body bytes per second at the rated mix: an upper bound on origin egress, derived, not measured on a NIC."""
    return sum(e['mean_bytes'] * e['offered'] for e in endpoints.values()) / seconds


BOOT_GB, DATA_GB = 47, 100  # the attached volumes; see `volumes` in build()


def cost(costs, bytes_per_second):
    """The month at the sustained rated load, or None until the operator gives a price and a budget."""
    needed = ('provided_by', 'provided_on', 'currency', 'monthly_host_price', 'monthly_budget', 'monthly_free_egress_tb',
              'monthly_egress_cap_tb', 'free_ocpu', 'free_memory_gb', 'free_block_gb')
    if not costs or any(costs.get(k) is None for k in needed):
        return None
    terabytes = bytes_per_second * 86400 * 30 / 1e12
    # The operator caps monthly egress; only what is sent beyond the provider's free allowance is priced, and a price is
    # needed only when the cap lets some of it exceed the allowance.
    sent = min(terabytes, costs['monthly_egress_cap_tb'])
    billable = max(0.0, sent - costs['monthly_free_egress_tb'])
    if billable and costs.get('monthly_egress_price_per_tb') is None:
        return None
    price = costs.get('monthly_egress_price_per_tb') or 0
    total = costs['monthly_host_price'] + billable * price
    return dict(currency=costs['currency'], host=costs['monthly_host_price'], egress_tb_upper_bound=round(terabytes, 1),
                free_egress_tb=costs['monthly_free_egress_tb'], egress_cap_tb=costs['monthly_egress_cap_tb'], egress_cap_enforced=False,
                share_of_rated_load_within_cap=round(min(1.0, costs['monthly_egress_cap_tb'] / terabytes), 3),
                free_compute=dict(ocpu=costs['free_ocpu'], memory_gb=costs['free_memory_gb'], block_gb=costs['free_block_gb']),
                billable_egress_tb=round(billable, 1), egress_price_per_tb=price, monthly_total_upper_bound=round(total, 2),
                budget=costs['monthly_budget'], within_budget=total <= costs['monthly_budget'])


def host_within_free(envelope):
    """The operator prices the host at the provider's free tier, so the host (what the rating was measured on) must fit it."""
    free, hardware = (envelope['cost'] or {}).get('free_compute'), envelope['hardware']
    return bool(free) and hardware['cpu_cores'] <= free['ocpu'] and hardware['ram_gb'] <= free['memory_gb'] and hardware['storage_gb'] <= free['block_gb']


def build(root=ROOT):
    rated = read(root, RATED)
    manifests = {k: read(root, v) for k, v in MANIFESTS.items()}
    browser = {k: read(root, v) for k, v in BROWSER.items()}
    smoke, workload, target = read(root, SMOKE), read(root, WORKLOAD), read(root, TARGET)
    host, inventory, costs = read(root, HOST), read(root, INVENTORY), read(root, COSTS)
    derived = rated['derived_from_rows']
    seconds = derived['offers'] / sum(rated['mix'].values()) - derived['warmup']['seconds']
    per_second = sum(rated['mix'].values())
    bytes_per_second = egress(derived['endpoints'], seconds)
    measured = rated['resources']['measured']
    limits = [f'{name} has no passing record' for name in ('P14-T006', 'P14-T007', 'P14-T018', 'P14-T020') if not passed(manifests[name])]
    limits += ['one virtual machine: losing it loses the service; no replica, standby or recovery time is rated',
               'the load generator ran on the served VM; client regions and the Cloudflare path were not measured under load',
               'no edge cache: the origin answered every tile', 'search database size is not recorded',
               'dynamic cases are the recorded sample; this is not an India dynamic capacity rating']
    envelope = dict(
        schema_version=1, id=SID,
        rating=dict(offers_per_second=per_second, mix=rated['mix'], seconds=seconds, actors=derived['actors'],
                    run_id=rated['run_id'], workload_sha256=rated['workload_sha256']),
        tested_above_rating=dict(offers_per_second=sum(workload['validation']['source_500_rps_smoke'].values()),
                                 verdict=(smoke or {}).get('verdict'), correct_per_second=(smoke or {}).get('derived_from_rows', {}).get('rates', {}).get('correct_per_s')),
        headroom=dict(host_busy_pct=measured['host']['busy_pct'], mem_available_min_bytes=measured['mem_available_min'],
                      saturation='measured by P14-T006' if passed(manifests['P14-T006']) else 'not measured'),
        hardware=dict(cpu_cores=target['cpu_cores'], ram_gb=target['ram_gb'], architecture=host['docker_apt']['architecture'],
                      volumes='47 GB boot plus 100 GB data volume (the 200 GB target disk is not what is attached)', storage_gb=BOOT_GB + DATA_GB),
        regions=dict(host='Oracle Cloud, Maps tenancy in region HYD (VM region not separately recorded)', clients='not measured'),
        data=inventory['datasets'],
        availability=dict(instances_per_service=1, funded_high_availability=False,
                          failure_reserve='none: there is no second host to fail over to'),
        egress=dict(body_bytes_per_second=round(bytes_per_second), basis='mean response body bytes x offers, derived from the rated run'),
        browser={k: passed(v) for k, v in browser.items()},
        cost=cost(costs, bytes_per_second),
        limits=limits, not_claimed=list(NOT_CLAIMED),
        sources={str(p): hashlib.sha256((root/p).read_bytes()).hexdigest()
                 for p in [RATED, SMOKE, WORKLOAD, TARGET, HOST, INVENTORY, COSTS, *MANIFESTS.values(), *BROWSER.values()] if (root/p).is_file()},
        production_ready=False)
    return envelope, manifests, rated, seconds, (root/WORKLOAD)


def gates(envelope, manifests, rated, seconds, workload_path):
    return {
        'g1_rating_from_a_passed_full_run': passed(manifests['P14-T005']) and seconds >= RATED_SECONDS_MIN and
            rated['workload_sha256'] == hashlib.sha256(workload_path.read_bytes()).hexdigest(),
        'g2_rating_is_not_above_the_passed_mix': envelope['rating']['offers_per_second'] == sum(rated['mix'].values()),
        'g3_names_hardware_regions_data_mix_availability_limits': all(envelope[k] for k in ('hardware', 'regions', 'data', 'availability', 'limits')) and
            bool(envelope['rating']['mix']),
        'g4_browser_measurements_present': bool(envelope['browser']) and all(envelope['browser'].values()),
        'g5_storage_measurements_present': any(d['bytes'] for d in envelope['data']),
        'g6_operator_price_and_budget_provided': envelope['cost'] is not None,
        'g7_within_budget': bool(envelope['cost']) and envelope['cost']['within_budget'],
        'g8_host_within_the_free_limits_the_price_assumes': host_within_free(envelope),
        'g8_no_funded_ha_claim': envelope['availability']['funded_high_availability'] is False,
    }


def main(argv, root=ROOT):
    envelope, manifests, rated, seconds, workload = build(root)
    results = gates(envelope, manifests, rated, seconds, workload)
    failed = sorted(k for k, v in results.items() if not v)
    print(json.dumps(dict(verdict='blocked' if failed else 'passed', failed_gates=failed, envelope=envelope), indent=1))
    if '--record' in argv and not failed:
        (root/EVIDENCE).mkdir(parents=True, exist_ok=True)
        data = json.dumps(dict(envelope, gates=results), indent=1, sort_keys=True).encode() + b'\n'
        (root/EVIDENCE/'capacity-cost-envelope.json').write_bytes(data)
        (root/EVIDENCE/'envelope-judgement.json').write_text(json.dumps(dict(scenario_id=SID, verdict='passed', files={'capacity-cost-envelope.json': hashlib.sha256(data).hexdigest()},
                                                                  sources=envelope['sources']), indent=1, sort_keys=True) + '\n')
    return 2 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
