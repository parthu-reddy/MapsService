#!/usr/bin/env python3
"""Keep raw runs immutable; exclude incidental Finder metadata in proof copies."""
from pathlib import Path
import argparse,copy,datetime as dt,hashlib,json,os,shutil

ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def accepted(d):return (d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_')) and not d.get('errors')
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ['native','regressions','preservation']:ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args();stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P11/ui-finder-context'/stamp;run.mkdir(parents=True)
    receipt=run/'context.json';omitted=[];originals={};outputs={};inputs={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))};artifacts={}
    def retain(p,h=None):
        h=h or sha(p)
        if sha(p)!=h:raise ValueError('Functional artifact drift '+str(p))
        artifacts[os.path.relpath(p,run)]=h
    def finder(p,h):
        frozen=run/'observed-finder'/str(len(omitted))/'DS_Store.snapshot'
        frozen.parent.mkdir(parents=True)
        if p.is_file():shutil.copyfile(p,frozen);retain(frozen);observed=sha(frozen)
        else:observed=None
        omitted.append(dict(path=str(p.relative_to(ROOT)),recorded_sha256=h,observed_sha256=observed,observed_copy=str(frozen.relative_to(ROOT)) if observed else None,original_recorded_bytes='No historical byte claim; may be unavailable',scope='Incidental mutable Finder metadata only. Original raw report remains unchanged; no functional artifact or result is replaced.'))
    def normalize(path):
        path=path.resolve()
        if path in outputs:return outputs[path]
        d=json.loads(path.read_text())
        if not accepted(d):raise ValueError('Unpassed current report '+str(path))
        originals[path]=sha(path);inputs[str(path.relative_to(ROOT))]=sha(path)
        for n,h in d['inputs_sha256'].items():
            if sha(ROOT/n)!=h:raise ValueError('Input drift '+n)
        n=copy.deepcopy(d);changed=False
        for field in ['routing_report','rendered_report']:
            if d.get(field):
                q=normalize(ROOT/d[field]);n[field]=str(q.relative_to(ROOT));changed|=q!=(ROOT/d[field]).resolve()
        for field in ['browser_reports','regression_browser_reports']:
            if field in d:
                n[field]=[]
                for rel in d[field]:
                    q=normalize(ROOT/rel);n[field].append(str(q.relative_to(ROOT)));changed|=q!=(ROOT/rel).resolve()
        if isinstance(d.get('reports'),dict):
            n['reports']={}
            for key,rel in d['reports'].items():
                q=normalize(ROOT/rel);n['reports'][key]=str(q.relative_to(ROOT));changed|=q!=(ROOT/rel).resolve()
        files=[]
        for rel,h in d['artifacts_sha256'].items():
            q=(path.parent/rel).resolve()
            if q.name=='.DS_Store':finder(q,h);changed=True;continue
            if q in outputs and outputs[q]!=q:q=outputs[q];h=sha(q);changed=True
            if sha(q)!=h:raise ValueError('Functional artifact drift '+str(q))
            files.append((q,h))
        for field in ['retained_files_sha256','binary_sha256','binaries_sha256','candidate_files_sha256']:
            for rel,h in list(n.get(field,{}).items()):
                if Path(rel).name=='.DS_Store':finder(ROOT/d['runtime_directory']/rel,h);del n[field][rel];changed=True
        if not changed:outputs[path]=path;return path
        target=path.parent.with_name(path.parent.name+'-finder-context-'+stamp)/path.name
        n['artifacts_sha256']={os.path.relpath(q,target.parent):h for q,h in files}
        n['artifacts_sha256'][os.path.relpath(path,target.parent)]=sha(path)
        n['inputs_sha256'][str(path.relative_to(ROOT))]=sha(path)
        n['metadata_context']=dict(scope='Reviewed evidence copy only: omit incidental Finder metadata; original invocation, outcomes, statistics, input hashes and functional bytes are preserved.',original_report=str(path.relative_to(ROOT)),original_sha256=sha(path),receipt=str(receipt.relative_to(ROOT)))
        write(target,n);outputs[path]=target;retain(target);return target
    native=normalize(a.native);regressions=normalize(a.regressions)
    # Re-audit all preserved failed/passing run bytes, excluding only Finder.
    preserved=json.loads(a.preservation.read_text())
    if not accepted(preserved):raise ValueError('Preservation audit was not passed')
    for n,h in preserved['inputs_sha256'].items():
        if sha(ROOT/n)!=h:raise ValueError('Original preserved report/input changed '+n)
        inputs[n]=h
    for rel,h in preserved['artifacts_sha256'].items():
        q=(a.preservation.parent/rel).resolve()
        if q.name=='.DS_Store':finder(q,h)
        else:retain(q,h)
    retain(a.preservation.resolve())
    for p,h in originals.items():retain(p,h)
    for p in (ROOT/'evidence/P11/ui-recording-log/final-attempt').iterdir():
        if p.is_file():retain(p)
    write(receipt,dict(scope='Proof-context copies only. Raw reports, all failed/passing functional outcomes, sources, commands and non-Finder artifacts are unchanged. Finder metadata is not acceptance evidence; observed bytes and recorded hashes are retained without inventing historical bytes.',omitted_finder_metadata=omitted,report_copies={str(p.relative_to(ROOT)):str(q.relative_to(ROOT)) for p,q in outputs.items() if p!=q}))
    retain(receipt)
    write(run/'report.json',dict(status='passed',errors=[],command=['python3',*__import__('sys').argv],scope='Preservation/context audit only; no new functional, historical native, original scenario, source or production acceptance.',inputs_sha256=inputs,artifacts_sha256=artifacts,normalized_native=str(native.relative_to(ROOT)),normalized_regressions=str(regressions.relative_to(ROOT)),omitted_finder_entries=len(omitted)))
    print(json.dumps(dict(status='passed',evidence=str((run/'report.json').relative_to(ROOT)),native=str(native.relative_to(ROOT)),regressions=str(regressions.relative_to(ROOT)),omitted_finder_entries=len(omitted)),indent=2))
if __name__=='__main__':main()
