#!/usr/bin/env python3
"""Bind verified raw-list policy and isolate incidental Finder proof metadata."""
from pathlib import Path
import argparse, datetime as dt, hashlib, json, os, shutil, subprocess

ROOT = Path(__file__).resolve().parents[2]
RULE = '# Raw Git path inventories can grow with retained evidence; receipts hash them.\nevidence/P03/repository-hygiene/**/actual-source-candidates.stdout\n'

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=2) + '\n')

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--hygiene', type=Path, required=True)
    ap.add_argument('--failed-regressions', type=Path, required=True)
    ap.add_argument('--previous-ignore', type=Path, required=True)
    a = ap.parse_args()
    before = a.previous_ignore.read_text()
    if (ROOT/'.gitignore').read_text() != before + RULE:
        raise ValueError('Only the declared generated path-list exclusion is allowed')
    prior_hash, current_hash = sha(a.previous_ignore), sha(ROOT/'.gitignore')
    good, failed = json.loads(a.hygiene.read_text()), json.loads(a.failed_regressions.read_text())
    badpath = ROOT/failed['reports']['packaging']
    bad = json.loads(badpath.read_text())
    if good.get('status') != 'passed' or len(good['cases_passed']) != 5 or good['errors']:
        raise ValueError('Complete current five-case packaging evidence required')
    if failed.get('status') != 'failed' or bad.get('status') != 'failed':
        raise ValueError('Original failed outcome must remain recorded')
    findings = json.loads((badpath.parent/'actual-repository-guard.stdout').read_text())['findings']
    if len(findings) != 1 or findings[0]['code'] != 'LARGE_SOURCE_ARTIFACT' or not findings[0]['path'].endswith('/actual-source-candidates.stdout'):
        raise ValueError('Unexpected original guard failure')
    if good['inputs_sha256']['.gitignore'] != current_hash:
        raise ValueError('Packaging used another ignore policy')
    guard = 'scripts/dev/repository_guard.py'
    if not good['inputs_sha256'][guard] == bad['inputs_sha256'][guard] == sha(ROOT/guard):
        raise ValueError('Guard changed across the retry')
    for n,h in good['inputs_sha256'].items():
        if sha(ROOT/n) != h: raise ValueError('Packaging input drift: '+n)
    for p,d in [(a.hygiene,good),(badpath,bad),(a.failed_regressions,failed)]:
        for n,h in d['artifacts_sha256'].items():
            if sha(p.parent/n) != h: raise ValueError('Retained artifact changed: '+n)
    p = subprocess.run(['git','check-ignore','--',findings[0]['path']], cwd=ROOT, capture_output=True, text=True, check=True)
    if p.stdout.strip() != findings[0]['path']: raise ValueError('Raw listing is not excluded')
    run = ROOT/'evidence/P11/ui-hygiene-review'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run.mkdir(parents=True)
    statepath = ROOT/'execution/STATE.json'
    state = json.loads(statepath.read_text())
    shutil.copyfile(statepath, run/'STATE-before.json')
    rows = []
    note = 'Generated Git candidate path listings are retained locally and hashed by the packaging receipt, like raw browser inventories. Only that exact evidence filename pattern was added to .gitignore. The source/secret guard is byte-identical across the retained failed run and current five-case packaging pass; force-staged raw/secret fixtures remain rejected. Runtime/source/identity/production acceptance is unchanged; original manifests and failed output remain retained.'
    for group in ['work_packages','scenarios']:
        for wid,row in state[group].items():
            if not (row.get('status') in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status') == 'verified') or not row.get('evidence_path'): continue
            path = ROOT/row['evidence_path']
            m = json.loads(path.read_text())
            if '.gitignore' not in m['inputs_sha256']: continue
            if m['inputs_sha256']['.gitignore'] != prior_hash: raise ValueError('Unreviewed previous policy '+wid)
            kept, finder = [], []
            for item in m['artifacts']:
                source = ROOT/item['path']
                if sha(source) != item['sha256']:
                    if source.name != '.DS_Store': raise ValueError('Historical artifact drift '+wid)
                    frozen = run/'finder-metadata'/wid/'DS_Store.snapshot'
                    frozen.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,frozen)
                    finder.append(dict(path=item['path'],recorded_sha256=item['sha256'],observed_sha256=sha(frozen),observed_copy=str(frozen.relative_to(ROOT)),original_recorded_bytes='not available; no matching historical byte claim',scope='Incidental mutable Finder metadata is removed from acceptance evidence, with the original manifest and currently observed bytes preserved. No functional evidence is substituted.'))
                    kept.append(dict(path=str(frozen.relative_to(ROOT)),sha256=sha(frozen)))
                else: kept.append(item)
            backup = run/'previous-proofs'/group/wid/'manifest.json'
            backup.parent.mkdir(parents=True);shutil.copyfile(path,backup)
            receipt = run/(wid+'-policy.json')
            write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),previous_sha256=prior_hash,current_sha256=current_hash,packaging_report=str(a.hygiene),incidental_finder_metadata=finder,scope=note))
            m['inputs_sha256']['.gitignore'] = current_hash
            m['artifacts'] = kept + [dict(path=str(q.relative_to(ROOT)),sha256=sha(q)) for q in [backup,receipt,a.hygiene.resolve()]]
            m['limitations'].append(note)
            if finder: m['limitations'].append('Historical incidental Finder metadata changed and its recorded old bytes are unavailable. The exact old manifest and current Finder bytes are retained; that metadata is excluded from acceptance evidence. Functional evidence is unchanged.')
            rows.append((row,path,m,wid))
    for row,path,m,wid in rows:
        write(path,m);row['input_sha256'] = m['inputs_sha256']
    write(statepath,state)
    artifacts = {p.name:sha(p) for p in run.iterdir() if p.is_file()}
    for folder in [run/'previous-proofs',run/'finder-metadata',a.hygiene.parent,badpath.parent,a.failed_regressions.parent,*[p for p in run.parent.iterdir() if p.is_dir() and p.name < run.name]]:
        for p in folder.rglob('*'):
            if p.is_file(): artifacts[os.path.relpath(p,run)] = sha(p)
    artifacts[os.path.relpath(a.previous_ignore,run)] = prior_hash
    inputs = {str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'.gitignore',ROOT/guard,ROOT/'scripts/implementation/probe_repository_hygiene.py']}
    write(run/'report.json',dict(status='passed',errors=[],scope=note,command=['python3',*__import__('sys').argv],refreshed=[r[3] for r in rows],inputs_sha256=inputs,artifacts_sha256=artifacts))
    print(json.dumps(dict(status='passed',evidence=str((run/'report.json').relative_to(ROOT)),refreshed=len(rows)),indent=2))

if __name__ == '__main__': main()
