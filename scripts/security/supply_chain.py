#!/usr/bin/env python3
"""Read-only, bounded Maps dependency inventory and vulnerability evidence.

Local image metadata/SBOMs only; no pull, build, push, container exec, Java
service operation, package upgrade or waiver. Unknown scans block launch.
"""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import time
import urllib.request

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run,install_cancellation
# One pinned Grype version for this collector and the CI scan (scripts/security/ci_scan.py).
GRYPE=ROOT/'.tools/security/grype'/json.loads((ROOT/'config/toolchain/security-scanners.json').read_text())['tools']['grype']['version']/'grype'
SCOUT=Path('/Applications/Docker.app/Contents/Resources/cli-plugins/docker-scout')


def sha(path):
    with path.open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()


def image_subjects(root=ROOT):
    stack=json.loads((root/'config/toolchain/stack-images.json').read_text())
    native=json.loads((root/'config/technology/P02-candidates.json').read_text())['images']
    return {**{k:stack[k] for k in ['postgis','gateway','cache']},
            **{k:native[k]['platforms']['linux/arm64'] for k in ['martin','valhalla','planetiler']},
            'search':'mediagis/nominatim:5.3@sha256:71ffe5c57d253a00a1f28dc7cd5397f5e352802f9ed56366d065a20f1b43eb3a'}


def grype_vulnerabilities(result):
    """Every Grype match as a gate finding; severity is lower-cased, never defaulted."""
    return [dict(id=v['vulnerability']['id'],severity=v['vulnerability']['severity'].lower(),package=v['artifact']['name'],installed=v['artifact']['version'],fix=v['vulnerability'].get('fix',{})) for v in result['matches']]


def evaluate(subjects, scans):
    """No clean claim from absent coverage, unknown severity, or failed tools."""
    reasons=[];findings=[];ids=[row['id'] for row in subjects]
    if not ids or len(ids)!=len(set(ids)):reasons.append('invalid_subject_inventory')
    indexed={row['subject']:row for row in scans}
    if len(indexed)!=len(scans) or set(indexed)!=set(ids):reasons.append('incomplete_scan_coverage')
    for subject in subjects:
        name=subject['id'];scan=indexed.get(name)
        if not re.fullmatch(r'(?:sha256:)?[0-9a-f]{64}',str(subject.get('sha256',''))):
            reasons.append('unverified_subject_identity:'+name)
        if not isinstance(subject.get('packages'),int) or subject['packages']<=0:
            reasons.append('empty_or_unknown_sbom:'+name)
        if subject.get('kind')=='image' and not re.search(r'@sha256:[0-9a-f]{64}$',subject.get('reference','')):
            reasons.append('mutable_image:'+name)
        if subject.get('kind')=='image' and subject.get('architecture') not in ['arm64','amd64']:
            reasons.append('unverified_architecture:'+name)
        if not scan:continue
        if scan.get('status')!='complete' or not scan.get('evidence_sha256') or scan.get('subject_sha256')!=subject.get('sha256'):
            reasons.append('unverified_scan:'+name);continue
        for vuln in scan.get('vulnerabilities',[]):
            severity=vuln.get('severity','unknown').lower()
            findings.append(dict(subject=name,id=vuln.get('id'),severity=severity))
            if severity in ['critical','high']:reasons.append('mandatory_vulnerability:'+name+':'+str(vuln.get('id')))
            elif severity not in ['medium','moderate','low','negligible','info']:reasons.append('unclassified_vulnerability:'+name+':'+str(vuln.get('id')))
    return dict(launch_eligible=not reasons,reasons=sorted(set(reasons)),findings=findings,
                exceptions_applied=[],scope='Known-vulnerability and immutable-image gate only. Final support/licence/threat/composed/deployment gates are separate.',production_ready=False)


def main():
    install_cancellation();ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--reuse-image-sboms',type=Path,help='reuse exact complete prior image SBOM files only; missing/failed images stay unavailable without repeating the failed index')
    ap.add_argument('--reuse-image-sbom',type=Path,help='reuse previously retained image SPDX bytes only with exact digest identity')
    args=ap.parse_args();out=args.output.resolve();out.relative_to(ROOT/'evidence');out.mkdir(parents=True,exist_ok=False)
    started=time.monotonic();run_id=secrets.token_hex(16)
    report=dict(status='running',errors=[],scan_errors=[],run_id=run_id,started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),commands=[],subjects=[],scans=[],inputs_sha256={},production_ready=False)
    env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOMAXPROCS='2',GOFLAGS='-mod=readonly',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'),
             npm_config_cache=str(ROOT/'.tools/npm-cache'),DOCKER_SCOUT_CACHE_DIR=str(ROOT/'.tools/security/scout'),GRYPE_DB_CACHE_DIR=str(ROOT/'.tools/security/grype-db'),GRYPE_CHECK_FOR_APP_UPDATE='false',GRYPE_DB_AUTO_UPDATE='false')
    def save():
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    def event(stage,cause='none',elapsed=0):
        row=dict(operation='supply_chain_review',stage=stage,run_id=run_id,elapsed_seconds=elapsed,error_kind=cause)
        with (out/'events.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
        print(json.dumps(row),flush=True)
    def observe(path):
        path=path.resolve();name=str(path.relative_to(ROOT));report['inputs_sha256'][name]=sha(path)
        p=out/'sources'/(name+'.snapshot');p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,p)
    def call(stage,argv,allowed=(0,),timeout=120):
        tick=time.monotonic();event(stage)
        try:
            result=run(list(map(str,argv)),cwd=ROOT,env=env,timeout=timeout,grace=3);code=result.returncode;stdout,stderr=result.stdout,result.stderr
        except subprocess.TimeoutExpired as error:
            code=124;stdout=error.stdout or '';stderr=error.stderr or ''
            if isinstance(stdout,bytes):stdout=stdout.decode(errors='replace')
            if isinstance(stderr,bytes):stderr=stderr.decode(errors='replace')
        (out/(stage+'.stdout')).write_text(stdout);(out/(stage+'.stderr')).write_text(stderr)
        report['commands'].append(dict(stage=stage,argv=list(map(str,argv)),exit_code=code,elapsed_seconds=time.monotonic()-tick))
        event(stage,'none' if code in allowed else 'deadline_exceeded' if code==124 else 'scanner_failed',time.monotonic()-tick);save()
        return stdout,code
    def request(stage,url,payload):
        tick=time.monotonic();event(stage)
        (out/(stage+'-request.json')).write_text(json.dumps(payload,indent=2)+'\n')
        req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','User-Agent':'MapsService-supply-chain-review'})
        try:
            with urllib.request.urlopen(req,timeout=30) as res:
                raw=res.read((8<<20)+1)
                if len(raw)>8<<20:raise ValueError('advisory_response_limit')
            (out/(stage+'-response.json')).write_bytes(raw);event(stage,elapsed=time.monotonic()-tick)
            return json.loads(raw)
        except Exception:
            event(stage,'advisory_service_unavailable',time.monotonic()-tick);return None
    try:
        for name in ['go.mod','go.sum','config/toolchain/stack-images.json','config/technology/P02-candidates.json','config/toolchain/foundation.json','deploy/Dockerfile.app','deploy/compose.json','scripts/dev/owned_process.py']:
            observe(ROOT/name)
        observe(Path(__file__));observe(GRYPE)
        report['scanner_binaries_sha256']={'grype':sha(GRYPE),'scout':sha(SCOUT)}
        _,dbcode=call('db-status',[GRYPE,'db','status','-o','json'])
        report['database_available']=dbcode==0
        for name,folder in [('web','apps/web'),('api-types','tools/api-types'),('browser-tests','tests/e2e'),('technology','experiments/P02')]:
            observe(ROOT/folder/'package.json');observe(ROOT/folder/'package-lock.json')
            subject=dict(id='npm:'+name,kind='npm',sha256=sha(ROOT/folder/'package-lock.json'),path=folder+'/package-lock.json')
            report['subjects'].append(subject)
            raw,code=call(name+'-sbom',['npm','--prefix',folder,'sbom','--sbom-format','cyclonedx','--package-lock-only'])
            try:
                sbom=json.loads(raw);subject['packages']=len(sbom['components']);subject['licences_unknown']=sum(not c.get('licenses') for c in sbom['components'])
            except (ValueError,KeyError,TypeError):code=1
            audit,auditcode=call(name+'-audit',['npm','--prefix',folder,'audit','--json','--package-lock-only','--ignore-scripts'],allowed=(0,1))
            try:
                data=json.loads(audit);assert data['auditReportVersion']==2 and 'error' not in data and 'metadata' in data
                vulnerabilities=[]
                for key,value in data['vulnerabilities'].items():
                    for via in value.get('via',[]):
                        if isinstance(via,dict):vulnerabilities.append(dict(id=via.get('url',key),severity=via['severity'],package=key))
                scan=dict(subject=subject['id'],subject_sha256=subject['sha256'],status='complete' if not code and auditcode in [0,1] else 'unavailable',vulnerabilities=vulnerabilities,evidence_sha256=sha(out/(name+'-audit.stdout')))
            except (ValueError,AssertionError,KeyError,TypeError):scan=dict(subject=subject['id'],status='unavailable')
            report['scans'].append(scan)
        go=ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go'
        raw,code=call('go-modules',[go,'list','-m','-json','all']);decoder=json.JSONDecoder();modules=[]
        while raw.strip():
            part,end=decoder.raw_decode(raw.lstrip());raw=raw.lstrip()[end:]
            if not part.get('Main'):modules.append(part)
        version,_=call('go-version',[go,'version']);goversion=version.split()[2]
        queries=[dict(package=dict(ecosystem='Go',name=m['Path']),version=m['Version']) for m in modules]
        queries.append(dict(package=dict(ecosystem='Go',name='stdlib'),version=goversion.removeprefix('go')))
        for m in modules:
            path=Path(m.get('Dir','/missing'))
            for licence in [path/'LICENSE',path/'LICENSE.txt',path/'COPYING']:
                if licence.is_file():observe(licence);break
        for filename in ['experiments/P02/requirements-tools-darwin-arm64.lock','experiments/P02/topology/requirements-oracle.lock']:
            observe(ROOT/filename)
            for line in (ROOT/filename).read_text().splitlines():
                if line and not line.startswith('#'):
                    name,version=line.split()[0].split('==');queries.append(dict(package=dict(ecosystem='PyPI',name=name),version=version))
        subject=dict(id='go-python-tools',kind='source',sha256=hashlib.sha256(json.dumps(queries,sort_keys=True).encode()).hexdigest(),packages=len(queries))
        report['subjects'].append(subject);data=request('osv','https://api.osv.dev/v1/querybatch',dict(queries=queries))
        vulns=[];complete=bool(data is not None and len(data.get('results',[]))==len(queries))
        if complete:
            for i,row in enumerate(data['results']):
                if row.get('next_page_token'):complete=False
                for vulnerability in row.get('vulns',[]):vulns.append(dict(id=vulnerability['id'],severity='unknown',package=queries[i]['package']['name']))
        report['scans'].append(dict(subject=subject['id'],subject_sha256=subject['sha256'],status='complete' if complete else 'unavailable',vulnerabilities=vulns,evidence_sha256=sha(out/'osv-response.json') if data else None))
        for name,reference in image_subjects().items():
            raw,code=call(name+'-inspect',['docker','image','inspect','--format','{{json .}}',reference])
            info=json.loads(raw) if not code else {}
            subject=dict(id='image:'+name,kind='image',reference=reference,sha256=info.get('Id'),architecture=info.get('Architecture'),os=info.get('Os'))
            report['subjects'].append(subject)
            if code:
                report['scans'].append(dict(subject=subject['id'],status='unavailable'));continue
            sbom=out/(name+'-sbom.stdout')
            if args.reuse_image_sboms:
                directory=args.reuse_image_sboms.resolve();directory.relative_to(ROOT/'evidence')
                prior=json.loads((directory/'report.json').read_text())
                retained=directory/(name+'-sbom.stdout')
                prior_subject=next(row for row in prior['subjects'] if row['id']==subject['id'])
                expected=prior['artifacts_sha256'].get(name+'-sbom.stdout')
                if prior_subject['reference']!=reference or prior_subject['sha256']!=subject['sha256']:raise ValueError('retained_image_identity_mismatch')
                if not retained.is_file() or not retained.stat().st_size:
                    report['scans'].append(dict(subject=subject['id'],status='unavailable',reason='prior_bounded_sbom_failure'));continue
                if not expected or sha(retained)!=expected:raise ValueError('retained_sbom_bytes_changed')
                doc=json.loads(retained.read_text());image=next(p for p in doc['packages'] if p.get('primaryPackagePurpose')=='CONTAINER')
                if not any(ref.get('referenceCategory')=='PACKAGE-MANAGER' and ref.get('referenceType')=='purl' and ref.get('referenceLocator','').startswith('pkg:oci/') and ref['referenceLocator'].split('@',1)[-1].split('?',1)[0]==reference.split('@')[1] for ref in image.get('externalRefs',[])):raise ValueError('retained_sbom_image_mismatch')
                shutil.copyfile(retained,sbom);report.setdefault('reused_sboms',[]).append(dict(subject=subject['id'],path=str(retained.relative_to(ROOT)),sha256=expected));sbomcode=0
            elif name=='martin' and args.reuse_image_sbom:
                source=args.reuse_image_sbom.resolve();source.relative_to(ROOT/'evidence')
                doc=json.loads(source.read_text())
                # Inspect package image checksum against the local immutable identity.
                image=next(p for p in doc['packages'] if p.get('primaryPackagePurpose')=='CONTAINER')
                if reference.split('@')[1].removeprefix('sha256:') not in json.dumps(image):raise ValueError('retained_sbom_image_mismatch')
                shutil.copyfile(source,sbom);report.setdefault('reused_sboms',[]).append(dict(subject=subject['id'],path=str(source.relative_to(ROOT)),sha256=sha(source)))
                sbomcode=0
            else:
                raw,sbomcode=call(name+'-sbom',['docker','scout','sbom','--format','spdx','local://'+reference])
            if sbomcode:
                report['scans'].append(dict(subject=subject['id'],status='unavailable'));continue
            doc=json.loads(sbom.read_text());subject['packages']=len(doc.get('packages',[]));subject['licences_unknown']=sum(p.get('licenseDeclared') in [None,'NOASSERTION','NONE'] for p in doc.get('packages',[]))
            if not report['database_available']:
                report['scans'].append(dict(subject=subject['id'],status='unavailable',reason='validated_vulnerability_database_unavailable'));continue
            raw,code=call(name+'-cves',[GRYPE,'sbom:'+str(sbom),'-o','json'],timeout=120)
            try:
                vulns=grype_vulnerabilities(json.loads(raw))
                scan=dict(subject=subject['id'],subject_sha256=subject['sha256'],status='complete' if not code else 'unavailable',vulnerabilities=vulns,evidence_sha256=sha(out/(name+'-cves.stdout')))
            except (ValueError,KeyError,TypeError):scan=dict(subject=subject['id'],status='unavailable')
            report['scans'].append(scan);save()
        report['gate']=evaluate(report['subjects'],report['scans'])
        report['status']='passed'
        # Review success means complete attempt/evidence, not vulnerability clearance.
        report['scan_errors']=[s['subject'] for s in report['scans'] if s['status']!='complete']
        if any(sha(ROOT/n)!=want for n,want in report['inputs_sha256'].items()):raise ValueError('source_changed_during_scan')
    except Exception as error:
        report['errors'].append(str(error) if isinstance(error,ValueError) else type(error).__name__);report['status']='failed'
    finally:
        report['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat();report['elapsed_seconds']=time.monotonic()-started
        event('complete','none' if not report['errors'] else 'review_incomplete',report['elapsed_seconds'])
        report['artifacts_sha256']={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p.name!='report.json'}
        save()
        print(json.dumps(dict(status=report['status'],report=str((out/'report.json').relative_to(ROOT)),errors=report['errors'],launch_eligible=report.get('gate',{}).get('launch_eligible',False))),flush=True)
    return report['status']!='passed'


if __name__=='__main__':raise SystemExit(main())
