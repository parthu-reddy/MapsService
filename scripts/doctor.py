#!/usr/bin/env python3
"""Read-only local prerequisites. No installs, service starts or secret output."""
from pathlib import Path
import argparse
import datetime
import json
import platform
import shutil
import subprocess
import sys

def probe(name,args):
    executable=shutil.which(name)
    if not executable:return {'available':False,'reason':'executable_not_found'}
    try:
        result=subprocess.run([executable,*args],text=True,capture_output=True,timeout=5)
        return {'available':result.returncode==0,'executable':executable,'exit_code':result.returncode,
                'detail':(result.stdout+result.stderr).strip()[:1000]}
    except (OSError,subprocess.TimeoutExpired) as exc:
        return {'available':False,'executable':executable,'reason':type(exc).__name__}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output');args=parser.parse_args()
    tools={name:probe(name,argv) for name,argv in [('go',['version']),('node',['--version']),('docker',['version','--format','{{.Server.Version}}']),('git',['--version'])]}
    report={'checked_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'platform':platform.platform(),
            'architecture':platform.machine(),'python':platform.python_version(),'python_executable':sys.executable,
            'contract_tooling_ready':sys.version_info>=(3,11),'tools':tools,
            'disk_free_bytes':shutil.disk_usage(Path(__file__).resolve().parents[1]).free,
            'memory_bytes':None,'memory_note':'Not inferred from CPU architecture; sandbox sysctl probe was denied.',
            'engine_experiments_ready':tools['docker']['available'],
            'production_capacity_rated':False,'mutations_performed':[]}
    if args.output:
        path=Path(args.output);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2));return 0 if report['contract_tooling_ready'] else 1

if __name__=='__main__':raise SystemExit(main())
