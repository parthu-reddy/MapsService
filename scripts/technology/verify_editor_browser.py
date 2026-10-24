#!/usr/bin/env python3
"""Verify saved, UI-observed editor results; this script does not drive a browser."""
from pathlib import Path
import datetime
import hashlib
import json
import math
import sys

ROOT=Path(__file__).resolve().parents[2]


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def area(ring):
    x,y=ring[0]
    return abs(sum((a[0]-x)*(b[1]-y)-(b[0]-x)*(a[1]-y) for a,b in zip(ring,ring[1:])))/2


def contains(ring,point):
    x,y=point;inside=False
    for a,b in zip(ring,ring[1:]):
        if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:inside=not inside
    return inside


def main():
    raw=(ROOT/sys.argv[1]).resolve();raw.relative_to(ROOT/'evidence/P02/editor-browser')
    context=json.loads((raw/'context.json').read_text())
    rows=json.loads((raw/'observations-final-build.json').read_text())
    by={row['step']:row for row in rows};g=lambda step:by[step]['geometry']
    checks=[]
    def check(name,ok):checks.append({'name':name,'passed':bool(ok)})
    outer=[[77.59,12.97],[77.606,12.97],[77.606,12.983],[77.59,12.983],[77.59,12.97]]
    hole=[[77.594,12.974],[77.594,12.979],[77.602,12.979],[77.602,12.974],[77.594,12.974]]
    second=[[77.61,12.97],[77.62,12.97],[77.62,12.98],[77.61,12.98],[77.61,12.97]]
    props={'arbitrary':{'reviewed':True,'nullable':None,'ಕನ್ನಡ':'हिन्दी'},'contractor':'optional example'}
    polygon=g('polygon_initial');multi=g('multipart_initial');dragged=g('native_drag')
    check('initial polygon equals independent coordinate fixture',polygon['geometry']=={'type':'Polygon','coordinates':[outer,hole]})
    # Rectangle arithmetic is a planar fixture oracle in degrees squared, not a geodesic area claim.
    check('hole area equals 0.016*0.013 - 0.008*0.005',math.isclose(area(outer)-area(hole),0.000168,rel_tol=0,abs_tol=1e-14))
    check('known hole point is excluded',contains(outer,[77.598,12.976]) and contains(hole,[77.598,12.976]))
    check('polygon save/reload exact',g('polygon_reload')==polygon)
    check('initial multipart equals independent coordinate fixture',multi['geometry']=={'type':'MultiPolygon','coordinates':[[outer,hole],[second]]})
    check('native midpoint inserts one vertex',len(g('native_insert')['geometry']['coordinates'][1][0])==6)
    check('native drag changes inserted geometry',dragged!=g('native_insert'))
    check('native vertex delete restores original multipart',g('native_delete')==multi)
    check('undo restores deleted edited vertex',g('undo_delete')==dragged)
    check('style preserves unsaved draft',g('style_with_unsaved_draft')==dragged)
    check('redo works after style change',g('redo_after_style')==multi)
    check('undo works after style change',g('undo_after_style')==dragged)
    check('native drag remains usable after style change',g('native_drag_after_style')!=dragged)
    check('undo after style drag restores exact draft',g('undo_drag_after_style')==dragged)
    check('multipart save/reload exact',g('multipart_save_reload')==dragged)
    keyboard=g('keyboard_only_hole_edit');expected=json.loads(json.dumps(dragged))
    expected['geometry']['coordinates'][0][1][0]=[77.595,12.975]
    expected['geometry']['coordinates'][0][1][-1]=[77.595,12.975]
    check('native keyboard-only hole edit changes exactly selected vertex and ring closure',keyboard==expected)
    check('native keyboard-only undo restores exact draft',g('keyboard_only_undo')==dragged)
    if 'keyboard_insert' in by:
        check('every observed step is unique and independently persisted',len(by)==len(rows) and all(json.loads((raw/('step-'+row['step']+'.json')).read_text())==row for row in rows))
        inserted_hole=json.loads(json.dumps(expected))
        inserted_hole['geometry']['coordinates'][0][1].insert(1,[77.5945,12.977])
        check('keyboard insert applies an independently specified midpoint to the selected hole only',g('keyboard_insert')==inserted_hole)
        check('keyboard remove restores the edited hole exactly',g('keyboard_remove')==expected)
        check('keyboard undo restores removed midpoint',g('keyboard_undo_remove')==inserted_hole)
        check('keyboard undo insertion restores hole coordinate edit',g('keyboard_undo_insert')==expected)
        check('button deletion reaches four then three vertices',len(g('button_delete_to_four')['geometry']['coordinates'][1][0])==5 and len(g('button_delete_to_triangle')['geometry']['coordinates'][1][0])==4)
        check('minimum triangle deletion is rejected without changing geometry','three vertices' in by['button_reject_triangle_delete']['status'] and g('button_reject_triangle_delete')==g('button_delete_to_triangle'))
        check('rejected deletion adds no undo history',g('button_undo_triangle')==g('button_delete_to_four'))
        check('button deletion undo restores the complete saved draft',g('button_undo_to_saved')==dragged)
        expected_narrow=json.loads(json.dumps(dragged))
        expected_narrow['geometry']['coordinates'][1][0].insert(1,[77.615,12.97])
        check('narrow viewport insertion accepts exact adapter-precision midpoint',g('narrow_button_insert')==expected_narrow and by['narrow_button_insert']['status']=='Vertex inserted')
        check('narrow viewport button deletion restores exact draft',g('narrow_button_remove')==dragged)
        check('narrow viewport undo deletion restores midpoint',g('narrow_undo_remove')==expected_narrow)
        check('narrow viewport undo insertion restores exact draft',g('narrow_undo_insert')==dragged)
        check('both labelled vertex buttons have 44px minimum height',len(context['button_metrics'])==2 and all(row['rect']['height']>=44 for row in context['button_metrics']))
    check('longitude 181 is rejected by actual rendered input',context['invalid_range']['rangeOverflow'] and not context['invalid_range']['valid'])
    check('rejected longitude does not change geometry',g('reject_longitude_range')==dragged)
    check('empty coordinate is rejected by actual rendered input',context['invalid_empty']['valueMissing'] and not context['invalid_empty']['valid'])
    check('rejected empty coordinate does not change geometry',g('reject_empty_coordinate')==dragged)
    check('save/reload starts a new history boundary',by['reload_history_boundary']['status']=='No undo available' and g('reload_history_boundary')==dragged)
    check('repeated style changes preserve geometry',all(g(step)==dragged for step in ['repeat_style_1','repeat_style_2','final_light_style','final_component_selection']))
    multipart_rows=[row for row in rows if row['geometry']['geometry']['type']=='MultiPolygon' and
                    (not row['step'].startswith('keyboard') or row['step']=='keyboard_only_undo')]
    check('all other multipart edits preserve untouched first component',all(row['geometry']['geometry']['coordinates'][0]==[outer,hole] for row in multipart_rows))
    check('gap never becomes a connecting polygon',all(not any(contains(part[0],[77.608,12.975]) for part in row['geometry']['geometry']['coordinates']) for row in multipart_rows))
    check('all observed features preserve identity and arbitrary metadata',all(row['geometry']['id']=='area-fixture' and row['geometry']['properties']==props for row in rows))
    narrow=context['narrow_layout']
    check('390px viewport has usable map and no horizontal overflow',narrow['viewport']==[390,844] and narrow['map']['width']==390 and narrow['map']['height']>=280 and not narrow['horizontalOverflow'])
    check('final browser run has zero captured warnings/errors',json.loads((raw/'console-final-build.json').read_text())==[])
    build_path=ROOT/context['final_build_report'];build=json.loads(build_path.read_text())
    check('browser build inputs are current',all(sha(ROOT/p)==value for p,value in build['inputs_sha256'].items()))
    check('served assets match browser build',all(sha(ROOT/'.tools/P02/editor-preview'/p)==value for p,value in build['assets_sha256'].items()))
    rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P02/editor-browser-verification'/rid;run.mkdir(parents=True)
    (run/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
    inputs=[Path(__file__),build_path,*[p for p in raw.iterdir() if p.is_file()]]
    for key in ['failed_run_path','collector_failure_path']:
        if context.get(key):
            failed=(ROOT/context[key]).resolve();failed.relative_to(ROOT/'evidence/P02/editor-browser')
            inputs.extend(p for p in failed.iterdir() if p.is_file())
    inputs.extend(ROOT/p for p in build['inputs_sha256'])
    errors=[row['name'] for row in checks if not row['passed']]
    report={'outcome':'failed' if errors else 'passed_supporting_editor_checks','errors':errors,
            'checked_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'command':['python3','scripts/technology/verify_editor_browser.py',str(raw.relative_to(ROOT))],
            'browser_run_path':str(raw.relative_to(ROOT)),'build_report':str(build_path.relative_to(ROOT)),
            'assertions':len(checks),'passed':len(checks)-len(errors),
            'inputs_sha256':{str(p.relative_to(ROOT)):sha(p) for p in inputs},
            'artifacts_sha256':{'checks.json':sha(run/'checks.json')},
            'scope':'Actual rendered synthetic editor interactions, UI-observed geometry checks and screenshots; no full scenario or phase acceptance',
            'plan_scenarios':{'P02-T004':'partial; existing hole edit/reload only; new-ring drawing still open',
                              'P02-T005':'partial; native add/edit/remove and reload passed; durable component identity open',
                              'P02-T006':'supporting sequence passed; dependency acceptance and drawing lifecycle still open',
                              'P02-T007':'partial; real keyboard path passed; physical touch blocked'},
            'complete_p02_scenarios':[],'phase_complete':False,'production_ready':False}
    (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'outcome':report['outcome'],'assertions':len(checks),'passed':report['passed'],'errors':errors,'report':str((run/'report.json').relative_to(ROOT))},indent=2))
    return bool(errors)


if __name__=='__main__':raise SystemExit(main())
