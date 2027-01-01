import {test} from 'node:test';
import assert from 'node:assert/strict';
import {coordinate,parseView,viewLink,validateFilters,DEFAULT_FILTERS,DEFAULT_VIEW,publicReference,RequestEpoch,HIGHWAYS} from '../../apps/web/src/map/model.ts';
test('coordinate boundaries, lexical validation and canonical precision',()=>{
 for(const p of [[-180,-90],[180,90],[77.1234567890123,12.9876543210987],[0,0]])assert.deepEqual(coordinate(...p.map(String)),p);
 for(const p of [['180.000001','0'],['0','-90.00001'],['NaN','0'],['Infinity','0'],['','0'],['0x10','0'],['1;DROP TABLE','0'],[' ','0']])assert.throws(()=>coordinate(...p));
});
test('strict view and filter allowlist rejects duplicates, injection, role, private payload',()=>{
 for(const q of ['?z=23','?z=-1','?lat=90','?lon=181','?style=terrain','?roads=yes','?pois=1','?show=palaces','?show=homes,homes','?show=homes&show=food','?highways=primary,primary','?highways=proposed','?highways=primary%27%3BDROP','?role=admin','?area=private','?token=secret','?z=14&z=15','?lat=NaN','?lon=1&%6con=2'])assert.throws(()=>parseView(q),q);
 assert.deepEqual(parseView('?highways=service,primary').filters.highways,['primary','service']);
 assert.deepEqual(parseView('?highways=').filters.highways,[]);
 assert.deepEqual(parseView('?show=food,homes').filters.show,['homes','food']);assert.deepEqual(parseView('').filters.show,[]);
 assert.equal(new URL(viewLink('https://atlas.example/',DEFAULT_VIEW,DEFAULT_FILTERS)).searchParams.has('show'),false);
 assert.throws(()=>validateFilters({...DEFAULT_FILTERS,highways:[...HIGHWAYS,'sql']}));
 const frozenInput=Object.freeze({roads:false,show:Object.freeze(['food','homes']),highways:Object.freeze(['service','primary'])});
 const validated=validateFilters(frozenInput);
 assert.equal(validated.roads,false);assert.deepEqual(validated.show,['homes','food']);
 assert.deepEqual(validated.highways,['primary','service']);
 assert.deepEqual(frozenInput.highways,['service','primary']);
 for(const bad of [null,{...DEFAULT_FILTERS,role:'admin'},{...DEFAULT_FILTERS,state:'unknown'},{...DEFAULT_FILTERS,roads:'true'},{...DEFAULT_FILTERS,show:'homes'},{...DEFAULT_FILTERS,show:['palaces']},{...DEFAULT_FILTERS,show:['homes','homes']}])assert.throws(()=>validateFilters(bad));
});
test('safe link roundtrips public precision and removes original query and hash',()=>{
 const v={...DEFAULT_VIEW,lon:77.1234567890123,lat:12.9876543210987,zoom:22,bearing:-180,pitch:60,theme:'dark'};
 const f={roads:false,show:['homes','food'],highways:['service','primary']};
 const link=viewLink('https://atlas.example/maps-service/?token=secret#private-area',v,f);
 assert.equal(link.includes('secret'),false);assert.equal(link.includes('private'),false);
 assert.deepEqual(parseView(new URL(link).search),{view:v,filters:{...f,highways:['primary','service']}});
 for(const badView of [{...v,zoom:23},{...v,lat:90},{...v,pitch:61}])assert.throws(()=>viewLink('https://atlas.example/maps-service/',badView,f));
});
test('same-number OSM types and large string references remain distinct',()=>{
 for(const type of ['node','way','relation'])assert.equal(publicReference({feature_ref:`osm:${type}:1`,osm_type:type,osm_id:'1'}),`osm:${type}:1`);
 assert.equal(publicReference({feature_ref:'osm:way:9007199254740993',osm_type:'way',osm_id:'9007199254740993'}),'osm:way:9007199254740993');
 const maxID='9223372036854775807',overflowID='9223372036854775808',release='a'.repeat(64),uuid='00000000-0000-4000-8000-000000001101';
 for(const type of ['node','way','relation']){const ref='osm:'+type+':'+maxID;assert.equal(publicReference({feature_ref:ref,osm_type:type,osm_id:maxID}),ref);assert.equal(parseView('?tile='+ref+'&tile_release='+release).selection.tile.id,ref);assert.equal(parseView('?feature='+ref+'&search_release='+uuid+'&index=sha256:'+release).selection.search.id,ref);}
 assert.equal(publicReference({feature_ref:'osm:node:'+overflowID,osm_type:'node',osm_id:overflowID}),null);for(const query of ['?tile=osm:node:'+overflowID+'&tile_release='+release,'?feature=osm:node:'+overflowID+'&search_release='+uuid+'&index=sha256:'+release])assert.throws(()=>parseView(query));
 for(const f of [{feature_ref:'osm:way:1',osm_type:'way',osm_id:1},{feature_ref:'osm:way:1',osm_type:'node',osm_id:'1'},{feature_ref:'osm:way:0',osm_type:'way',osm_id:'0'},{feature_ref:1}])assert.equal(publicReference(f),null);
});
test('reversed asynchronous success and failure cannot replace the current generation',async()=>{
 const epoch=new RequestEpoch();let resolveOld,rejectOld;const old=epoch.next();
 const success=new Promise(r=>resolveOld=r).then(()=>{if(epoch.current(old))throw Error('stale success published');});
 const failure=new Promise((_,r)=>rejectOld=r).catch(()=>{if(epoch.current(old))throw Error('stale failure published');});
 const latest=epoch.next();assert.equal(epoch.current(latest),true);resolveOld();rejectOld(Error('late fault'));await Promise.all([success,failure]);
});

test('public basemap coverage roundtrips independently and rejects forged or duplicate choices',()=>{
 for(const scope of ['india','regional']){const link=viewLink('http://127.0.0.1:8810/',DEFAULT_VIEW,DEFAULT_FILTERS,{},scope);assert.equal(parseView(new URL(link).search).mapScope,scope);}
 for(const value of ['?map_scope=world','?map_scope=india&map_scope=regional','?map_scope=admin','?map_scope='])assert.throws(()=>parseView(value));
 assert.equal(parseView('').mapScope,undefined);
});
test('S-170 a link carries which provider is open and nothing about a booking; an id that is none is refused',()=>{
 const id='00000000-0000-4000-8000-000000001101',link=viewLink('https://maps.example/',DEFAULT_VIEW,DEFAULT_FILTERS,{provider:id});
 assert.equal(new URL(link).searchParams.get('provider'),id);assert.equal(parseView(new URL(link).search).selection.provider,id);
 for(const q of ['?provider=','?provider=1','?provider='+id.toUpperCase().replace('4000','400G'),'?provider='+id+'&provider='+id,'?booking='+id])assert.throws(()=>parseView(q),q);
});
