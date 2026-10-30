"""Two tiny real search indexes over immutable older/newer authored source bytes."""
import hashlib,json,shutil,time,xml.etree.ElementTree as ET
from pathlib import Path
IMAGE='mediagis/nominatim:5.3@sha256:71ffe5c57d253a00a1f28dc7cd5397f5e352802f9ed56366d065a20f1b43eb3a'

def prepare(root,runtime,out,call,go,native_env,owned,label,stamp):
    host=runtime/'index-host';native=runtime/'index'
    call('skew-index-host',[go,'build','-trimpath','-buildvcs=false','-o',host,'./cmd/maps-search-index'])
    call('skew-index-native',[go,'build','-trimpath','-buildvcs=false','-o',native,'./cmd/maps-search-index'],custom=native_env)
    original=(root/'tests/fixtures/basemap/region.osm').read_bytes()
    # Tile T2 was actually built from these exact source bytes (checked by caller).
    old=ET.fromstring(original)
    old.find("node[@id='2']/tag[@k='name']").set('v','Earlier Synthetic Cafe')
    old.find("node[@id='2']").set('lon','77.597')
    old.find("node[@id='2']").set('lat','12.975')
    ET.SubElement(old,'node',id='9102',version='1',lon='77.598',lat='12.976')
    n=old.find("node[@id='9102']")
    ET.SubElement(n,'tag',k='amenity',v='cafe');ET.SubElement(n,'tag',k='name',v='Retired Synthetic Stop')
    old[:]=sorted(old,key=lambda e:({'node':0,'way':1,'relation':2}[e.tag],int(e.attrib['id'])))
    raw_old=ET.tostring(old,encoding='utf-8',xml_declaration=True)
    paths={};sums={}
    for name,raw,queries in [('s1',raw_old,[('Earlier Synthetic Cafe',2,77.597,12.975)]),('s2',original,[('Synthetic Cafe',2,77.5965,12.9745)])]:
        base=runtime/name;acq=base/'acquired';candidate=base/'candidate';acq.mkdir(parents=True);candidate.mkdir();candidate.chmod(0o777)
        digest=hashlib.sha256(raw).hexdigest();uri='data/originals/sha256/'+digest[:2]+'/'+digest+'/original';p=acq/uri;p.parent.mkdir(parents=True);p.write_bytes(raw)
        manifest=dict(schema_version=1,source_id='synthetic-search-skew-'+name,record_kind='original',sha256=digest,bytes=len(raw),original_object_uri=uri,crs_declared='EPSG:4326',synthetic=True,acquisition_status='acquired',availability_gate='passed')
        (acq/'source-manifest.json').write_text(json.dumps(manifest)+'\n');shutil.copyfile(root/'tests/fixtures/osm/config.json',acq/'osm-config.json')
        cfg=json.loads((root/'config/searchindex/candidate-v1.json').read_text());cfg['canaries']=[dict(query=q,osm_type='node',osm_id=i,lon=x,lat=y) for q,i,x,y in queries];(acq/'config.json').write_text(json.dumps(cfg)+'\n')
        call('skew-prepare-'+name,[host,'prepare','--root',candidate,'--acquired-root',acq])
        container='maps-skew-import-'+stamp.replace('.','').lower()+'-'+name;owned.append(('container',container))
        argv=['docker','run','--detach','--name',container,'--label',label,'--platform','linux/arm64','--pull','never','--network','none','--memory','2g','--memory-swap','2g','--cpus','1','--pids-limit','256','--shm-size','128m','--security-opt','no-new-privileges','--env','MAPS_SEARCH_FIXTURE=owned-disposable']
        for src,dst,ro in [(candidate,'/candidate',False),(native,'/maps-search-index',True),(root/'scripts/searchindex/native.sh','/native.sh',True)]:argv+=['--mount','type=bind,src='+str(src)+',dst='+dst+(',readonly' if ro else '')]
        call('skew-import-'+name,argv+['--entrypoint','/bin/bash',IMAGE,'/native.sh','import'])
        wait="import urllib.request,time\nfor _ in range(120):\n try: urllib.request.urlopen('http://127.0.0.1:8080/status?format=json',timeout=2).read();break\n except OSError:time.sleep(.5)\nelse:raise RuntimeError('owned_native_index_not_ready')"
        call('skew-wait-'+name,['docker','exec',container,'python3','-c',wait],timeout=75)
        observation="import json,urllib.request,urllib.parse;queries="+repr([q[0] for q in queries])+";print(json.dumps({q:json.load(urllib.request.urlopen('http://127.0.0.1:8080/search?format=jsonv2&q='+urllib.parse.quote(q),timeout=2)) for q in queries}))"
        call('skew-native-source-observation-'+name,['docker','exec',container,'python3','-c',observation])
        call('skew-seal-'+name,['docker','exec','--user','nominatim',container,'/maps-search-index','seal','--root','/candidate'],timeout=60)
        call('skew-probe-'+name,['docker','exec','--user','www-data',container,'/maps-search-index','probe','--root','/candidate'])
        owner,_=call('skew-import-owner-'+name,['docker','inspect','--format','{{index .Config.Labels "mapsservice.release.composition.run"}}',container])
        if owner.strip()!=stamp:raise ValueError('skew_import_owner_mismatch')
        call('skew-retire-import-'+name,['docker','rm','--force',container]);owned.remove(('container',container))
        paths[name]=base;sums[name]=digest
    return paths,sums
