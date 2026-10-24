#!/usr/bin/env python3
"""Recheck P02 supporting evidence and retain a new immutable progress record."""
from pathlib import Path
import datetime
import hashlib
import json
import subprocess

ROOT=Path(__file__).resolve().parents[2]


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P02/reviews'/rid;run.mkdir(parents=True)
    errors=[];commands=[];selected={}

    def latest(name,pattern,platform=None):
        rows=[]
        for path in sorted(ROOT.glob(pattern)):
            report=json.loads(path.read_text())
            if platform is None or report.get('platform')==platform:rows.append((path,report))
        if not rows:raise ValueError('No recorded '+name+' run')
        path,report=rows[-1]
        for rel,expected in report.get('inputs_sha256',{}).items():
            if not (ROOT/rel).is_file() or sha(ROOT/rel)!=expected:errors.append(name+': stale input '+rel)
        for rel,expected in report.get('artifacts_sha256',{}).items():
            artifact=path.parent/rel
            if not artifact.is_file() or sha(artifact)!=expected:errors.append(name+': missing/changed raw artifact '+rel)
        for row in report.get('source_artifacts',[]):
            if not (ROOT/row['path']).is_file() or sha(ROOT/row['path'])!=row['sha256']:errors.append(name+': changed source artifact '+row['path'])
        if report.get('errors') or not report['outcome'].startswith(('passed','built_not_browser','prepared_actual_sample')):
            errors.append(name+': supporting run did not pass its own limited scope')
        selected[name]={'path':str(path.relative_to(ROOT)),'sha256':sha(path),'outcome':report['outcome'],
                        'scope':report.get('scope'),'platform':report.get('platform'),'runtime_mode':report.get('runtime_mode')}
        return path,report

    def command(name,argv,env=None):
        result=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=60,env=env)
        (run/(name+'.stdout')).write_text(result.stdout);(run/(name+'.stderr')).write_text(result.stderr)
        commands.append({'name':name,'command':argv,'exit_code':result.returncode})
        if result.returncode:errors.append(name+': nonzero result; see retained output')
        return result

    pg,pg_report=latest('postgis_martin','evidence/P02/postgis-martin/*/report.json')
    arm,arm_report=latest('fixture_arm64','evidence/P02/fixture-probes/*/report.json','linux/arm64')
    amd,amd_report=latest('fixture_amd64_emulated','evidence/P02/fixture-probes/*/report.json','linux/amd64')
    latest('go_runtime','evidence/P02/go-smoke/*/report.json')
    latest('editor_build','evidence/P02/editor-preview-builds/*/report.json')
    latest('editor_browser','evidence/P02/editor-browser-verification/*/report.json')
    latest('editor_document','evidence/P02/editor-document/*/report.json')
    latest('editor_document_build','evidence/P02/editor-document-builds/*/report.json')
    cartographic,cartographic_report=latest('cartographic_preview','evidence/P02/cartographic-preview/*/report.json')
    actual_preview,actual_preview_report=latest('actual_bengaluru_preview','evidence/P02/actual-map-preview/*/report.json')
    latest('browser_e2e','evidence/P02/e2e/*/report.json')
    latest('postal_topology','evidence/P02/postal-topology/*/report.json')
    latest('routing_adapter','evidence/P02/routing-adapter/*/report.json')
    latest('metadata_binding','evidence/P02/metadata-binding/*/report.json')
    latest('typed_controls','evidence/P02/routing-controls/*/report.json')
    # Reuse current hash-bound runs. This review must not repeat unchanged
    # unit/native/browser journeys just to refresh a progress timestamp.
    # Changed or failed inputs require the owning runner before review passes.
    command('remaining_containers',['docker','ps','--filter','label=mapsservice.p02.run','--format','{{.Names}}'])
    command('remaining_networks',['docker','network','ls','--filter','label=mapsservice.p02.run','--format','{{.Name}}'])
    # Preserve the two explicitly recorded, loopback-only operator previews.
    # E2E resources use their own label and are cleaned by their owning runner.
    retained_reports=[cartographic_report,actual_preview_report]
    for name,key in [('remaining_containers','container'),('remaining_networks','network')]:
        actual=set((run/(name+'.stdout')).read_text().split())
        expected={r['active_resources'][key] for r in retained_reports if r.get('active_resources',{}).get(key)}
        if actual!=expected:errors.append('Unexpected or missing owned fixture resources: '+name)
    for i,preview in enumerate(retained_reports):
        retained=preview.get('active_resources',{})
        for kind in ('container','network'):
            if retained.get(kind):
                selector='.Config.Labels' if kind=='container' else '.Labels'
                result=command('retained_'+str(i)+'_'+kind+'_owner',['docker',kind,'inspect','--format','{{index '+selector+' "mapsservice.p02.run"}}',retained[kind]])
                if result.stdout.strip()!=retained['label'].split('=',1)[1]:errors.append('Retained preview owner mismatch')
    actual=arm_report['actual']['engine']
    route=actual['route']['response']['trip']['legs'][0]['maneuvers'][0]
    trace=actual['trace_attributes']['response']
    matching={'source_report':str(arm.relative_to(ROOT)),
              'route_first_street_names':route.get('street_names'),
              'trace_way_ids':[str(edge.get('way_id')) for edge in trace.get('edges',[])],
              'native_confidence_score':trace.get('confidence_score'),
              'scope':'Coincident disconnected roads; native matching score is insufficient to establish intended exact road binding',
              'required_followup':'P02-W04/W05 now have separate current native proofs. Retain their graph/direction/review/ambiguity guards; this old trace alone never supplies binding authority.'}
    (run/'matching-observation.json').write_text(json.dumps(matching,indent=2)+'\n')
    inputs=[ROOT/'config/technology/P02-candidates.json',ROOT/'Makefile',ROOT/'tests/technology/test_probe_tools.py']
    inputs+=list((ROOT/'scripts/technology').glob('*.py'))
    inputs+=[p for p in (ROOT/'experiments/P02').iterdir() if p.is_file()]
    inputs+=list((ROOT/'experiments/P02/topology').glob('*'))
    inputs+=[p for folder in ('editor-next','cartographic','actual-map','routing') for p in (ROOT/'experiments/P02'/folder).rglob('*') if p.is_file()]
    report={'run_id':rid,'checked_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'record_integrity_passed':not errors,'errors':errors,'selected_runs':selected,'commands':commands,
            'inputs_sha256':{str(p.relative_to(ROOT)):sha(p) for p in inputs},
            'artifacts_sha256':{p.name:sha(p) for p in run.iterdir() if p.is_file()},
            'scope':'Current evidence integrity and retained-resource ownership; existing tests/probes reused without duplicate execution. Not full P02 or production acceptance.',
            'phase_complete':False,'complete_p02_work_packages':[k for k,v in json.loads((ROOT/'execution/STATE.json').read_text())['work_packages'].items() if k.startswith('P02-') and v['status']=='locally_verified'], 'complete_p02_scenarios':[k for k,v in json.loads((ROOT/'execution/STATE.json').read_text())['scenarios'].items() if k.startswith('P02-') and v['status']=='passed'],
            'known_open_gates':['Native Terra Draw direct-import hole/multipart gap requires the tested composition/document adapter; never feed unsupported composite geometry directly to the native editor',
                                'Physical Android/iOS touch-device proof remains open; isolated browser emulation is separate evidence',
                                'Complex-script visual shaping requires explicit visual inspection in addition to rendered feature/glyph/network assertions',
                                'Remaining engine/editor decisions and final ADR lock; bounded topology/geodesy work is accepted, national performance remains unproven',
                                'Real source rights/quality admission and production/operator gates'],
            'production_ready':False}
    (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    index={'schema_version':1,'status':'in_progress','updated_at_utc':report['checked_at_utc'],
           'current_review_path':str((run/'report.json').relative_to(ROOT)),'current_review_sha256':sha(run/'report.json'),
           'record_integrity_passed':not errors,'full_phase_acceptance':False,'production_ready':False}
    (ROOT/'evidence/P02/PROGRESS.json').write_text(json.dumps(index,indent=2)+'\n')
    print(json.dumps(index,indent=2));return bool(errors)


if __name__=='__main__':raise SystemExit(main())
