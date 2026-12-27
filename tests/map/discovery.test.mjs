import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(/^\.\.?\/[\w/-]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);}});
const {checkSearchPage,featureEndpoint,sameFeature,telephone}=await import('../../apps/web/src/map/discovery.ts');
const {checkCountryPostcodeObservation,checkSuggestPage,coordinateEndpoint,searchText}=await import('../../apps/web/src/map/asked.ts');
const release={release_id:'00000000-0000-4000-8000-000000001101',index_release:'sha256:'+'a'.repeat(64),source_id:'owned',source_sha256:'b'.repeat(64),prepared_sha256:'c'.repeat(64),coverage_release_id:'00000000-0000-4000-8000-000000001101',source_effective_at:null,production_admitted:false};
const feature={id:'osm:node:9007199254740993',osm_type:'node',osm_id:'9007199254740993',name:'<img onerror=alert(1)>',label:{text:'Second place',language:'en',basis:'source_name'},category:null,address:{street:'Literal text'},geometry:{type:'Point',coordinates:[77.602,12.97]},geometry_status:'available',supported_coverage:true};
const page=()=>({release:structuredClone(release),features:[structuredClone(feature)],next_cursor:null,exhaustive:false,interpretation:{confidence:'unassessed',address_verified:false,ambiguity:'not_resolved',coverage_rule:'full_canonical_geometry'}});
test('chosen source identity and exact point survive without deriving polygon centroids',()=>{
 const p=checkSearchPage(page());assert.deepEqual(featureEndpoint(p.features[0],p.release).point,[77.602,12.97]);assert.equal(featureEndpoint(feature,release).id,'osm:node:9007199254740993');assert.equal(featureEndpoint({...feature,geometry:{type:'Polygon',coordinates:[]}},release),null);
 const other=structuredClone(feature);other.geometry.coordinates[0]=77.603;assert.equal(sameFeature(feature,other),false);assert.equal(sameFeature(feature,structuredClone(feature)),true);
 const labelOther=structuredClone(feature);labelOther.label.text='Changed label';assert.equal(sameFeature(feature,labelOther),false);
 const addrOther=structuredClone(feature);addrOther.address.street='Other street';assert.equal(sameFeature(feature,addrOther),false);
 const unavailFeat={...structuredClone(feature),id:'osm:relation:9007199254740993',osm_type:'relation',geometry:null,supported_coverage:false,geometry_status:'unsupported_relation'};
 const unavailPage=checkSearchPage({...page(),features:[unavailFeat]});assert.equal(featureEndpoint(unavailPage.features[0],unavailPage.release),null);
});
test('an Overture place is a point named by its UUID, with no OpenStreetMap identity, and can be a suggestion',()=>{
 const id='overture:0000049d-5431-44b2-8711-a2a83cd4d597',{osm_type,osm_id,...rest}=structuredClone(feature),place={...rest,id};
 const p=checkSearchPage({...page(),features:[structuredClone(feature),{...place,match:'near'}]});assert.equal(featureEndpoint(p.features[1],p.release).id,id);
 for(const bad of [{...place,osm_type,osm_id},{...place,id:id.toUpperCase()},{...place,id:id+'0'},{...place,id:'overture:1'},{...rest,id:'osm:node:9007199254740993'},{...place,match:'exact'}])assert.throws(()=>checkSearchPage({...page(),features:[bad]}),/changed while loading/);
 const suggestion={kind:'place',id,label:'Shop',secondary:'Bengaluru',category:'overture:ice_cream',group:'food',point:[77.6,12.9],match:'near'};
 assert.equal(checkSuggestPage({release,suggestions:[suggestion],exhaustive:false}).suggestions[0].id,id);
 assert.throws(()=>checkSuggestPage({release,suggestions:[{...suggestion,id:'overture:1'}],exhaustive:false}));
});
test('response validation rejects source skew duplicates malformed geometry and invented certainty',()=>{
 const distinctFeats=n=>Array.from({length:n},(_,i)=>({...structuredClone(feature),id:`osm:node:${1000+i}`,osm_id:String(1000+i)}));
 assert.equal(checkSearchPage({...page(),features:distinctFeats(0)}).features.length,0);
 assert.equal(checkSearchPage({...page(),features:distinctFeats(49)}).features.length,49);
 assert.equal(checkSearchPage({...page(),features:distinctFeats(50)}).features.length,50);
 assert.throws(()=>checkSearchPage({...page(),features:distinctFeats(51)}),/changed while loading/);
 for(const mutate of [
  p=>p.release.index_release='x',p=>p.release.production_admitted=true,p=>p.release.source_sha256='x',
  p=>p.release.prepared_sha256='x',p=>p.release.coverage_release_id='bad-uuid',p=>p.release.source_id='',p=>p.release.source_effective_at=123,
  p=>p.interpretation.address_verified=true,p=>p.interpretation.ambiguity='resolved',p=>p.interpretation.confidence='high',p=>p.interpretation.coverage_rule='wrong',
  p=>p.exhaustive=true,p=>p.features.push(p.features[0]),p=>p.features[0].osm_id='12',
  ...['0','01','9223372036854775808','9999999999999999999','1'+'0'.repeat(19),'1'+'0'.repeat(20)].map(id=>p=>Object.assign(p.features[0],{osm_id:id,id:'osm:node:'+id})),
  p=>p.features[0].geometry.coordinates=[NaN,12],p=>p.features[0].geometry.coordinates=[[77,12]],
  p=>p.features[0].geometry.coordinates=[77,12,0],p=>p.features[0].geometry.coordinates=[181,12],p=>p.features[0].geometry.coordinates=[77,91],
  p=>p.features[0].supported_coverage=false,p=>p.features[0].geometry=null,p=>p.features[0].label=null,p=>p.features[0].label.text='',p=>p.features[0].label.text='x'.repeat(4097),
  p=>p.features[0].name={private:'inert'},p=>p.features[0].name=undefined,p=>p.features[0].name='x'.repeat(16385),p=>p.features[0].category={private:'inert'},p=>p.features[0].category=undefined,p=>p.features[0].category='k'.repeat(256)+':'+ 'v'.repeat(4097),
  p=>p.features[0].address=null,p=>p.features[0].address=[],p=>p.features[0].address={['a'.repeat(257)]:'v'},p=>p.features[0].address={k:'v'.repeat(16385)},p=>p.features[0].address={k:123},
  p=>p.next_cursor='c'.repeat(4097),p=>p.next_cursor=123
 ]){const p=page();mutate(p);assert.throws(()=>checkSearchPage(p),/changed while loading/);}
 const pointEndW=structuredClone(feature);pointEndW.geometry.coordinates=[-180,-90];assert.equal(checkSearchPage({...page(),features:[pointEndW]}).features.length,1);
 const pointEndE=structuredClone(feature);pointEndE.geometry.coordinates=[180,90];assert.equal(checkSearchPage({...page(),features:[pointEndE]}).features.length,1);
 const node1={...structuredClone(feature),id:'osm:node:1',osm_type:'node',osm_id:'1'},way1={...structuredClone(feature),id:'osm:way:1',osm_type:'way',osm_id:'1'};
 assert.equal(checkSearchPage({...page(),features:[node1,way1]}).features.length,2);
 const line10k_a={...structuredClone(feature),id:'osm:way:1001',osm_type:'way',osm_id:'1001',geometry:{type:'LineString',coordinates:Array.from({length:10000},(_,i)=>[+(77+(i*.00001)).toFixed(5),12.97])}};
 const line10k_b={...structuredClone(feature),id:'osm:way:1002',osm_type:'way',osm_id:'1002',geometry:{type:'LineString',coordinates:Array.from({length:10000},(_,i)=>[+(77+(i*.00001)).toFixed(5),12.98])}};
 assert.equal(line10k_a.geometry.coordinates.length,10000);assert.equal(line10k_b.geometry.coordinates.length,10000);assert.equal(line10k_a.geometry.coordinates.length+line10k_b.geometry.coordinates.length,20000);
 assert.equal(checkSearchPage({...page(),features:[line10k_a,line10k_b]}).features.length,2);
 const line10k_b_overflow={...structuredClone(line10k_b),geometry:{type:'LineString',coordinates:[...line10k_b.geometry.coordinates,[77.5,12.5]]}};
 assert.equal(line10k_a.geometry.coordinates.length+line10k_b_overflow.geometry.coordinates.length,20001);assert.throws(()=>checkSearchPage({...page(),features:[line10k_a,line10k_b_overflow]}),/changed while loading/);
 const boundLabel={...structuredClone(feature),label:{...feature.label,text:'x'.repeat(4096)}};assert.equal(checkSearchPage({...page(),features:[boundLabel]}).features[0].label.text,'x'.repeat(4096));
 const sourceCategory='k'.repeat(256)+':'+ 'v'.repeat(4096);assert.equal(checkSearchPage({...page(),features:[{...structuredClone(feature),category:sourceCategory}]}).features[0].category,sourceCategory);
 const boundKey={...structuredClone(feature),address:{['k'.repeat(256)]:'v'}},boundValue={...structuredClone(feature),address:{k:'v'.repeat(16384)}};
 assert.deepEqual(checkSearchPage({...page(),features:[boundKey]}).features[0].address,{['k'.repeat(256)]:'v'});assert.deepEqual(checkSearchPage({...page(),features:[boundValue]}).features[0].address,{k:'v'.repeat(16384)});
 const maxID='9223372036854775807',maxFeature={...structuredClone(feature),id:'osm:node:'+maxID,osm_id:maxID};assert.equal(checkSearchPage({...page(),features:[maxFeature]}).features[0].osm_id,maxID);
 assert.equal(checkSearchPage({...page(),next_cursor:'c'.repeat(4096)}).next_cursor,'c'.repeat(4096));
 assert.throws(()=>checkSearchPage(page(),{...release,index_release:'sha256:'+'d'.repeat(64)}),/changed/);
});
const detailed=details=>({...page(),features:[{...structuredClone(feature),details}]});
test('place details are accepted only as the seven checked OpenStreetMap facts',()=>{
 const every={opening_hours:'Mo-Su 09:00-22:00',phone:'+91 (80) 2345-67.89',website:'https://example.com/menu?a=1#b',wheelchair:'limited',cuisine:'indian;chinese',brand:'Café Coffee Day',operator:'ಬಿಬಿಎಂಪಿ'};
 assert.deepEqual(checkSearchPage(detailed(every)).features[0].details,every);
 assert.equal(checkSearchPage(page()).features[0].details,undefined);
 checkSearchPage(detailed({}));
 for(const [key,values] of Object.entries({
  wheelchair:['yes','no','limited','designated'],
  phone:['123456','+123456789012345','080-2345 6789','(080) 2345 6789','+91.80.2345.6789'],
  website:['https://example.com','https://www.example.co.in:8443/a%20b?q=https://x.example/@y','https://ಉದಾಹರಣೆ.ಭಾರತ/'],
  brand:['é'.repeat(128)]
 }))for(const v of values)checkSearchPage(detailed({[key]:v}));
 const long='é'.repeat(128)+'x';
 for(const [key,values] of Object.entries({
  opening_hours:['',' Mo',' ','Mo ','\ufeffMo',long,'Mo\nTu','Mo\u0000','Mo\u0085Tu','Mo\ufffd','Mo\ud800',7,null,['Mo'],{}],
  phone:['12345','1234567890123456','++9180234567','91+80234567','((080) 2345 6789','080 2345 6789 ext 2','080/23456789','+918023456789;+918023456780','tel:+918023456789','080\t23456789','123456-','phone'],
  website:['http://example.com','javascript:alert(1)','JavaScript://example.com/%0Aalert(1)','data:text/html,x','//example.com','example.com','HTTPS://example.com','https://','https:///path','https:example.com','https://user@example.com','https://user:secret@example.com','https://@example.com','https://exa mple.com','https://example.com/a b','https://example.com\\@evil.example','https://example.com/\u00a0x','https://exa<mple.com','https://ex%61mple.com','https://example.com:port','https://example.com/'+'a'.repeat(240)],
  wheelchair:['Yes','true','partial','yes;no'],
  cuisine:[long],brand:['a\tb'],operator:['a\u007fb']
 }))for(const v of values)assert.throws(()=>checkSearchPage(detailed({[key]:v})),/changed while loading/,key+' '+JSON.stringify(v));
 for(const details of [null,[],'phone',7,{email:'a@example.com'},{'contact:phone':'+918023456789'},{toString:'x'},JSON.parse('{"__proto__":"x"}')])
  assert.throws(()=>checkSearchPage(detailed(details)),/changed while loading/,JSON.stringify(details));
});
test('a telephone link carries only the plus sign and digits',()=>{
 assert.equal(telephone('+91 (80) 2345-67.89'),'tel:+918023456789');assert.equal(telephone('080-2345 6789'),'tel:08023456789');
});
const item={kind:'place',id:'osm:node:7',label:'<b>Indiranagar</b>',secondary:'Bengaluru, Karnataka',category:'place:suburb',group:'other',point:[77.64,12.97],match:'exact'};
const pin={kind:'pin_code',id:'pin:560001',label:'560001',secondary:'PIN code',category:'',group:'other',point:[77.6,12.98],match:'exact'};
const typed={kind:'coordinate',id:'lonlat:77.5,-12.5',label:'-12.5, 77.5',secondary:'',category:'',group:'other',point:[77.5,-12.5],match:'exact'};
const suggestions=(...items)=>({release:structuredClone(release),suggestions:structuredClone(items.length?items:[item,pin,typed]),exhaustive:false});
test('a suggest page is accepted only with the search release, known kinds and their own identities',()=>{
 assert.equal(checkSuggestPage(suggestions()).suggestions.length,3);
 assert.equal(checkSuggestPage({...suggestions(),suggestions:[]},release).suggestions.length,0);
 const many=n=>suggestions(...Array.from({length:n},(_,i)=>({...item,id:'osm:node:'+(100+i)})));
 assert.equal(checkSuggestPage(many(10),release).suggestions.length,10);
 assert.throws(()=>checkSuggestPage(many(11)),/changed while loading/);
 assert.equal(checkSuggestPage(suggestions({...item,label:'x'.repeat(4096)})).suggestions.length,1);
 for(const mutate of [
  p=>p.release=null,p=>p.release.index_release='x',p=>p.release.production_admitted=true,p=>p.release.source_id='',p=>p.exhaustive=true,p=>delete p.exhaustive,
  p=>p.suggestions=null,p=>p.suggestions[0]=null,p=>p.suggestions.push(p.suggestions[0]),
  p=>p.suggestions[0].kind='area',p=>p.suggestions[0].id='osm:area:1',p=>p.suggestions[0].id='pin:560001',p=>p.suggestions[1].id='pin:56001',p=>p.suggestions[1].id='osm:node:1',
  ...['lonlat:','lonlat:77.5','lonlat:77.5,','lonlat:77.5,x','lonlat:77.5,Infinity','lonlat:77.5,12,1','latlon:12,77.5','lonlat:181,12','lonlat: 77.5,12'].map(id=>p=>p.suggestions[2].id=id),
  p=>p.suggestions[0].label='',p=>p.suggestions[0].label=7,p=>p.suggestions[0].label='x'.repeat(4097),
  p=>p.suggestions[0].secondary=null,p=>p.suggestions[0].secondary='x'.repeat(4097),p=>delete p.suggestions[0].category,p=>p.suggestions[0].category='x'.repeat(4354),
  p=>p.suggestions[0].point=null,p=>p.suggestions[0].point=[77],p=>p.suggestions[0].point=[77,12,0],p=>p.suggestions[0].point=['77',12],p=>p.suggestions[0].point=[NaN,12],p=>p.suggestions[0].point=[181,12],p=>p.suggestions[0].point=[77,-91],
  p=>delete p.suggestions[0].match,p=>p.suggestions[0].match='close'
 ]){const p=suggestions();mutate(p);assert.throws(()=>checkSuggestPage(p),/changed while loading/,String(mutate));}
 assert.throws(()=>checkSuggestPage(null),/changed while loading/);
 assert.throws(()=>checkSuggestPage(suggestions(),{...release,index_release:'sha256:'+'d'.repeat(64)}),/changed/);
});
test('suggest is a path the discovery transport will request',async()=>{
 const {discoveryRequest}=await import('../../apps/web/src/map/discovery.ts');
 const asked=[];
 const body=await discoveryRequest('suggest',new URLSearchParams({q:'ind'}),new AbortController().signal,{fetch:async(service,path)=>{asked.push([service,path]);return new Response(JSON.stringify(suggestions()));}});
 assert.deepEqual(asked,[['search','suggest?q=ind']]);assert.equal(checkSuggestPage(body).suggestions.length,3);
});
test('query budget is UTF-8 bytes and inert strings stay data',()=>{
 assert.equal(searchText('é'.repeat(64)).length,64);assert.throws(()=>searchText('é'.repeat(65)));assert.throws(()=>searchText(''));assert.throws(()=>searchText('a\n'));assert.equal(searchText('<script>literal</script>'),'<script>literal</script>');
 assert.equal(new TextEncoder().encode('x'.repeat(128)).length,128);assert.equal(searchText('x'.repeat(128)),'x'.repeat(128));
 assert.equal(new TextEncoder().encode('x'.repeat(129)).length,129);assert.throws(()=>searchText('x'.repeat(129)));assert.throws(()=>searchText('a\x7f'));
});
test('coordinate dispatch binds the exact explicit query and postal coverage identity',()=>{
 const v={kind:'coordinate',location:{lon:77.6,lat:12.98},postal:{matches:[],supported_coverage:true,release:{country_iso:'IN',release_id:release.release_id,coverage_release_id:release.coverage_release_id}}};
 assert.deepEqual(coordinateEndpoint('latlon:12.98,77.6',v).point,[77.6,12.98]);assert.match(coordinateEndpoint('lonlat:77.6,12.98',v).release,/coverage/);
 assert.throws(()=>coordinateEndpoint('lonlat:77.61,12.98',v));assert.throws(()=>coordinateEndpoint('place:example',v));assert.throws(()=>coordinateEndpoint('lonlat:77.6,12.98',{...v,postal:{...v.postal,supported_coverage:false}}));
});

test('discovery transport bounds streams, cancels readers and never exposes upstream text',async()=>{
 const {discoveryRequest}=await import('../../apps/web/src/map/discovery.ts');
 const logs=[],original=console.info;console.info=v=>logs.push(JSON.parse(v));
 const signal=new AbortController().signal;
 const run=response=>discoveryRequest('search',new URLSearchParams({q:'SENSITIVE-SEARCH-CANARY'}),signal,{fetch:async()=>response});
 try{
  for(const bytes of [new TextEncoder().encode('{"raw":"PRIVATE-ERROR-CANARY"'),new Uint8Array([255]),new Uint8Array(1048577)]){
   let cancelled=false;
   const response=bytes.length>1048576?new Response(new ReadableStream({start(c){c.enqueue(bytes);},cancel(){cancelled=true;}}),{headers:{'X-Request-ID':'bad request id private'}}):undefined;
   // Invalid JSON/UTF8 need EOF; overflow must cancel before reaching EOF.
   if(bytes.length<=1048576){const finite=new Response(bytes);await assert.rejects(run(finite),/changed while loading/);}else{await assert.rejects(run(response),/changed while loading/);assert.equal(cancelled,true);assert.equal(response.body.locked,false);}
  }
  const exact=new TextEncoder().encode('"'+'a'.repeat(1048574)+'"');assert.equal(exact.length,1048576);assert.equal((await run(new Response(exact))).length,1048574);
  const broken=new Response(new ReadableStream({start(c){c.error(Error('PRIVATE-ERROR-CANARY'));}}));await assert.rejects(run(broken),/changed while loading/);assert.equal(broken.body.locked,false);
  const abort=new AbortController();let entered,cancelled=false;const held=new Promise(r=>entered=r);
  const pending=discoveryRequest('features/osm:node:1',new URLSearchParams(),abort.signal,{fetch:async()=>new Response(new ReadableStream({pull(){entered();},cancel(){cancelled=true;}}))});
  await held;abort.abort();await assert.rejects(pending,{name:'AbortError'});assert.equal(cancelled,true);
  let fetched=false;await assert.rejects(discoveryRequest('../private',new URLSearchParams(),signal,{fetch:async()=>{fetched=true;throw Error('private');}}),/isn.t (working|available)|unavailable/);assert.equal(fetched,false);
  await assert.rejects(run(new Response('{"error":{"code":"FEATURE_NOT_FOUND","detail":"PRIVATE-ERROR-CANARY"}}',{status:404})),/no longer on the map/);
  await assert.rejects(run(new Response('{"error":{"code":"FEATURE_UNAVAILABLE","detail":"PRIVATE-ERROR-CANARY"}}',{status:404})),/in search yet/);
  assert.equal(JSON.stringify(logs).includes('CANARY'),false);assert.ok(logs.some(x=>x.cause==='request_cancelled'));
  for(const row of logs){assert.deepEqual(Object.keys(row).sort(),['cause','elapsed_ms','operation','request_id','stage']);assert.equal(row.operation,'public_search');assert.ok(Number.isFinite(row.elapsed_ms));}
 }finally{console.info=original;}
});

test('country coordinates require explicit capabilities and source release without inventing postal coverage',()=>{
 const value={kind:'coordinate',coordinate_scope:'country_development',coordinate_release:structuredClone(release),location:{lon:77.6,lat:12.98},postal:{supported_coverage:false,matches:[],release:{country_iso:'IN',release_id:release.release_id,coverage_release_id:release.coverage_release_id}}};
 assert.throws(()=>coordinateEndpoint('lonlat:77.6,12.98',value));
 assert.deepEqual(coordinateEndpoint('lonlat:77.6,12.98',value,true).point,[77.6,12.98]);
 for(const change of [v=>v.coordinate_release.source_sha256='bad',v=>v.coordinate_release.production_admitted=true,v=>v.location.lon=120]){const bad=structuredClone(value);change(bad);assert.throws(()=>coordinateEndpoint('lonlat:77.6,12.98',bad,true));}
 const observation={kind:'postcode_observation',country_iso:'IN',postal_code:'560001',observation_status:'observed',official_directory:false,boundary_available:false,coverage_complete:false,release:structuredClone(release)};
 assert.equal(checkCountryPostcodeObservation(observation,'560001',true),'560001');
 assert.throws(()=>checkCountryPostcodeObservation(observation,'560001',false));
 for(const change of [v=>v.postal_code='110001',v=>v.official_directory=true,v=>v.boundary_available=true,v=>v.coverage_complete=true,v=>v.release.production_admitted=true]){const bad=structuredClone(observation);change(bad);assert.throws(()=>checkCountryPostcodeObservation(bad,'560001',true));}
});
