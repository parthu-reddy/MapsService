#!/usr/bin/env python3
"""Reusable P06-W01 native archive inventory; isolated tiny owned fixtures only."""
from pathlib import Path
import datetime as dt
import hashlib
import io
import json
import math
import os
import shutil
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools'))
from source_intake import ingest
sys.path.insert(0, str(ROOT/'scripts/basemap'))
from build import bundle_inputs

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def now(): return dt.datetime.now(dt.timezone.utc).isoformat()
def main():
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run = ROOT/'evidence/P06/archive-runs'/stamp; run.mkdir(parents=True)
    runtime = ROOT/'.tools/P06'/stamp; runtime.mkdir(parents=True,mode=0o700)
    acquisition = runtime/'acquisition'; acquisition.mkdir()
    bundles = run/'bundles'; bundles.mkdir()
    report = dict(status='failed',started_at_utc=now(),commands=[],errors=[],cases_passed=[],production_ready=False,
                  scope='P06-W01 synthetic tile schema/profile, buffered quantised geometry and reproducible bounded archive engineering. No full P06 scenario, hosting, renderer, actual-source or production acceptance.')
    inputs = [Path(__file__), *list((ROOT/'scripts/basemap').glob('*.py')), ROOT/'scripts/basemap/decode.mjs',
              *list((ROOT/'pipelines/basemap').glob('*')), *list((ROOT/'tests/fixtures/basemap').glob('*')),
              ROOT/'tools/source_intake.py', ROOT/'go.mod', ROOT/'go.sum', ROOT/'config/technology/P02-candidates.json',
              ROOT/'experiments/P02/package-lock.json', ROOT/'experiments/P02/requirements-tools-darwin-arm64.lock']
    inputs += list((ROOT/'cmd/maps-basemap-prepare').glob('*.go')) + list((ROOT/'internal/ingestion').glob('*.go'))
    report['inputs_sha256'] = {str(p.relative_to(ROOT)):sha(p) for p in inputs if p.is_file()}
    report['original_source_sha256'] = {name:sha(ROOT/name) for name in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']}
    env = dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'),GOFLAGS='-mod=readonly')
    go = str(ROOT/'.tools/go/go1.27.2-darwin-arm64/go/bin/go'); cli = runtime/'maps-basemap-prepare'
    def call(name,argv,success=True,timeout=180):
        start=now()
        try:
            p=subprocess.run(argv,cwd=ROOT,env=env,text=True,capture_output=True,timeout=timeout)
            code,out,err=p.returncode,p.stdout,p.stderr
        except subprocess.TimeoutExpired as e:
            code,out,err=124,e.stdout or '', 'Bounded command timed out'
            if isinstance(out,bytes):out=out.decode(errors='replace')
        (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err)
        report['commands'].append(dict(name=name,argv=argv,expected_exit='zero' if success else 'nonzero',exit_code=code,started_at_utc=start,finished_at_utc=now()))
        if (success and code) or (not success and not code):raise ValueError(name+' unexpected exit; logs retained')
        return out
    def prepared(name,body,success=True,synthetic=True):
        manifest,path=ingest(acquisition,dict(source_id='basemap-'+name,synthetic=True,crs_declared='EPSG:4326'),io.BytesIO(body.encode()))
        target=acquisition/(name+'.json');target.write_bytes(path.read_bytes())
        if not synthetic:
            value=json.loads(target.read_text());value['synthetic']=False;target.write_text(json.dumps(value))
        release=str(uuid.uuid4())
        args=[str(cli),'--root',str(acquisition),'--manifest',name+'.json','--config','osm-config.json','--release',release,'--output-root',str(bundles)]
        call('prepare-'+name,args,success=success)
        return bundles/release,args
    def archive(name,bundle,success=True):
        out=run/name
        call('archive-'+name,[sys.executable,str(ROOT/'scripts/basemap/build.py'),'--bundle',str(bundle),'--output',str(out)],success=success)
        r=json.loads((out/'report.json').read_text())
        if r['status'] != ('passed' if success else 'failed'):raise ValueError('build report status '+name)
        report.setdefault('builds',{})[name]=str((out/'report.json').relative_to(ROOT))
        return r
    try:
        before=call('existing-resources',['docker','ps','--all','--quiet','--no-trunc']).splitlines()
        call('go-race',[go,'test','-race','-count=1','-json','./internal/ingestion','./cmd/maps-basemap-prepare'])
        call('go-vet',[go,'vet','./cmd/maps-basemap-prepare'])
        call('build-cli',[go,'build','-trimpath','-buildvcs=false','-o',str(cli),'./cmd/maps-basemap-prepare'])
        report['binary_sha256']=sha(cli)
        shutil.copyfile(ROOT/'tests/fixtures/basemap/osm-config.json',acquisition/'osm-config.json')
        raw=(ROOT/'tests/fixtures/basemap/region.osm').read_text()
        base,args=prepared('base',raw)
        if (base/'source.osm').read_text()!=raw:raise ValueError('source XML changed')
        call('prepare-conflict',args,success=False)
        prepared('missing-reference',raw.replace('<nd ref="10"/>','<nd ref="999"/>',1),success=False)
        prepared('actual-unadmitted',raw,success=False,synthetic=False)
        traversal=args.copy();traversal[traversal.index('--manifest')+1]='../outside.json'
        call('prepare-traversal',traversal,success=False)
        damaged=json.loads((base/'source-manifest.json').read_text());p=acquisition/damaged['original_object_uri']
        saved=p.read_bytes();p.chmod(0o600);p.write_bytes(saved.replace(b'Synthetic City',b'Synthetic Citz'));p.chmod(0o400)
        call('prepare-corrupt-object',args,success=False)
        p.chmod(0o600);p.write_bytes(saved);p.chmod(0o400)
        for name,code in [('conflict','ARTIFACT_CONFLICT'),('missing-reference','OSM_MISSING_REFERENCE'),('actual-unadmitted','SOURCE_NOT_ADMITTED'),('traversal','INPUT_UNAVAILABLE'),('corrupt-object','HASH_MISMATCH')]:
            if json.loads((run/('prepare-'+name+'.stdout')).read_text())['issue']['code']!=code:raise ValueError('wrong input rejection '+name)
        report['cases_passed'].append('GoAcquiredIdentityAndRejectedInputs')
        for kind in ['hash','path','role','actual']:
            bad=run/('bad-bundle-'+kind);shutil.copytree(base,bad)
            for file in bad.iterdir():file.chmod(0o600)
            if kind=='hash':(bad/'source.osm').write_text(raw.replace('Synthetic City','Changed'))
            elif kind=='path':
                m=json.loads((bad/'build-inputs.json').read_text());m['artifacts_sha256']['../outside']=m['artifacts_sha256'].pop('source.osm');(bad/'build-inputs.json').write_text(json.dumps(m))
            elif kind=='role':
                m=json.loads((bad/'build-inputs.json').read_text());m['input_roles']['basemap']='features.geojson';(bad/'build-inputs.json').write_text(json.dumps(m))
            else:
                m=json.loads((bad/'source-manifest.json').read_text());m['synthetic']=False;(bad/'source-manifest.json').write_text(json.dumps(m))
            try:bundle_inputs(bad)
            except ValueError:pass
            else:raise ValueError('corrupt bundle accepted '+kind)
        report['cases_passed'].append('BundleLineageAndClosedArtifactPaths')
        first=archive('build-a',base);second=archive('build-b',base)
        if first['semantic_sha256']!=second['semantic_sha256']:raise ValueError('semantic builds differ')
        report['reproducibility']=dict(semantic_sha256=first['semantic_sha256'],archive_hashes=[first['archive']['sha256'],second['archive']['sha256']],
                                      byte_identical=first['archive']['sha256']==second['archive']['sha256'],policy='decoded semantic equality for every tile; raw bytes recorded')
        if first['bundle_inputs_sha256']!=second['bundle_inputs_sha256'] or first['pbf_sha256']!=second['pbf_sha256']:raise ValueError('isolated build input drift')
        metadata=first['archive']['metadata']
        if int(metadata['minzoom'])!=0 or int(metadata['maxzoom'])!=14 or list(map(float,metadata['bounds'].split(',')))!=[77.58,12.96,77.62,13.0]:raise ValueError('archive metadata bounds/zoom')
        call('occupied-output',[sys.executable,str(ROOT/'scripts/basemap/build.py'),'--bundle',str(base),'--output',str(run/'build-a')],success=False)
        if sha(run/'build-a/archive/basemap.mbtiles')!=first['archive']['sha256']:raise ValueError('existing archive changed')
        report['cases_passed'].append('IsolatedBuildsAndNoClobber')
        tiles=json.loads((run/'build-a/semantic-tiles.json').read_text())['tiles'];oracle=json.loads((ROOT/'tests/fixtures/basemap/oracle.json').read_text())
        def refs(zoom,layer):return {f['properties']['feature_ref'] for t in tiles if t['z']==zoom for f in t['layers'].get(layer,[])}
        for layer,expected in oracle['z14_references'].items():
            if refs(14,layer)!=set(expected):raise ValueError('independent layer oracle '+layer+': '+str(refs(14,layer)))
        for row in oracle['zoom_transitions']:
            if row['ref'] in refs(row['absent'],row['layer']) or row['ref'] not in refs(row['present'],row['layer']):raise ValueError('independent zoom oracle '+str(row))
        properties=[f['properties'] for t in tiles if t['z']==14 for fs in t['layers'].values() for f in fs]
        city=next(p for p in properties if p['feature_ref']=='osm:node:1')
        if city['name:hi']!='परीक्षण' or city['name:kn']!='ಪರೀಕ್ಷೆ':raise ValueError('Unicode changed')
        bench=next(p for p in properties if p['feature_ref']=='osm:node:4')
        if 'name' in bench:raise ValueError('invented unknown name')
        large=next(p for p in properties if p['feature_ref']=='osm:way:9007199254740993')
        if large['osm_id']!='9007199254740993':raise ValueError('large ID precision loss')
        road=next(p for p in properties if p['feature_ref']=='osm:way:1')
        if any(road[k]!=v for k,v in dict(bridge='yes',layer='1',oneway='yes',access='private').items()):raise ValueError('grade/access changed')
        report['cases_passed'].append('SevenLayerIdentityTypesNamesAndZoomOracle')
        def feature(address,layer,ref):
            tile=next(t for t in tiles if [t['z'],t['x'],t['y']]==address)
            return next(f for f in tile['layers'][layer] if f['properties']['feature_ref']==ref)
        point=oracle['point'];geom=feature(point['tile'],'labels',point['ref'])['geometry'];px,py=geom[0][0];z,x,y=point['tile']
        expected_x=(point['lon']+180)/360*2**z*4096-x*4096
        expected_y=(1-math.asinh(math.tan(math.radians(point['lat'])))/math.pi)/2*2**z*4096-y*4096
        if abs(px-expected_x)>1 or abs(py-expected_y)>1:raise ValueError('independent Mercator quantisation oracle')
        hole=oracle['polygon_hole'];rings=feature(hole['tile'],'water',hole['ref'])['geometry']
        if len(rings)!=hole['rings']:raise ValueError('polygon hole lost')
        area=lambda ring:sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(ring,ring[1:]))
        if area(rings[0])*area(rings[1])>=0:raise ValueError('polygon hole winding')
        seam=oracle['seam'];left=feature(seam['tiles'][0],'roads',seam['ref'])['geometry'];right=feature(seam['tiles'][1],'roads',seam['ref'])['geometry']
        if max(p[0] for part in left for p in part)<=4096 or min(p[0] for part in right for p in part)>=0:raise ValueError('missing seam buffer')
        left_y={p[1] for part in left for p in part};right_y={p[1] for part in right for p in part}
        if left_y!=right_y:raise ValueError('horizontal seam geometry does not agree')
        corner=refs(14,'labels')
        if 'osm:node:3' not in corner:raise ValueError('corner label lost')
        report['geometry_oracles']=dict(point_expected=[expected_x,expected_y],point_observed=[px,py],water_rings=rings,seam_left=left,seam_right=right)
        report['cases_passed'].append('QuantisedPointPolygonHoleAndBufferedSeam')
        density=[(f'dense-{n}',n,True) for n in oracle['limits']['dense_success_boundaries']]
        density.append(('dense-129',oracle['limits']['dense_rejected_boundaries'],False))
        for name,count,ok in density:
            extra=''.join(f'<way id="{600+i}" version="1"><nd ref="10"/><nd ref="11"/><tag k="boundary" v="administrative"/><tag k="admin_level" v="6"/></way>\n' for i in range(count))
            body='<osm version="0.6"><node id="10" lon="77.58" lat="12.975" version="1"/><node id="11" lon="77.62" lat="12.975" version="1"/>'+extra+'</osm>'
            dense,_=prepared(name,body)
            result=archive(name,dense,success=ok)
            if ok:
                observed=json.loads((run/name/'semantic-tiles.json').read_text())['tiles']
                found={f['properties']['feature_ref'] for t in observed if t['z']==14 for f in t['layers'].get('boundaries',[])}
                if found!={'osm:way:'+str(600+i) for i in range(count)}:raise ValueError('mandatory dense boundaries dropped')
                if max(sum(len(fs) for fs in t['layers'].values()) for t in observed)!=count:raise ValueError('dense boundary count does not reach oracle')
            else:
                if (run/name/'candidate.json').exists():raise ValueError('dense failure advertised candidate')
                if result.get('worker_state',{}).get('ExitCode')!=0 or 'dense tile' not in (run/name/'decode-all.stderr').read_text():raise ValueError('wrong dense rejection')
        report['cases_passed'].append('DenseBoundariesPreservedOrWholeCandidateRejected')
        invalid,_=prepared('invalid-polygon',raw.replace('<nd ref="30"/><nd ref="31"/><nd ref="32"/><nd ref="33"/><nd ref="30"/>','<nd ref="30"/><nd ref="32"/><nd ref="31"/><nd ref="33"/><nd ref="30"/>'))
        failed=archive('invalid-polygon',invalid,success=False)
        if (run/'invalid-polygon/candidate.json').exists():raise ValueError('invalid polygon advertised candidate')
        if failed.get('worker_state',{}).get('ExitCode')!=1 or 'Invalid source polygon' not in (run/'invalid-polygon/build-archive.stdout').read_text()+(run/'invalid-polygon/build-archive.stderr').read_text():raise ValueError('wrong polygon rejection')
        report['cases_passed'].append('InvalidPolygonFailsClosed')
        after=call('existing-resources-after',['docker','ps','--all','--quiet','--no-trunc']).splitlines()
        if not set(before)<=set(after):raise ValueError('unrelated resource disappeared')
        if report['original_source_sha256']!={name:sha(ROOT/name) for name in report['original_source_sha256']}:raise ValueError('original source changed')
        report['cases_passed'].append('OriginalsAndExistingResourcesPreserved')
        report['status']='passed'
    except Exception as e:report['errors'].append(type(e).__name__+': '+str(e))
    report['finished_at_utc']=now()
    report['artifacts_sha256']={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()}
    (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],cases_passed=report['cases_passed'],errors=report['errors'],evidence=str(run.relative_to(ROOT))),indent=2))
    return report['status']!='passed'

if __name__=='__main__':sys.exit(main())
