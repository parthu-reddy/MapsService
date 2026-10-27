#!/usr/bin/env python3
"""Run all 16 P00 contract cases and retain immutable evidence for every run."""
from __future__ import annotations
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
import platform
import re
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests/contract'))
from test_phase0_contracts import Phase0Contracts


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n')


def main():
    start=dt.datetime.now(dt.timezone.utc)
    run_id=start.strftime('%Y%m%dT%H%M%S.%fZ')
    folder=ROOT/'evidence/P00/runs'/run_id
    folder.mkdir(parents=True,exist_ok=False)
    names=unittest.defaultTestLoader.getTestCaseNames(Phase0Contracts)
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Phase0Contracts)
    stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    finish=dt.datetime.now(dt.timezone.utc)
    (folder/'unittest.log').write_text(stream.getvalue())
    bad=set()
    unmapped_error=False
    for test,_ in result.failures+result.errors:
        match=re.search(r'P00_T\d{3}',test.id())
        if match:bad.add(match.group(0).replace('_','-'))
        else:unmapped_error=True
    inputs=[*sorted((ROOT/'config/contracts').glob('*.v1.json')),
            *sorted((ROOT/'contracts/schemas').glob('*.json')),
            *sorted((ROOT/'docs/architecture').glob('*.md')),
            ROOT/'tools/phase0_contracts.py',ROOT/'tools/run_phase0.py',ROOT/'tools/validate_execution.py',
            ROOT/'tests/contract/test_phase0_contracts.py',
            ROOT/'tests/fixtures/contracts/geospatial-decisions.json',
            ROOT/'Self-Hosted Maps Server Prompt.md',ROOT/'maps-deep-research-report.md']
    tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
    inputs += [ROOT/'phased-plan/tools/validate_plan.py',ROOT/'docs/implementation-plan/PLAN-TRACKER.json',ROOT/'phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md',ROOT/'evidence/P00/P00-W01/manifest.json',ROOT/'phased-plan/01_PlanningAndFeasibility/OG01_RequirementsAndScope/mistakes_and_improvements.md',*[ROOT/'docs/implementation-plan'/name for name in tracker['scenario_catalogues']]]
    hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    for p in inputs:
        target=folder/'inputs'/(str(p.relative_to(ROOT))+'.snapshot');target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(p.read_bytes())
    cases={re.search(r'P00_T\d{3}',name).group(0).replace('_','-'):name for name in names}
    if unmapped_error:bad.update(cases)
    passed=result.wasSuccessful() and len(cases)==16 and result.testsRun==16
    observations={'scope':'P00 engineering-contract review and executable synthetic decision fixtures; no HTTP services, PostGIS, routing engines, official-data admission or production validation.',
                  'planning_guard_observations':getattr(Phase0Contracts,'planning_guard_observations',{}),
                  'run_id':run_id,'started_at_utc':start.isoformat(),'finished_at_utc':finish.isoformat(),
                  'python':platform.python_version(),'platform':platform.platform(),
                  'passed':passed,'contract_test_methods_executed':result.testsRun,
                  'subtest_variants':'Actor matrix, all stated L−1/L/L+1 limits and negative variants are evaluated inside the listed test methods. Method count is not variant count.',
                  'cases':{cid:{'status':'failed' if cid in bad else 'passed','test_method':name} for cid,name in sorted(cases.items())},
                  'application_service_tests_executed':0,'production_ready':False}
    write(folder/'observations.json',observations)
    artifacts=[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
               for p in [folder/'unittest.log',folder/'observations.json']]
    command=[sys.executable,'tools/run_phase0.py']
    for cid in sorted(cases):
        manifest={'schema_version':1,'id':cid,'status':'failed' if cid in bad else 'passed',
                  'scope':'P00 contract-review acceptance only; application feature suites remain unexecuted.',
                  'command':command,'started_at_utc':start.isoformat(),'finished_at_utc':finish.isoformat(),
                  'inputs_sha256':hashes,'artifacts':artifacts,
                  'limitations':['Permission decisions consume trusted fixture identities; real OIDC/ACL enforcement is P05 work.',
                                 'Topology facts are explicit synthetic review examples; actual PostGIS/geodesic and India-source tests remain P02/P04/P07 work.',
                                 'Performance values are adopted engineering targets, with no measured service capacity or production guarantee.']}
        write(folder/'cases'/cid/'manifest.json',manifest)
    write(folder/'run.json',{'run_id':run_id,'passed':passed,'cases':sorted(cases),'command':command,
                           'started_at_utc':start.isoformat(),'finished_at_utc':finish.isoformat(),'inputs_sha256':hashes,
                           'artifacts':artifacts,'scope':observations['scope']})
    print(json.dumps({'passed':passed,'contract_cases':result.testsRun,'failed_cases':sorted(bad),
                      'run':str(folder.relative_to(ROOT)),'application_service_tests_executed':0},indent=2))
    return 0 if passed else 1


if __name__=='__main__':raise SystemExit(main())
