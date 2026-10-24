#!/usr/bin/env python3
"""Compile and run the pinned standard-library Go probe on three runtime cells."""
from pathlib import Path
import datetime
from decimal import Decimal
import hashlib
import json
import os
import subprocess

ROOT=Path(__file__).resolve().parents[2]


def main():
    rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P02/go-smoke'/rid;run.mkdir(parents=True)
    out=ROOT/'.tools/P02'/rid;out.mkdir(parents=True)
    config=ROOT/'config/technology/P02-candidates.json'
    candidates=json.loads(config.read_text())
    go=ROOT/'.tools/go'/f"{candidates['go']['version']}-darwin-arm64/go/bin/go"
    env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',CGO_ENABLED='0',
             GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'))
    payload='{"edge_id":"18446744073709551614","Unicode":"ಕನ್ನಡ / हिन्दी","number":12345678901234567890.125,"nested":{"nullable":null,"boolean":true}}'
    expected=json.loads(payload,parse_float=Decimal)
    rows=[];errors=[]
    try:
        for system,arch in [('darwin','arm64'),('linux','arm64'),('linux','amd64')]:
            binary=out/(system+'-'+arch)
            argv=[str(go),'build','-trimpath','-buildvcs=false','-o',str(binary),'.']
            build=subprocess.run(argv,cwd=ROOT/'experiments/P02/go-smoke',env=dict(env,GOOS=system,GOARCH=arch),capture_output=True,text=True,timeout=120)
            (run/(system+'-'+arch+'-build.log')).write_text(build.stdout+build.stderr)
            row={'os':system,'arch':arch,'build_command':argv,'build_exit_code':build.returncode}
            rows.append(row)
            if build.returncode:raise RuntimeError('Compiler failed for '+system+'/'+arch)
            row['binary_sha256']=hashlib.sha256(binary.read_bytes()).hexdigest()
            argv=[str(binary)] if system=='darwin' else [
                'docker','run','--rm','--platform','linux/'+arch,'--network','none','--memory','128m','--cpus','1',
                '--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','-i',
                '--mount','type=bind,src='+str(binary)+',dst=/probe,readonly',
                candidates['images']['valhalla']['platforms']['linux/'+arch],'/probe']
            actual=subprocess.run(argv,input=payload,capture_output=True,text=True,env=env,timeout=180)
            (run/(system+'-'+arch+'-runtime.log')).write_text(actual.stdout+actual.stderr)
            row.update(runtime_command=argv,runtime_exit_code=actual.returncode,
                       mode='local native' if system=='darwin' else ('Docker native' if arch=='arm64' else 'Docker emulation on arm64'))
            if actual.returncode:raise RuntimeError('Runtime failed for '+system+'/'+arch)
            value=json.loads(actual.stdout,parse_float=Decimal)
            assert value['round_trip']==expected,'Lossless JSON smoke mismatch'
            assert (value['os'],value['arch'],value['go_version'])==(system,arch,candidates['go']['version'])
            row['outcome']='passed'
    except Exception as exc:
        errors.append(type(exc).__name__+': '+str(exc))
    inputs=[config,Path(__file__),ROOT/'experiments/P02/go-smoke/main.go',ROOT/'experiments/P02/go-smoke/go.mod']
    report={'run_id':rid,'checked_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'outcome':'failed' if errors else 'passed','errors':errors,'cells':rows,
            'inputs_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},
            'scope':'Compiler/runtime and JSON preservation smoke only; no HTTP application or production host acceptance.'}
    (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'outcome':report['outcome'],'errors':errors,'evidence':str(run.relative_to(ROOT))},indent=2))
    return bool(errors)


if __name__=='__main__':raise SystemExit(main())
