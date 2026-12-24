#!/usr/bin/env python3
"""Review original local browser measurements and real primary failover criteria."""
import argparse, datetime as dt, json, math, time
from pathlib import Path
from audit_prerequisites import ObservedFiles
from review_parts import full_ci, passed_test, written

ROOT=Path(__file__).resolve().parents[2]
PROFILE='cold warm viewports and neighbour route edit journeys retain network CPU measurements'
TOUCH='high DPR viewport orientation resize and style preserve selection and unsaved draft'

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--performance',action='append',required=True)
    ap.add_argument('--assets',action='append',required=True)
    ap.add_argument('--mobile',required=True)
    ap.add_argument('--area-identity',help='Exact executed area tests, for a browser run older than a later test file')
    ap.add_argument('--bridge',help='Elevation over a bridge: also proves XC-T017')
    ap.add_argument('--failover',help='Primary failover: also proves P15-T014')
    ap.add_argument('--ci',required=True)
    ap.add_argument('--output',type=Path,required=True)
    a=ap.parse_args();out=a.output.resolve();out.relative_to(ROOT/'evidence');out.mkdir(parents=True,exist_ok=False)
    files=ObservedFiles(ROOT);visited={};started=time.monotonic();stage='closure'
    identity=None;identity_inputs={};identity_artifacts={}
    if a.area_identity:
        identity=json.loads(files.path(a.area_identity).read_text())
        assert identity['status']=='passed' and not identity['errors'] and identity['current_sha256']==identity['executed_sha256']
        identity_inputs=dict(identity['inputs_sha256'])
        identity_artifacts={a.area_identity:files.sha(a.area_identity)}
        for key,want in identity_inputs.items():assert files.sha(key)==want,'identity_input_changed:'+key
        for key,want in identity['artifacts_sha256'].items():
            key=str((files.path(a.area_identity).parent/key).relative_to(ROOT));assert files.sha(key)==want,'identity_artifact_changed:'+key;identity_artifacts[key]=want
    def read(name):
        if name in visited:return visited[name]
        path=files.path(name);path.relative_to(ROOT/'evidence');data=json.loads(path.read_text())
        assert (data.get('status')=='passed' or data.get('passed') is True) and not data.get('errors'),'unpassed_report:'+name
        inputs=dict(data['inputs_sha256']);artifacts={name:files.sha(name)}
        for key,want in list(inputs.items()):
            if files.sha(key)==want:continue
            # The three browser parents executed the exact same native areas
            # binary. A later non-owning routing TEST addition changed their
            # conservative source inventory, not that executable or browser.
            assert identity and name in [a.mobile,*a.performance] and key=='internal/routing/analysis_native_integration_test.go','input_changed:'+key
            assert data['binary_sha256']['areas.test']==identity['executed_sha256'],'different_executed_fixture'
            item=identity['changed_external_tests'][key];assert item['sha256']==want and item['current_sha256']==files.sha(key)
            assert files.sha(item['historical_source'])==want,'historical_test_bytes'
            inputs.update(identity_inputs);inputs[item['historical_source']]=want;artifacts.update(identity_artifacts)
        for key,want in data['artifacts_sha256'].items():
            key=str((path.parent/key).resolve().relative_to(ROOT));assert files.sha(key)==want,'artifact_changed:'+key;artifacts[key]=want
        for child in filter(None,[data.get('browser_report'),*data.get('browser_reports',[])]):
            if not child.endswith('/report.json'):child+='/report.json'
            part=read(child);inputs.update(part['inputs']);artifacts.update(part['artifacts'])
        if data.get('stats'):
            assert data['stats']['expected']>0 and all(data['stats'][k]==0 for k in ['unexpected','skipped','flaky']),'incomplete_browser'
        visited[name]=dict(data=data,inputs=inputs,artifacts=artifacts);return visited[name]
    def combine(parts):
        inputs={};artifacts={}
        for p in parts:inputs.update(p['inputs']);artifacts.update(p['artifacts'])
        inputs[str(Path(__file__).relative_to(ROOT))]=files.sha(str(Path(__file__).relative_to(ROOT)))
        return inputs,artifacts
    try:
        ci=read(a.ci)
        full_ci(ci['data'])
        assets=[read(n) for n in a.assets]
        for part in assets:
            assert 'RenderedStyleScriptsSpriteAndAssetRecovery' in part['data']['cases_passed'],'missing_asset_recovery'
        stage='browser_measurements';assert len(a.performance)==2,'two_hosting_paths_required'
        parts=[];bases=set();comparisons={}
        contract_name='config/contracts/workloads.v1.json';contract=json.loads(files.path(contract_name).read_text());contract_hash=files.sha(contract_name)
        for name in a.performance:
            parent=read(name);child=parent['data']['browser_report'];b=visited[child]['data'];bases.add(b['selection']['base'])
            passed_test(ROOT/child,'chromium-desktop',PROFILE);p=written(ROOT/child,'chromium-desktop','browser-lab-measurements.json')
            assert p['contract_sha256']==contract_hash and p['capacity_rated'] is False and not p['errors'],'workload_identity'
            assert p['profile']==contract['device_profile']['emulation']==dict(download_mbps=10,upload_mbps=2,rtt_ms=80,cpu_slowdown=4),'profile_changed'
            assert len(p['samples'])==16 and len(p['commands'])==8 and len(p['journeys'])==6,'measurement_inventory'
            for i,command in enumerate(p['commands']):
                assert command['iteration']==i and command['cpu_slowdown']==4 and len(command['rule_ids'])==1
                assert command['network']==dict(urlPattern='',latency=80,downloadThroughput=1250000,uploadThroughput=250000)
                assert any(x['kind']=='condition' and x['iteration']==i and x['condition']==command['rule_ids'][0] for x in p['network']),'shaping_not_observed'
            for cache in ['cold','warm']:
                rows=[r for r in p['samples'] if r['cache']==cache];assert [r['iteration'] for r in rows]==list(range(8))
                values=sorted(r['elapsed_ms'] for r in rows);summary=p['summaries'][cache]
                assert summary['count']==8 and summary['p75_ms']==values[5] and summary['p95_ms']==values[7],'percentile_error'
                assert summary['p75_target_ms']==3000 and summary['p95_target_ms']==5000,'budget_changed'
                assert summary['p75_met']==(values[5]<=3000) and summary['p95_met']==(values[7]<=5000),'target_misrepresentation'
                assert summary['long_tasks']==sum(len(r['tasks']) for r in rows)
                assert summary['long_task_ms']==sum(t['duration_ms'] for r in rows for t in r['tasks'])
                for row in rows:
                    assert row['elapsed_ms']==row['usable_ms']-row['start_ms'] and row['elapsed_ms']>0
                    assert row['viewport']==[1280,1000] and row['dpr']==1 and row['navigation'],'viewport_context'
                    assert all(t['duration_ms']>=50 and row['start_ms']<=t['start_ms']<=row['usable_ms'] for t in row['tasks'])
            assert {(j['iteration'],j['operation']) for j in p['journeys']}=={(i,k) for i in [0,1] for k in ['neighbour','route','edit']}
            assert all(j['network_inclusive_ms']>0 and j['source'] for j in p['journeys'])
            assert p['traces']==['browser-lab-trace.json'] and len(written(ROOT/child,'chromium-desktop','browser-lab-trace.json')['traceEvents'])>100,'missing_browser_trace'
            comparisons[b['selection']['base']]=p['summaries'];parts.append(parent)
        assert bases=={'/','/maps-service/'},'hosting_paths'
        stage='mobile_criteria';mobile=read(a.mobile);child=mobile['data']['browser_report']
        native_count=legacy_count=0
        for project in ['chromium-desktop','chromium-android-emulated','webkit-ios-emulated']:
            passed_test(ROOT/child,project,TOUCH);p=written(ROOT/child,project,'touch-dpr-oracles.json');assert p['route_preserved'] and p['expected_dpr']==2 and p['browser_touch_emulation_complete']
            for size in [[844,390],[390,844],[1440,1000]]:
                assert any(r['view']==size and r['dpr']==2 and abs(r['box'][2]-r['container'][0])<1 and abs(r['box'][3]-r['container'][1])<1 and abs(r['container'][0]*2-r['backing'][0])<3 and abs(r['container'][1]*2-r['backing'][1])<3 for r in p['samples']),'resize_dpr'
            assert len(p['drawn']['parts'])==len(p['edited']['parts'])==2
            shape=p['drawn']['feature']['geometry']['coordinates'][1][0];assert len(shape)==5 and shape[0]==shape[-1]
            scale=512*2**14
            expected=[]
            for x,y in [[100,-110],[200,-110],[200,-10],[100,-10]]:
                merc=.5-math.log((1+math.sin(math.radians(12.977)))/(1-math.sin(math.radians(12.977))))/(4*math.pi)+y/scale
                expected.append([77.603+x/scale*360,math.degrees(math.atan(math.sinh(math.pi*(1-2*merc))))])
            assert all(any(abs(row[0]-point[0])<.00005 and abs(row[1]-point[1])<.00005 for row in shape[:-1]) for point in expected),'css_pixel_geometry'
            assert p['edited']['feature']['geometry']['coordinates'][1][0][0]==p['edited']['feature']['geometry']['coordinates'][1][0][-1]==[77.6072,12.9788]
            assert p['drawn']['feature']['geometry']['coordinates'][0]==p['edited']['feature']['geometry']['coordinates'][0]
            g=p['gestures'];assert len(g)==1 and g[0]['before']!=g[0]['after'] and g[0]['page_scale']==1
            if g[0]['kind']=='native_touch_pan_and_pinch':
                assert p['native_multitouch_complete'];native_count+=1
            else:
                assert g[0]['kind']=='documented_legacy_touch_input_emulation' and not p['native_multitouch_complete'] and g[0]['is_trusted'] is False and g[0]['application_state_injection'] is False and g[0]['unique_finger_identifiers']==[0,1];legacy_count+=1
        assert native_count==2 and legacy_count==1
        if a.failover:
            stage='failover_criteria';native=read(a.failover);n=native['data'];v=n['verification']
            assert n['policy']==dict(synchronous_commit='remote_apply',synchronous_standby_names='FIRST 1 (maps_owned_standby)',acknowledged_loss_limit=0,application_deadline_seconds=5,automatic_retries=0,original_rpo_limit_seconds=900)
            assert n['acknowledged_loss']==0 and n['incident_to_verified_seconds']>0 and n['successful_owned_runtime_removed']
            assert v['pre_failure_committed_tables']==55 and v['all_pre_failure_acknowledged_state_preserved']
            assert v['primary_visible_state_sha256']==v['promoted_without_new_ambiguous_resource_sha256'] and len(v['final_tables_sha256'])==55
            assert n['acknowledged_write']['acknowledged'] and n['acknowledged_write']['receipt']==v['results']['ack']['receipt'],'acknowledged_receipt_changed'
            assert v['results']['committed']['receipt']['resource_id']==v['committed_unacknowledged_resource']
            assert {x['stage'] for x in n['observed_barriers']}=={'synchronous-ready','commit-wait','lock-held','uncommitted-wait','standby-flushed','promoted'}
            for phase in ['committed','uncommitted']:
                row=json.loads((ROOT/a.failover).parent.joinpath('native',phase+'.json').read_text())
                assert row['acknowledged'] is False and row['error_kind']=='database_unavailable' and row['elapsed_ms']<5000,'failure_not_inside_domain_deadline'
            for result in v['results'].values():
                assert all(result[k]==1 for k in ['records','revisions','events','outbox','receipts']) and result['denied_other_actor'] and result['retry_all_tables_unchanged']
            kill=next(c for c in n['commands'] if c.get('stage')=='kill-primary')
            assert kill['argv'][:4]==['docker','kill','--signal','KILL'] and kill['exit_code']==0
            assert all(x['exit_code']==0 for x in n['cleanup']) and sorted(n['resources_before'])==sorted(n['resources_after'])
        if a.bridge:
            stage='bridge_criteria';bridge=read(a.bridge);br=bridge['data'];packet_path=(ROOT/a.bridge).parent/'results/bridge-elevation/report.json';p=json.loads(packet_path.read_text())
            assert 'NativeBridgeFlatRampVoidProfileAndTerrainSemantics' in br['cases_passed'] and len(br['cases_passed'])>=20,'bridge_native_inventory'
            assert p['source_bridge_yes_layer_1'] and p['source_separate_ground_layer_0'] and p['deck_height_sent_to_api'] is False
            assert p['native_bridge']['case']=='flyover-through-car' and p['native_bridge']['passed'] and len(p['native_bridge']['edges'])==1
            assert p['before_tables_sha256']==p['after_tables_sha256'] and len(p['before_tables_sha256'])==55
            assert [v['kind'] for v in p['variants']]==['flat','ramp','void']
            for variant in p['variants']:
                kind=variant['kind'];m=variant['metres']['data'];f=variant['feet']['data'];c=variant['terrain_capabilities']
                assert m['elevation_unit']=='m' and f['elevation_unit']=='ft' and m['dem']==f['dem']
                assert c['metadata']['dem_release']==m['dem']['dem_release'] and c['metadata']['vertical_datum']==m['dem']['vertical_datum'] and c['metadata']['resolution_m']==120
                assert c['source_accuracy']=='unverified' and c['metadata']['synthetic'] and m['dem']['synthetic']
                assert 'no survey accuracy or bridge/tunnel road grade' in m['accuracy']
                assert len(m['samples'])==len(f['samples'])==7 and variant['source_calls']>0
                assert variant['terrain_status']==(503 if kind=='void' else 200)
                known=missing=zero=0;last=-1
                for sample,feet in zip(m['samples'],f['samples']):
                    assert sample['position']==feet['position'] and sample['chainage_m']==feet['chainage_m'] and sample['chainage_m']>last;last=sample['chainage_m']
                    if sample['elevation'] is None:
                        assert kind=='void' and feet['elevation'] is None and sample['status']=='no_data';missing+=1
                    else:
                        column=math.floor((sample['position'][0]-77.81)/.001+.5);want=0 if kind=='flat' else column*10
                        assert sample['elevation']==want and sample['elevation']!=150 and abs(feet['elevation']-want/.3048)<1e-9;known+=1;zero+=want==0
                assert (known,missing,zero)==(variant['known_samples'],variant['missing_samples'],variant['valid_zero_samples'])
                assert zero>0 and (kind!='void' or missing>0 and m['ascent'] is None and m['descent'] is None)
                logs=[json.loads(line) for line in variant['terrain_logs'].splitlines()]
                assert all('77.81' not in json.dumps(row) and 'terrain.fixture.invalid' not in json.dumps(row) for row in logs)
        stage='proofs'
        scopes={'P14-T014':'Complete original local browser measurement/comparison procedure with exact10/2Mbps80ms4xCPUprofile,16cold/warm samples per hosting path, long tasks, trace and neighbour/saved-route/editor journeys. Numerical target misses are explicitly retained; this pass is measurement completeness, not achievement of latency objectives or rated capacity.',
                'P15-T014':'Actual owned local synchronous primary SIGKILL during native Maps writes, verified standby promotion, zero acknowledged-write loss and idempotent reconciliation with current resource authority. No Java identity, automatic deployed failover or production HA claim.',
                'P12-T025':'Complete effective browser emulation procedure under amendment16: high-DPR desktop, Android and iPhone/WebKit profiles; touch pan/pinch/draw/edit, route/draft preservation across orientation/layout/style, independent CSS-pixel coordinate oracles and readable controls. Chromium native protocol gestures and explicitly labelled WebKit legacy TouchEvent input without state injection. Physical hardware/OS-native iPhone gesture/performance remains separate.',
                'XC-T017':'Complete declared flat/ramp/void synthetic DEM procedure on an actual native-computed/source-tagged flyover route: real sampled-profile HTTPS and terrain capability/PNG/refusal, exact zero versus no-data, units/order/source/datum/version, no inferred bridge-deck height/survey slope/safety and all55persisted tables unchanged. No actual DEM/source admission, Java or production claim.'}
        proofs={'P14-T014':[ci,*assets,*parts],'P12-T025':[ci,mobile]}
        if a.failover:proofs['P15-T014']=[ci,native]
        if a.bridge:proofs['XC-T017']=[ci,bridge]
        for cid,selected in proofs.items():
            inputs,artifacts=combine(selected)
            if cid=='P14-T014':inputs[contract_name]=contract_hash
            proof=dict(status='passed',errors=[],scenario_id=cid,inputs_sha256=inputs,artifacts=[dict(path=k,sha256=h) for k,h in sorted(artifacts.items())],scope=scopes[cid],production_ready=False)
            (out/(cid+'.json')).write_text(json.dumps(proof,indent=2)+'\n')
        assert not files.stable_errors(),'files_changed_during_review'
        result=dict(status='passed',errors=[],scenario_ids=list(proofs),numerical_budget_comparisons=comparisons,capacity_rated=False,production_ready=False)
    except (OSError,ValueError,AssertionError,KeyError,TypeError) as e:
        result=dict(status='failed',errors=[type(e).__name__+':'+str(e)],stage=stage,production_ready=False)
    result.update(operation='browser_failover_criterion_review',run_id=out.name,created_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),duration_seconds=time.monotonic()-started)
    (out/'report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result));return result['status']!='passed'

if __name__=='__main__':raise SystemExit(main())
