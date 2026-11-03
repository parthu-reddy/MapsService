#!/usr/bin/env python3
"""Audit build-isolation diagnostics without promoting unrated original acceptance."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/testing'))
from audit_prerequisites import ObservedFiles


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--parent',required=True)
    ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args()
    out=args.output.resolve();out.relative_to(ROOT/'evidence');out.mkdir(parents=True,exist_ok=False)
    files=ObservedFiles(ROOT);inputs={};artifacts={};clock=time.monotonic();errors=[]
    def read(name):
        path=files.path(name);data=json.loads(path.read_text())
        assert data['status']=='passed' and not data['errors'],'nonpassing_runtime'
        artifacts[name]=files.sha(name)
        for n,h in data['inputs_sha256'].items():
            assert files.sha(n)==h,'changed_input:'+n
            inputs[n]=h
        for n,h in data['artifacts_sha256'].items():
            n=str(path.parent.relative_to(ROOT)/n)
            assert files.sha(n)==h,'changed_artifact:'+n
            artifacts[n]=h
        return data
    try:
        parent=read(args.parent);child_name=parent['candidate_build_isolation']['report'];child=read(child_name)
        assert parent['selection']['browser_executions']==0 and not parent.get('stats'),'native_scope_only'
        assert parent['preexisting_containers_preserved'] and parent['raw_ingress_credential_check']['public_credentials']==0
        assert child['preexisting_preserved'] and child['active_release_unchanged'] and child['candidate_never_activated']
        assert child['user_tables_before']==child['user_tables_after'] and len(child['user_tables_before'])==55
        assert child['capacity_scope']=='local_public_engineering_tier_only'
        policy=child['policy'];assert policy['rps']==5 and policy['cycle']==['route','map','map','map','map'] and policy['attempts']==1 and policy['automatic_retries']==0
        oracle=child['candidate_oracle'];assert oracle['side']==300 and oracle['elements']==269400 and oracle['nodes']==90000 and oracle['ways']==179400
        rows=[];summaries={}
        assert [w['stage'] for w in child['observations']]==['baseline','healthy','exhausted','recovery']
        for window in child['observations']:
            observations=window['rows'];assert window['offered']==window['completed']==len(observations)==100
            assert window['unsent']==0 and window['max_in_flight']<=8
            assert sum(r['kind']=='route' for r in observations)==20 and sum(r['kind']=='map' for r in observations)==80
            for r in observations:
                assert r['correct'] and r['error_kind']=='none' and r['run_id']==child['run_id'] and r['stage']==window['stage']
                assert r['release']==child['active_release'] and r['status']==(200 if r['kind']=='route' else 206)
                assert r['dispatch_lag_ms']<=policy['max_dispatch_lag_ms'] and r['elapsed_seconds']>=0
            for kind in ['route','map']:
                values=sorted(r['elapsed_ms'] for r in observations if r['kind']==kind)
                assert values[math.ceil(.95*len(values))-1]==window['p95_ms'][kind]<=policy['latency_p95_limit_ms']
            rows+=observations;summaries[window['stage']]=window['p95_ms']
        responses=ROOT/child_name;responses=responses.parent/'responses.jsonl'
        streamed=[json.loads(line) for line in responses.read_text().splitlines()]
        assert len(streamed)==400 and sorted(streamed,key=lambda r:r['offered'])==sorted(rows,key=lambda r:r['offered']),'lost_response_evidence'
        for phase in ['healthy','exhausted']:
            metrics=child['builder_resources'][phase];config=metrics['host_config']
            assert config['Memory']==768<<20 and config['MemorySwap']==768<<20 and config['NanoCpus']==1_000_000_000 and config['PidsLimit']==128
            assert 0<metrics['memory_peak_bytes']<=config['Memory'] and not metrics['state']['OOMKilled']
            assert all(summaries[phase][kind]-summaries['baseline'][kind]<=policy['interference_limit_ms'] for kind in ['route','map'])
        native=(ROOT/child_name).parent/'native'
        assert child['actual_scratch_exhaustion'] and child['exhausted_first']['code']=='ENGINE_CHECKPOINT_FAILED' and child['exhausted_retry']['code']=='ENGINE_CHECKPOINT_FAILED'
        assert any(line.split()[3]=='0' for line in (native/'exhausted-disk.txt').read_text().splitlines()[1:])
        events=[json.loads(line) for line in (native/'exhausted-first.log').read_text().splitlines()]
        assert any(e['stage']=='native_execution' and e['attempt']==1 for e in events)
        events=[json.loads(line) for line in (native/'exhausted-retry.log').read_text().splitlines()]
        assert not any(e['stage']=='native_execution' for e in events),'retry_restarted_native'
        assert events[-1]['stage']=='checkpoint_verify' and events[-1]['elapsed_seconds']<1
        manifest=native/'healthy-build.json'
        assert files.sha(str(manifest.relative_to(ROOT)))==child['runtime_files_sha256']['jobs/00000000-0000-4000-8000-000000000461/build.json']
        assert child['successful_owned_runtime_removed']
        contract_name='config/contracts/workloads.v1.json';contract=json.loads(files.path(contract_name).read_text());inputs[contract_name]=files.sha(contract_name)
        local=next(r for r in contract['tiers'] if r['id']=='local_fixture')
        assert contract['capacity_status']=='not_rated' and local['dynamic_rps'] is None and local['logical_tile_rps'] is None
        report=dict(status='passed',errors=[],acceptance_status='unfinished',closed_originals=[],acceptance_delta=0,
                    original='P13-T011',blocking_original_criteria=['steps:0','expected:1'],
                    reason='The exact original requires rated browsing/routing and an adopted interference bound. The existing contract is explicitly unrated;5rps is diagnostic, not substituted acceptance.',
                    original_criterion_review={'preconditions:0':'Explicit separate builder CPU/RAM/scratch and native serving pools demonstrated locally.',
                                               'steps:0':'Actual resource exhaustion alongside400liveHTTPreads demonstrated; concurrentratedbrowsing/routing remains missing.',
                                               'expected:0':'Candidate refuses at full16MiBscratch; active release and55tablehashes stayidentical.',
                                               'expected:1':'Localdiagnosticlatencybounds pass and retrydoesnotrestartnativework; adoption/ratedscope remainunprovided.'},
                    summaries=summaries,requests=400,graph_requests=80,map_requests=320,
                    source_elements=269400,parent=args.parent,native=child_name,production_ready=False)
    except Exception as error:
        errors.append(str(error) if isinstance(error,AssertionError) else type(error).__name__)
        report=dict(status='failed',errors=errors,acceptance_delta=0,production_ready=False)
    errors.extend(files.stable_errors())
    if errors:report['status']='failed';report['errors']=errors
    inputs[str(Path(__file__).relative_to(ROOT))]=files.sha(str(Path(__file__).relative_to(ROOT)))
    report.update(inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in artifacts.items()],duration_seconds=time.monotonic()-clock)
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=errors)))
    return report['status']!='passed'


if __name__=='__main__': raise SystemExit(main())
