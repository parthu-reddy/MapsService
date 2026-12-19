"""Record the judged P14-T021 envelope in the shared acceptance records.

usage: record_envelope.py [--check]

envelope.py judges the envelope and writes capacity-cost-envelope.json and envelope-judgement.json (it never records).
This reads those (it never re-judges), writes the audited receipt evidence/P14/P14-T021/manifest.json, and updates the
ledger row and counts, execution/STATE.json and the OG28 checklist and validation status. It reuses the ledger update of
record_staging_result.py. A procedure that already has a verdict is refused. --check prints and writes nothing.
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/'scripts/implementation'), str(ROOT/'execution/maps-priority')]
import record_staging_result as shared  # noqa: E402
from review_maps_core import Files, audit_manifest  # noqa: E402

SID = 'P14-T021'
EVIDENCE = Path('evidence/P14')/SID
ENVELOPE, JUDGEMENT = EVIDENCE/'capacity-cost-envelope.json', EVIDENCE/'envelope-judgement.json'
SCOPE = ('Envelope derived from recorded runs, not re-measured: the rated 220 offers/s mix of P14-T005, its host headroom, the response bytes it '
         'sent, the data inventory and the operator\'s costs. Names hardware, regions, data size, mix, availability and limits, and claims no '
         'high availability or autoscaled capacity.')
CHECKLIST_OLD = '- [ ] `' + SID + '` —'


def sha(path):
    return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()


def main(*flags):
    assert flags in ((), ('--check',)), __doc__
    envelope, judged = json.loads((ROOT/ENVELOPE).read_text()), json.loads((ROOT/JUDGEMENT).read_text())
    assert judged['scenario_id'] == SID and judged['verdict'] == 'passed' and all(envelope['gates'].values()), 'envelope not passed'
    assert judged['files']['capacity-cost-envelope.json'] == sha(ENVELOPE), 'envelope changed since it was judged'
    cost = envelope['cost']
    limitations = [
        f"The USD {cost['monthly_total_upper_bound']} cost holds only while egress stays within the {cost['egress_cap_tb']} TB a month free allowance, "
        f"{cost['share_of_rated_load_within_cap']:.1%} of the rated load sustained ({cost['egress_tb_upper_bound']} TB). The cap is an operating limit nothing enforces.",
        f"The host is checked against the operator-stated free limits ({cost['free_compute']['ocpu']} OCPUs, {cost['free_compute']['memory_gb']} GB). "
        "Oracle's Always Free page says 2 OCPUs and 12 GB, so the tenancy's entitlement is unconfirmed (Oracle console, Limits, Quotas and Usage).",
        'One virtual machine: no failover is rated. The load generator ran on the served VM. P14-T020 is incomplete (in-flight write replay unexecuted): no autoscaled capacity is claimed.',
        'capacity_rated false beyond the recorded mix; production_ready false.']
    now = datetime.now(timezone.utc).isoformat()
    manifest = dict(schema_version=1, id=SID, status='passed', scope=SCOPE,
                    command=['python3', 'execution/maps-priority/p14-t021-capacity/envelope.py', '--record'],
                    started_at_utc=now, finished_at_utc=now, inputs_sha256=dict(sorted(judged['sources'].items())),
                    artifacts=[dict(path=str(p), sha256=sha(p)) for p in (ENVELOPE, JUDGEMENT)], limitations=limitations)
    found = audit_manifest(Files(ROOT), manifest)
    assert found == [], found
    receipt = str(EVIDENCE/'manifest.json')
    decision = (f"Envelope derived from recorded runs and the operator's costs on 19 December 2026: USD {cost['monthly_total_upper_bound']} a month with egress capped at "
                f"{cost['egress_cap_tb']} TB. " + SCOPE)
    ledger, state = (json.loads((ROOT/x).read_text()) for x in (shared.LEDGER, shared.STATE))
    row = shared.update_ledger(ledger, SID, True, receipt, decision, {})
    state['scenarios'][SID] = dict(status=row['status'], evidence_path=receipt, scope=SCOPE, run_id=None, previous_state=state['scenarios'].get(SID))
    checklist = (ROOT/row['checklist_path']).read_text()
    lines = [x for x in checklist.splitlines() if x.startswith(CHECKLIST_OLD)]
    assert len(lines) == 1, 'checklist entry not found once'
    checklist = checklist.replace(lines[0], lines[0].replace('- [ ]', '- [x]', 1) + f' **Passed** (conditional on the egress cap) — [receipt](../../../{receipt}).')
    body = (ROOT/row['validation_path']).read_text()
    at = body.index(f'### {SID} ')
    line = next(x for x in body[at:].splitlines() if x.startswith('**Status:**'))
    body = body[:at] + body[at:].replace(line, f'**Status:** passed, envelope derived 19 December 2026 ([receipt](../../../{receipt})), conditional on the egress cap.' + line[len('**Status:** planned / not run.'):], 1)
    if not flags:
        for path, value in ((receipt, manifest), (shared.LEDGER, ledger), (shared.STATE, state)):
            (ROOT/path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
        (ROOT/row['checklist_path']).write_text(checklist)
        (ROOT/row['validation_path']).write_text(body)
    print(json.dumps(dict(id=SID, verdict='passed', written=not flags, counts={k: ledger[k] for k in ('current_passed', 'new_passed', 'remaining')})))


if __name__ == '__main__':
    main(*sys.argv[1:])
