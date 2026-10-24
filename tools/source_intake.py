#!/usr/bin/env python3
"""Bounded, immutable local source intake. Never grants source rights."""
from __future__ import annotations
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import urlsplit, urlunsplit
import uuid

from phase0_contracts import ContractError, safe_artifact

ROOT=Path(__file__).resolve().parents[1]


def sha(path):
    digest=hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda:handle.read(262144),b''):digest.update(block)
    return digest.hexdigest()


def safe_url(value):
    """Persist publisher/path only; query, fragment and userinfo never survive."""
    if not value:return None
    parsed=urlsplit(value)
    if parsed.scheme not in {'https','http'} or not parsed.hostname:
        raise ContractError('INVALID_SOURCE_URL','require an HTTP(S) publisher locator')
    host=parsed.hostname
    if ':' in host:host='['+host+']'
    if parsed.port:host+=':'+str(parsed.port)
    return urlunsplit((parsed.scheme,host,parsed.path,'',''))


def write_new(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    descriptor,temp=tempfile.mkstemp(prefix='.manifest-',suffix='.tmp',dir=path.parent)
    try:
        with os.fdopen(descriptor,'w') as handle:
            json.dump(value,handle,indent=2,ensure_ascii=False,allow_nan=False);handle.write('\n')
            handle.flush();os.fsync(handle.fileno())
        os.link(temp,path)
    finally:
        Path(temp).unlink(missing_ok=True)


def put_stream(root,stream,*,max_bytes,expected_bytes=None,expected_sha256=None):
    if type(max_bytes) is not int or max_bytes<=0:
        raise ContractError('INVALID_BUDGET','positive maximum byte budget required')
    incoming=safe_artifact(root,'data/originals/.incoming');incoming.mkdir(parents=True,exist_ok=True)
    descriptor,temporary=tempfile.mkstemp(prefix='intake-',suffix='.part',dir=incoming)
    temporary=Path(temporary);digest=hashlib.sha256();total=0
    try:
        with os.fdopen(descriptor,'wb') as output:
            while block:=stream.read(262144):
                if not isinstance(block,bytes):raise ContractError('INVALID_STREAM','binary stream required')
                total+=len(block)
                if total>max_bytes:raise ContractError('PAYLOAD_TOO_LARGE','source exceeded declared byte budget',413)
                output.write(block);digest.update(block)
            output.flush();os.fsync(output.fileno())
        if total==0:raise ContractError('EMPTY_SOURCE','empty source/terms cannot be acquired as a complete object')
        if expected_bytes is not None and total!=expected_bytes:
            raise ContractError('PARTIAL_DOWNLOAD','declared and acquired byte counts differ')
        value=digest.hexdigest()
        if expected_sha256 is not None and value!=expected_sha256:
            raise ContractError('HASH_MISMATCH','original differs from expected checksum')
        destination=safe_artifact(root,f'data/originals/sha256/{value[:2]}/{value}/original')
        destination.parent.mkdir(parents=True,exist_ok=True)
        os.chmod(temporary,0o444)
        try:os.link(temporary,destination)
        except FileExistsError:
            if destination.stat().st_size!=total or sha(destination)!=value:
                raise ContractError('CORRUPT_EXISTING_OBJECT','existing immutable object does not match its name')
        temporary.unlink()
        return {'sha256':value,'bytes':total,'object_uri':str(destination.relative_to(root.resolve()))}
    except BaseException:
        # Retain this attempt's bounded inactive .part file for diagnosis. It is
        # never discoverable as a complete CAS object or an admitted release.
        raise


def ingest(root,spec,stream,*,max_bytes=100_000_000,expected_bytes=None,terms=None,
           kind='original',parent_sha256=None):
    root=root.resolve()
    source_id=spec.get('source_id','')
    if not isinstance(source_id,str) or not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,79}',source_id):
        raise ContractError('INVALID_SOURCE_ID','use a short lowercase source ID')
    for field in ['publisher','resource_id','origin_url','resolved_download_url','published_at','source_effective_at','country_iso','crs_declared','intended_use','source_label','expected_sha256']:
        if spec.get(field) is not None and not isinstance(spec[field],str):
            raise ContractError('INVALID_SOURCE_MANIFEST','expected string or explicit null: '+field)
    if (not isinstance(spec.get('data_roles',[]),list) or any(not isinstance(s,str) or not s for s in spec.get('data_roles',[]))
            or 'synthetic' in spec and type(spec['synthetic']) is not bool):
        raise ContractError('INVALID_SOURCE_MANIFEST','typed roles and synthetic flag required')
    if (kind not in {'original','derived'} or kind=='original' and parent_sha256 is not None
            or kind=='derived' and (not isinstance(parent_sha256,str) or not re.fullmatch('[a-f0-9]{64}',parent_sha256))):
        raise ContractError('INVALID_OBJECT_KIND','derived objects require a parent source digest')
    # Do not trust arbitrary fields, secret URLs or preasserted passed gates
    # from an intake worksheet. Gate review is a separate operation/evidence.
    job_id=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')+'-'+uuid.uuid4().hex[:8]
    job_path=safe_artifact(root,'evidence/P01/intake-jobs/'+job_id+'.json')
    job={'job_id':job_id,'source_id':source_id,'origin_url':safe_url(spec.get('origin_url')),
         'started_at_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'status':'in_progress'}
    try:
        obj=put_stream(root,stream,max_bytes=max_bytes,expected_bytes=expected_bytes,
                       expected_sha256=spec.get('expected_sha256'))
        licence=put_stream(root,terms,max_bytes=2_000_000) if terms else None
        manifest={'schema_version':1,'source_id':source_id,'record_kind':kind,
                  'parent_sha256':parent_sha256,'publisher':spec.get('publisher'),
                  'resource_id':spec.get('resource_id'),'origin_url':job['origin_url'],
                  'resolved_download_url':safe_url(spec.get('resolved_download_url')),
                  'acquired_at_utc':dt.datetime.now(dt.timezone.utc).isoformat(),
                  'published_at':spec.get('published_at'),'source_effective_at':spec.get('source_effective_at'),
                  'country_iso':spec.get('country_iso'),'data_roles':spec.get('data_roles',[]),
                  'source_label':spec.get('source_label','unverified'),
                  'synthetic':spec.get('synthetic') is True,
                  'sha256':obj['sha256'],'bytes':obj['bytes'],
                  'original_object_uri':obj['object_uri'] if kind=='original' else None,
                  'derived_object_uri':obj['object_uri'] if kind=='derived' else None,
                  'licence_evidence_sha256':licence['sha256'] if licence else None,
                  'licence_original_object_uri':licence['object_uri'] if licence else None,
                  'crs_declared':spec.get('crs_declared'),'acquisition_status':'acquired',
                  'availability_gate':'passed','authority_gate':'pending','permission_gate':'pending',
                  'technical_quality_gate':'pending','reviews':{},'production_admitted':False,
                  'intended_use':'development_fixture' if spec.get('synthetic') is True else spec.get('intended_use','candidate'),
                  'job_id':job_id}
        path=safe_artifact(root,f'data/manifests/sources/{source_id}/{job_id}.json')
        write_new(path,manifest)
        job.update(status='acquired_not_admitted',manifest_path=str(path.relative_to(root)),sha256=obj['sha256'],bytes=obj['bytes'])
        return manifest,path
    except (Exception,KeyboardInterrupt) as exc:
        job.update(status='failed',code=exc.code if isinstance(exc,ContractError) else type(exc).__name__)
        raise
    finally:
        job['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
        write_new(job_path,job)


def admission_errors(root,manifest):
    """A successful download cannot satisfy any of the other three gates."""
    structural=manifest_structure_errors(manifest)
    if structural:return structural
    errors=[]
    fields=['publisher','resource_id','origin_url','acquired_at_utc','source_effective_at',
            'sha256','licence_evidence_sha256','licence_original_object_uri','crs_declared','country_iso','data_roles']
    for key in fields:
        if not manifest.get(key):errors.append('missing '+key)
    if manifest.get('record_kind')!='original':errors.append('derived object is not an original-source admission')
    if manifest.get('synthetic') is not False:errors.append('synthetic/unlabelled data cannot establish actual production coverage')
    for gate in ['availability_gate','authority_gate','permission_gate','technical_quality_gate']:
        if manifest.get(gate)!='passed':errors.append('unresolved '+gate)
        if gate!='availability_gate':
            review=manifest.get('reviews',{}).get(gate,{})
            if (not review.get('reviewer') or review.get('source_sha256')!=manifest.get('sha256')
                    or review.get('licence_sha256')!=manifest.get('licence_evidence_sha256')):
                errors.append('missing/current-scope review '+gate)
            artifact=review.get('artifact',{})
            try:
                path=safe_artifact(root,artifact['path'])
                if not path.is_file() or sha(path)!=artifact['sha256']:errors.append('missing/changed review artifact '+gate)
            except (KeyError,TypeError,ContractError):errors.append('missing review artifact '+gate)
    permission=manifest.get('reviews',{}).get('permission_gate',{})
    if not {'runtime_redistribution','derivatives'}<=set(permission.get('allowed_uses',[])):
        errors.append('permission must explicitly cover runtime redistribution and derivatives')
    if manifest.get('source_label')=='community' and manifest.get('intended_use')=='official_canonical':
        errors.append('community mirror does not inherit official authority')
    for uri_key,digest_key in [('original_object_uri','sha256'),('licence_original_object_uri','licence_evidence_sha256')]:
        try:
            path=safe_artifact(root,manifest[uri_key])
            if not path.is_file() or sha(path)!=manifest[digest_key]:errors.append('missing/changed '+uri_key)
            if uri_key=='original_object_uri' and path.is_file() and path.stat().st_size!=manifest.get('bytes'):
                errors.append('original byte count differs')
        except (KeyError,TypeError,ContractError):errors.append('missing '+uri_key)
    for date_key in ['acquired_at_utc','source_effective_at']:
        try:
            if date_key=='source_effective_at' and re.fullmatch(r'\d{4}-\d{2}-\d{2}',manifest[date_key]):
                dt.date.fromisoformat(manifest[date_key]);continue
            timestamp=dt.datetime.fromisoformat(manifest[date_key].replace('Z','+00:00'))
            if timestamp.utcoffset()!=dt.timedelta(0):errors.append(date_key+' must be UTC')
        except (KeyError,TypeError,ValueError,AttributeError):errors.append('unresolved '+date_key)
    return sorted(set(errors))


def manifest_structure_errors(manifest):
    """Explicit v1 header checks, plus the semantic admission checks above.

    The exported JSON Schema is available to external validators; this is not
    a general-purpose implementation of the JSON Schema specification.
    """
    if not isinstance(manifest,dict):return ['manifest must be an object']
    schema=json.loads((ROOT/'contracts/schemas/source-manifest.schema.json').read_text())
    required=set(schema['required']);errors=['missing '+s for s in sorted(required-set(manifest))]
    errors+=['unknown manifest field '+s for s in sorted(set(manifest)-set(schema['properties']))]
    for name,value in manifest.items():
        if name not in schema['properties']:continue
        field=schema['properties'][name]
        if 'const' in field and (type(value) is not type(field['const']) or value!=field['const']):errors.append('invalid '+name)
        if 'enum' in field and value not in field['enum']:errors.append('invalid '+name)
        expected=field.get('type',[])
        expected=[expected] if isinstance(expected,str) else expected
        checks={'null':value is None,'string':isinstance(value,str),'integer':type(value) is int,
                'boolean':type(value) is bool,'object':isinstance(value,dict),'array':isinstance(value,list)}
        if expected and not any(checks[t] for t in expected):errors.append('invalid type '+name);continue
        if isinstance(value,str) and field.get('pattern') and not re.search(field['pattern'],value):errors.append('invalid '+name)
        if type(value) is int and 'minimum' in field and value<field['minimum']:errors.append('invalid '+name)
    if isinstance(manifest.get('data_roles'),list) and any(not isinstance(s,str) or not s for s in manifest['data_roles']):errors.append('invalid data_roles')
    if isinstance(manifest.get('reviews'),dict):
        for gate,review in manifest['reviews'].items():
            if (not isinstance(review,dict) or not isinstance(review.get('artifact',{}),dict)
                    or not isinstance(review.get('allowed_uses',[]),list)
                    or any(not isinstance(s,str) for s in review.get('allowed_uses',[]))):errors.append('invalid review '+gate)
    return sorted(set(errors))


def inspect_osm_xml(text):
    """Small development XML only; PBF/graph import remains later work."""
    import xml.etree.ElementTree as ET
    if len(text)>10_000_000:raise ContractError('PAYLOAD_TOO_LARGE','OSM XML sample exceeds 10 MB',413)
    upper=text.upper() if isinstance(text,bytes) else text.upper().encode()
    if b'<!DOCTYPE' in upper or b'<!ENTITY' in upper:raise ContractError('INVALID_OSM','DTD/entity declarations are unsupported')
    tree=ET.fromstring(text)
    if tree.tag!='osm':raise ContractError('INVALID_OSM','OSM root required')
    known={kind:{e.attrib['id'] for e in tree.findall(kind)} for kind in ['node','way','relation']}
    missing=set()
    for way in tree.findall('way'):
        missing.update('node:'+e.attrib['ref'] for e in way.findall('nd') if e.attrib['ref'] not in known['node'])
    for relation in tree.findall('relation'):
        for member in relation.findall('member'):
            kind=member.attrib['type'];value=member.attrib['ref']
            if kind not in known or value not in known[kind]:missing.add(kind+':'+value)
    return {'nodes':len(known['node']),'ways':len(known['way']),'relations':len(known['relation']),
            'missing_references':sorted(missing),'reference_complete':not missing}


def count_postal_sample(features,offices,*,pin_field='pin'):
    codes={str(o['pin']) for o in offices}
    geometry_codes=set();parts=0
    for f in features:
        pin=str(f['properties'][pin_field]);codes.add(pin)
        geometry=f.get('geometry')
        if not geometry:continue
        geometry_codes.add(pin)
        parts+=len(geometry['coordinates']) if geometry['type']=='MultiPolygon' else 1
    return {'raw_features':len(features),'unique_codes':len(codes),'offices':len(offices),
            'codes_with_geometry':len(geometry_codes),'geometry_parts':parts,'codes_without_geometry':sorted(codes-geometry_codes)}


def feasibility_findings(*,declared_crs,coordinates,coverage_roles,missing_references=(),required_auxiliary=(),available_auxiliary=(),dem=None,claimed_strata=(),sampled_strata=()):
    findings=[]
    if set(declared_crs)!={'EPSG:4326'}:findings.append('CRS_AMBIGUOUS_OR_TRANSFORM_REQUIRED')
    if any(len(p)<2 or not (-180<=p[0]<=180 and -90<=p[1]<=90) for p in coordinates):
        findings.append('COORDINATE_ORDER_OR_RANGE_INVALID')
    if len(set(coverage_roles))!=len(coverage_roles):findings.append('COVERAGE_ROLES_CONFLATED')
    findings += ['MISSING_OSM_REFERENCE:'+r for r in missing_references]
    findings += ['MISSING_AUXILIARY:'+r for r in set(required_auxiliary)-set(available_auxiliary)]
    if dem is not None:
        for field in ['vertical_datum','resolution_m','nodata_value','derivative_rights','coverage','encoding','cost']:
            if field not in dem or dem[field] is None:findings.append('DEM_UNRESOLVED:'+field)
    findings += ['UNSAMPLED_STRATUM:'+s for s in set(claimed_strata)-set(sampled_strata)]
    return sorted(findings)


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    intake=sub.add_parser('ingest-local');intake.add_argument('--spec',required=True);intake.add_argument('--file',required=True);intake.add_argument('--terms');intake.add_argument('--max-bytes',type=int,default=100_000_000)
    check=sub.add_parser('check');check.add_argument('manifest')
    args=parser.parse_args()
    if args.command=='check':
        manifest=json.loads(Path(args.manifest).read_text());errors=admission_errors(ROOT,manifest)
        print(json.dumps({'source_admission_eligible':not errors,'production_activation_performed':False,'blockers':errors,'local_fixture_work_allowed':True},indent=2));return 1 if errors else 0
    spec=json.loads(Path(args.spec).read_text())
    with Path(args.file).open('rb') as source:
        if args.terms:
            with Path(args.terms).open('rb') as terms:manifest,path=ingest(ROOT,spec,source,max_bytes=args.max_bytes,expected_bytes=Path(args.file).stat().st_size,terms=terms)
        else:manifest,path=ingest(ROOT,spec,source,max_bytes=args.max_bytes,expected_bytes=Path(args.file).stat().st_size)
    print(json.dumps({'manifest':str(path.relative_to(ROOT)),'sha256':manifest['sha256'],'bytes':manifest['bytes'],'production_admitted':False,'next':'Review exact source/terms/quality independently; check reports all remaining gates.'},indent=2));return 0


if __name__=='__main__':raise SystemExit(main())
