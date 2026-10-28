#!/usr/bin/env python3
"""Find old duplicate generated binaries using the cleanup tool's exact allowlist."""
from pathlib import Path
import datetime as dt
import argparse
import json
import time
import reclaim_builds as reclaim

ROOT = reclaim.ROOT

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--retained-artifacts',action='store_true',help='Also find large immutable retained-run artifact duplicates; APFS sharing preserves every path/hash');args=parser.parse_args()
    rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out=ROOT/'evidence/maintenance/storage-review'/rid;out.mkdir(parents=True)
    paths=[]
    for folder in ['mapexperience','directions-browser']:
        paths.extend((ROOT/'.tools'/folder).glob('*/maps-*'))
    paths.extend((ROOT/'.tools/P03/repository-hygiene').glob('*/native/image/maps-*'))
    for folder in ['image','operator-image']:
        paths.extend((ROOT/'.tools/dev').glob('test-*/'+folder+'/maps-*'))
    for phase in range(3,14):
        paths.extend((ROOT/'.tools'/('P%02d'%phase)).glob('*/*/maps-*'))
    if args.retained_artifacts:
        paths.extend(p for p in (ROOT/'evidence').rglob('*') if p.is_file() and p.stat().st_size>=1048576 and reclaim.RETAINED.fullmatch(str(p.relative_to(ROOT))))
        paths.extend((ROOT/'.tools/P03/repository-hygiene').glob('*/image.tar'))
    eligible={str(p.relative_to(ROOT)):p for p in paths if reclaim.allowed(ROOT,p) and (p.stat().st_mode&0o111 or args.retained_artifacts and p.stat().st_size>=1048576 and reclaim.RETAINED.fullmatch(str(p.relative_to(ROOT)))) and time.time()-p.stat().st_mtime>=3600}
    prior={}
    for receipt in (ROOT/'evidence/maintenance/build-reclaim-runs').glob('*/files.jsonl'):
        for line in receipt.read_text().splitlines():
            row=json.loads(line)
            # A committed clone shares storage with its source too. Without
            # remembering both, the original source plus one retained target
            # form the same duplicate group on every subsequent audit.
            for key in ('path','source'):
                name=row.get(key)
                if isinstance(name,str):prior[name]=row['sha256']
    # Already cloned immutable paths need not be replaced again. Include one
    # existing representative per prior digest to match newly generated copies.
    representatives={}
    for n,h in prior.items():
        if n in eligible:representatives.setdefault(h,n)
    selected={n:p for n,p in eligible.items() if n not in prior or n in representatives.values()}
    sizes={}
    for n,p in selected.items():sizes.setdefault(p.stat().st_size,[]).append((n,p))
    groups={};inputs={};clock=time.monotonic()
    for items in sizes.values():
        if len(items)<2:continue
        for n,p in items:
            before=reclaim.fingerprint(p);h=reclaim.sha(p)
            if before!=reclaim.fingerprint(p):raise ValueError('binary changed during audit')
            inputs[n]=h;groups.setdefault((p.stat().st_size,h),[]).append(n)
            if len(inputs)%100==0:print(json.dumps(dict(stage='hashing',files=len(inputs),elapsed_seconds=time.monotonic()-clock)),flush=True)
    values=[dict(bytes=size,sha256=h,copies=len(names),paths=names,duplicate_logical_bytes=size*(len(names)-1)) for (size,h),names in groups.items() if len(names)>1]
    for p in [Path(__file__),ROOT/'scripts/maintenance/reclaim_builds.py',ROOT/'scripts/maintenance/cleanup.py']:
        inputs[str(p.relative_to(ROOT))]=reclaim.sha(p);(out/(p.name+'.snapshot')).write_bytes(p.read_bytes())
    d=dict(status='passed',retained_artifacts=args.retained_artifacts,groups=values,duplicate_groups=len(values),duplicate_logical_bytes=sum(g['duplicate_logical_bytes'] for g in values),eligible_paths=len(eligible),hashed_paths=len(inputs)-3,elapsed_seconds=time.monotonic()-clock,inputs_sha256=inputs,artifacts_sha256={p.name:reclaim.sha(p) for p in out.iterdir()},scope='Read-only audit of old generated binaries and optionally large timestamped retained-run artifacts. APFS sharing preserves all paths, bytes and metadata, including failed evidence. Already reclaimed immutable targets excluded except one representative per digest. Logical sizes do not measure physical savings. Apply rechecks hashes, ownership, metadata, age, mounts, open files and current jobs.')
    (out/'report.json').write_text(json.dumps(d,indent=2)+'\n')
    print(json.dumps(dict(status='passed',evidence=str((out/'report.json').relative_to(ROOT)),groups=len(values),duplicate_logical_bytes=d['duplicate_logical_bytes'])),flush=True)
    return 0

if __name__=='__main__':raise SystemExit(main())
