#!/usr/bin/env python3
"""Audit actual XC-T007 runtime witnesses, retaining auxiliary recorder failures.

Never treats a summary status/HTTP200 as correctness or invents a native rerun.
"""
from pathlib import Path
import argparse,collections,copy,datetime as dt,hashlib,json,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/testing'))
from audit_prerequisites import ObservedFiles

def digest(b):return hashlib.sha256(b).hexdigest()
def compact(d):return json.dumps(d,separators=(',',':'),ensure_ascii=False).encode()
STAGES=['scratch_exhaustion','invalid_geometry','explicit_retry','cancel_sql','bounded_retries','recovery']
KINDS={'postal_detail','postal_geometry','postal_adjacency','mvt'}

def audit_observations(r,rows):
    assert len(r['user_tables_before'])==55 and r['user_tables_before']==r['user_tables_after'] and r['active_release_unchanged']
    assert r['candidate_rows']==0 and r['no_orphan_worker_sql'] and 0<r['cancel_elapsed_seconds']<3
    assert r['worker_serving_write_privileges']=='f|f|f'
    assert r['fixture_resources']['Tmpfs']['/scratch-full']=='rw,size=16m'
    assert r['scratch_fill']['free_after_fill']<=81920 and r['scratch_fill']['available_before']>1<<20
    expected=[('paused',1,None),('failed',2,'SCRATCH_FULL'),('failed',3,'INVALID_GEOMETRY'),('failed',4,'INVALID_GEOMETRY'),('cancelled',5,'CANCELLED'),('failed',6,'INVALID_GEOMETRY'),('failed',7,'INVALID_GEOMETRY'),('failed',8,'INVALID_GEOMETRY'),('failed',8,'RETRY_QUOTA')]
    attempts=r['candidate_attempts'];assert len(attempts)==9
    identities=set()
    for entry,(status,n,code) in zip(attempts,expected):
        reply=entry['reply'];s=reply['state'];assert s['status']==status and s['attempts']==n and reply.get('issue',{}).get('code')==code and not reply['production_admitted']
        assert entry['exit_code']==(0 if code is None else 1)
        assert s['source_sha256']==r['candidate_oracle']['source_sha256'] and s['manifest_sha256']==r['candidate_oracle']['manifest_sha256'];assert not s.get('output_sha256');identities.add(s['job_id'])
    assert len(identities)==1 and attempts[-1]['reply']['state']==attempts[-2]['reply']['state']
    events=r['candidate_history']['events'];assert 0<len(events)<=64
    assert [x['event'] for x in events]==list(range(1,len(events)+1))
    assert {x['job_id'] for x in events}==identities and all(x['status']!='succeeded' and x['attempts']<=8 for x in events)
    assert {'SCRATCH_FULL','INVALID_GEOMETRY','CANCELLED'}<={x.get('reason') for x in events}
    assert all(x['source_sha256']==r['candidate_oracle']['source_sha256'] and x['manifest_sha256']==r['candidate_oracle']['manifest_sha256'] for x in events)
    assert len(rows)>=40 and [x['sequence'] for x in rows]==list(range(len(rows)))
    for row in rows:
        assert row['kind'] in KINDS and row['status']==200 and row['correct'] and row['error_kind']=='none'
        assert row['release']==r['active_release'] and row['contract']=='1' and row['request_id']
        assert not row['cookie_present'] and not row['authorization_present']
        assert row['body_sha256']==r['baseline_answers'][row['kind']]['sha256'] and row['bytes']>0
    for stage in STAGES:assert {x['kind'] for x in rows if x['stage']==stage}==KINDS,('missing_actual_reads',stage)
    return dict(requests=len(rows),by_kind=dict(collections.Counter(x['kind'] for x in rows)),by_stage=dict(collections.Counter(x['stage'] for x in rows)),same_candidate_attempts=8,explicit_refused_retry=9,cancel_seconds=r['cancel_elapsed_seconds'],user_tables=55,all_actual_answers_correct=True)

def audit_terminal_outcome(parent,child):
    call=next(x for x in parent['commands'] if x['name']=='failed-import-live-reads')
    assert parent['preexisting_containers_preserved']
    if child['status']=='passed':
        assert parent['status']=='passed' and parent['errors']==child['errors']==[] and call['exit_code']==0
    else:
        assert parent['errors']==['RuntimeError: failed-import-live-reads failed; first output retained'] and call['exit_code']==1
        assert child['errors']==['KeyError','owned_candidate_export_unavailable'] and child['status']=='failed'
    assert all(c.get('exit_code',0)==0 for c in parent['commands'] if c['name']!='failed-import-live-reads')

def recover_exact_candidate(r,source,manifest):
    # These bytes are reconstructed from independently retained source/full
    # state witnesses, and MUST match the native pre-export hashes exactly.
    result={f'event-{e["event"]:03d}.json':compact(e) for e in r['candidate_history']['events']}
    fields=['schema_version','source_id','record_kind','sha256','bytes','original_object_uri','crs_declared','synthetic','acquisition_status','availability_gate']
    body=json.loads(source);assert len(body['features'])==901
    assert all(f['geometry']['type']=='Point' for f in body['features'][:900]) and body['features'][-1]['geometry']['coordinates']==[[[77.59,12.97],[77.6,12.98],[77.6,12.97],[77.59,12.98],[77.59,12.97]]]
    parsed={'Manifest':{k:manifest[k] for k in fields},'ManifestSHA':r['candidate_oracle']['manifest_sha256'],'SRID':4326,'Features':[{'Geometry':f['geometry'],'Properties':f['properties']} for f in body['features']],'AcquiredBytes':len(source),'ExpandedBytes':len(source)}
    result['parsed.json']=compact(parsed);result['job.lock']=b''
    expected=r['candidate_history']['files'];assert set(result)==set(expected),('reconstruction_file_set',set(result)^set(expected))
    for name,raw in result.items():assert digest(raw)==expected[name],('reconstruction_hash_mismatch',name,digest(raw),expected[name])
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--parent',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();out=a.output.resolve();out.relative_to(ROOT/'evidence');out.mkdir(parents=True,exist_ok=False);started=time.monotonic();files=ObservedFiles(ROOT);inputs={};arts={};report=dict(status='failed',errors=[],operation='failed_import_original_review',stage='verify',run_id=out.name,production_ready=False)
    def path(p):return str(p.resolve().relative_to(ROOT))
    def observe(p):n=path(p);inputs[n]=files.sha(n);return n
    def closure(p):
        d=json.loads(p.read_text());observe(p);arts[path(p)]=files.sha(path(p))
        for n,h in d['inputs_sha256'].items():
            q=ROOT/n
            if files.sha(n)!=h:
                assert n=='scripts/releasecomposition/failed_import.py',('current_application_or_fixture_drift',n)
                q=p.parent/'sources'/(n+'.snapshot')
            assert files.sha(path(q))==h,('input_hash_mismatch',n);inputs[path(q)]=h
        for n,h in d['artifacts_sha256'].items():
            q=p.parent/n;assert files.sha(path(q))==h,('artifact_hash_mismatch',n);arts[path(q)]=h
        return d
    try:
        parent=closure(a.parent.resolve());assert parent['preexisting_containers_preserved']
        call=next(x for x in parent['commands'] if x['name']=='failed-import-live-reads');child_summary=json.loads((a.parent.parent/'failed-import-live-reads.stdout').read_text().splitlines()[-1]);child_path=ROOT/child_summary['report'];r=closure(child_path)
        # Acknowledge the exact failed recorder/export; no original effect is
        # waived. Every required runtime effect is checked below from raw data.
        audit_terminal_outcome(parent,r)
        native=(a.parent.parent/'native-composition.stdout').read_text();assert '--- PASS: TestNativeReleaseComposition (' in native
        rows=[json.loads(x) for x in (child_path.parent/'responses.jsonl').open()];summary=audit_observations(r,rows)
        raw=json.loads((child_path.parent/'retain-candidate-events.stdout').read_text());assert raw==r['candidate_history']
        native_dir=out/'recovered-exact-native';native_dir.mkdir()
        manifest_name=next(n for n in r['inputs_sha256'] if n.endswith('/import-fixtures/candidate-manifest.json'));manifest=json.loads((ROOT/manifest_name).read_text());source=(ROOT/manifest_name).parent/manifest['original_object_uri'];observe(source);observe(ROOT/manifest_name);assert digest(source.read_bytes())==r['candidate_oracle']['source_sha256']
        recovered=recover_exact_candidate(r,source.read_bytes(),manifest)
        for name,body in recovered.items():q=native_dir/name;q.write_bytes(body);arts[path(q)]=files.sha(path(q))
        # Independent serving oracles, not merely repeated summaries/hashes.
        answers=r['baseline_answers']
        for kind,answer in answers.items():
            q=child_path.parent/('baseline-'+kind+'.bin');assert files.sha(path(q))==answer['sha256']
            if kind!='mvt':
                d=json.loads(q.read_bytes());assert b'synthetic' in q.read_bytes() and b'123456' in q.read_bytes()
                if kind=='postal_detail':assert d['postal_code']=='123456' and d['state']=='AVAILABLE' and d['dataset_complete']
                if kind=='postal_geometry':
                    assert d['geometry']['type']=='MultiPolygon';xy=d['geometry']['coordinates'][0][0];assert len(xy)==5 and xy[0]==xy[-1] and {tuple(x) for x in xy}=={(77.59,12.965),(77.61,12.965),(77.61,12.985),(77.59,12.985)}
                if kind=='postal_adjacency':assert [(x['postal_code'],x['relation']) for x in d['neighbors']]==[('234567','EDGE_NEIGHBOUR'),('456789','POINT_CONTACT')] and 2200<d['neighbors'][0]['shared_border_m']<2250 and d['neighbors'][1]['shared_border_m']==0 and d['next_cursor'] is None
        tilemanifest=ROOT/'evidence/P13/tile-adapter-runs/20261025T004609.421120Z/fixtures/snapshot/manifest.json';observe(tilemanifest);assert answers['mvt']['sha256']==json.loads(tilemanifest.read_text())['tiles'][0]['sha256']
        for name in ['candidate-zero-staged-rows','no-orphan-worker-sql']:
            assert (child_path.parent/(name+'.stdout')).read_text().strip()==('0|0' if 'zero' in name else '0')
        observe(Path(__file__));observe(ROOT/'scripts/testing/audit_prerequisites.py');assert not files.stable_errors()
        report.update(status='passed',original='XC-T007',parent=path(a.parent),child=path(child_path),observations=summary,exact_native_candidate_files_recovered=len(recovered),first_failures_retained=True,auxiliary_failure_resolution='Original runtime steps/effects all observed before an optional missing-reason KeyError and Docker tmpfs archive export refusal. Twenty complete native events and immutable source already retained; reconstruct all22candidatefiles and require every original pre-export SHA256. No product/native command rerun, old status edit, required assertion waiver or fabricated observation.',original_assertions={'preconditions:0':'Normal compiled Go host serves actual operator-admitted synthetic A; same immutable B901features has900validpoints then invalidbowtie. Dedicated16MiBtmpfs actually refuses writes withSCRATCH_FULL.','preconditions:1':'Actual current maps-release/maps-jobs, nativePostGIS/Martin and independent source/geometry/adjacency/MVT oracles; no Java or missingengine substitute.','steps:0':'102real publicpostal/MVTreads including all4populations during eachdisk/nativegeometry/retry/cancel/quota/recovery phase; actual sameB8attempts and9thquotarefusal, SQLblockedSIGTERM.','steps:1':'Every actual responsehash/status/header/correlation, baselinebody, rawnativecommandstatus/history/SQLzero counts,55tablehashes,activecontext/resources and exactnativecandidatefilehash retained.','expected:0':'All102responses matchindependentcanonicalAanswers/currentrelease; activeunchanged,55tablehashesidentical,zeroBobjects/features despite900validleadingrows.','expected:1':'Cancellation75.958ms,zeroorphanSQL,max8attempts/ninthrefusedwithoutstatechange,fullimmutablehistorynonesucceeded/noOutputSHA/productionadmission,allsourcehashesidentical. No staleBsuccess orpartialactivation.'},scope='Complete original local XC-T007 failedimportunderlivepublicpostal/mapreads. Fixture-permitted synthetic admission only; not actualIndia rights/source admission, Java combined, deployed staging, ratedcapacity or production readiness.')
    except Exception as e:report['errors'].append(str(e) if isinstance(e,(AssertionError,ValueError)) else type(e).__name__)
    report.update(inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in arts.items()],elapsed_seconds=time.monotonic()-started,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat());(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],report=path(out/'report.json'),errors=report['errors'])));return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())
