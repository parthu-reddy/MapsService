#!/usr/bin/env python3
"""Retain source-intake tool tests; never count fixtures as real source admission."""
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
import platform
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tests/contract'))
from test_source_intake import SourceIntakeTests

def main():
    start=dt.datetime.now(dt.timezone.utc);run_id=start.strftime('%Y%m%dT%H%M%S.%fZ')
    folder=ROOT/'evidence/P01/tool-tests'/run_id;folder.mkdir(parents=True,exist_ok=False)
    names=unittest.defaultTestLoader.getTestCaseNames(SourceIntakeTests)
    SourceIntakeTests.evidence_root=folder/'scenarios'
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(SourceIntakeTests)
    output=io.StringIO();result=unittest.TextTestRunner(stream=output,verbosity=2).run(suite)
    finish=dt.datetime.now(dt.timezone.utc)
    (folder/'unittest.log').write_text(output.getvalue())
    inputs=[ROOT/'tools/source_intake.py',ROOT/'tools/run_source_tests.py',ROOT/'tools/phase0_contracts.py',
            ROOT/'tests/contract/test_source_intake.py',*sorted((ROOT/'contracts/schemas').glob('*.json')),
            *sorted((ROOT/'config/contracts').glob('*.v1.json'))]
    hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    observations={'passed':result.wasSuccessful(),'tests_executed':result.testsRun,'methods':names,
                  'scope':'Source-intake tooling only: actual local files, threads, atomic CAS and truncated loopback HTTP. Synthetic reviewer/permission/geography fixtures do not admit real sources or close the complete P01 phase.',
                  'python':platform.python_version(),'platform':platform.platform(),
                  'started_at_utc':start.isoformat(),'finished_at_utc':finish.isoformat(),
                  'production_source_admissions':0,'application_service_tests_executed':0}
    (folder/'observations.json').write_text(json.dumps(observations,indent=2)+'\n')
    artifacts=[{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(folder.rglob('*')) if p.is_file()]
    manifest={'schema_version':1,'id':'P01-W01','status':'passed' if result.wasSuccessful() else 'failed',
              'scope':observations['scope'],'command':[sys.executable,'tools/run_source_tests.py'],
              'started_at_utc':start.isoformat(),'finished_at_utc':finish.isoformat(),'inputs_sha256':hashes,'artifacts':artifacts,
              'limitations':['Real postal, coverage and DEM acquisition/authority/permission/quality remain open; no production source is admitted.']}
    (folder/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'passed':result.wasSuccessful(),'tests_executed':result.testsRun,'run':str(folder.relative_to(ROOT)),
                      'failures':len(result.failures),'errors':len(result.errors),'production_source_admissions':0},indent=2))
    return 0 if result.wasSuccessful() else 1

if __name__=='__main__':raise SystemExit(main())
