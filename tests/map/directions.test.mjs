import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
import {readFile} from 'node:fs/promises';
registerHooks({resolve(s,c,next){return next(/^\.\.?\/[\w/-]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);}});
const {MANEUVER_TYPES,checkDirections,checkRouteCapabilities,routeRequest,directionRequest,renewedRequest,RouteError}=await import('../../apps/web/src/map/directions.ts');
const {ReleaseClient}=await import('../../apps/web/src/map/release.ts');
const hash=c=>'sha256:'+c.repeat(64);
const caps={graph_release:hash('1'),coverage_snapshot:hash('2'),profile_gate:hash('3'),production_admitted:false,eta_model:'static_model',live_traffic:false,departure_time:false,ferry_exclusion:true,modes:['car','truck','bicycle','pedestrian'].map(profile=>({profile,available:true,reason:'SYNTHETIC_CORPUS_ONLY'}))};
const q=routeRequest([['77','12'],['77.001','12']],'car',caps,false,[]);
function result(){return {id:hash('4'),coverage_snapshot:hash('2'),coverage_source_release_id:'00000000-0000-4000-8000-000000000905',profile_gate:hash('3'),alternatives_supported:true,routes:[{id:hash('5'),graph_release:hash('1'),profile_release:hash('6'),profile:'car',eta_model:'static_model',production_admitted:false,coverage_validated:true,requested_locations:q.locations,summary:{via:['NH 44']},distance_m:110,duration_s:12,legs:[{index:0,coordinates:[[77,12],[77.001,12]],distance_m:110,duration_s:12,maneuvers:[{type:'roundabout_enter',street_names:['NH 44','Hosur Road'],roundabout_exit_count:2,instruction:'Continue east.',begin_shape_index:0,end_shape_index:1,distance_m:110,duration_s:12}]}],maneuver_modes:[[{travel_mode:'drive',travel_type:'car'}]],edge_walks:[[{edge_id:'9007199254740993',osm_way_id:'41',forward:true,begin_shape_index:0,end_shape_index:1}]]}]};}
test('route request preserves visit order repeated stops and strict SI units',()=>{
 assert.deepEqual(q.locations,[{lon:77,lat:12},{lon:77.001,lat:12}]);
 assert.equal(routeRequest([['1','2'],['2','2'],['1','2']],'car',caps,false,[]).locations.length,3);assert.equal(routeRequest(Array.from({length:16},(_,i)=>[String(1+i/10),'2']),'car',caps,false,[]).locations.length,16);
 for(const rows of [[['1','2']],[['1','2'],['1','2']],[['','2'],['1','2']],Array(17).fill(['1','2'])])assert.throws(()=>routeRequest(rows,'car',caps,false,[]));
 const vehicle=routeRequest([['1','2'],['2','2']],'truck',caps,true,['3','2.5','8','10000']).vehicle;assert.deepEqual(vehicle,{height_m:3,width_m:2.5,length_m:8,weight_kg:10000});
 for(const v of [['3.001','2.5','8','10000'],['3','2.5','8','10001'],['3','2.5','8',''],['11','2.5','8','10000']])assert.throws(()=>routeRequest([['1','2'],['2','2']],'truck',caps,false,v));
 const truckBounds=[
  [['0.1','2.5','8','10000'],{height_m:0.1,width_m:2.5,length_m:8,weight_kg:10000}],
  [['10','2.5','8','10000'],{height_m:10,width_m:2.5,length_m:8,weight_kg:10000}],
  [['3','0.1','8','10000'],{height_m:3,width_m:0.1,length_m:8,weight_kg:10000}],
  [['3','5','8','10000'],{height_m:3,width_m:5,length_m:8,weight_kg:10000}],
  [['3','2.5','0.1','10000'],{height_m:3,width_m:2.5,length_m:0.1,weight_kg:10000}],
  [['3','2.5','30','10000'],{height_m:3,width_m:2.5,length_m:30,weight_kg:10000}],
  [['3','2.5','8','100'],{height_m:3,width_m:2.5,length_m:8,weight_kg:100}],
  [['3','2.5','8','100000'],{height_m:3,width_m:2.5,length_m:8,weight_kg:100000}]];
 for(const [input,expected] of truckBounds)assert.deepEqual(routeRequest([['1','2'],['2','2']],'truck',caps,false,input).vehicle,expected);
 for(const v of [['0.09','2.5','8','10000'],['10.01','2.5','8','10000'],['3','0.09','8','10000'],['3','5.01','8','10000'],['3','2.5','0.09','10000'],['3','2.5','30.01','10000'],['3','2.5','8','90'],['3','2.5','8','100010']])assert.throws(()=>routeRequest([['1','2'],['2','2']],'truck',caps,false,v));
 for(const badH of ['3e0','+3',' 3','3,0'])assert.throws(()=>routeRequest([['1','2'],['2','2']],'truck',caps,false,[badH,'2.5','8','10000']));
 const unavailCarCaps={...caps,modes:caps.modes.map(m=>m.profile==='car'?{...m,available:false}:m)};
 assert.throws(()=>routeRequest([['1','2'],['2','2']],'car',unavailCarCaps,false,[]),/way of travelling isn.t available/);
});
test('response identity geometry SI summaries and narrative are one checked unit',()=>{
 assert.equal(checkDirections(result(),q).routes[0].edge_walks[0][0].edge_id,'9007199254740993');
 for(const mutate of [
  s=>s.profile_gate=hash('8'),s=>s.routes[0].profile='truck',s=>s.routes[0].graph_release=hash('8'),s=>s.routes[0].requested_locations=[...q.locations].reverse(),
  s=>s.routes[0].legs[0].maneuvers[0].end_shape_index=99,s=>s.routes[0].legs[0].coordinates[0][0]=NaN,s=>s.routes[0].distance_m=9999,s=>s.routes[0].maneuver_modes[0][0].travel_mode='transit',
  s=>s.routes.push(structuredClone(s.routes[0])),s=>s.routes[0].coverage_validated=false,s=>s.routes[0]=null,s=>s.routes[0].legs[0]=null,
  s=>s.coverage_source_release_id='not-a-release',s=>s.routes[0].legs[0].coordinates=Array(1001).fill([77,12]),
  s=>s.routes[0].duration_s=-1,s=>s.routes[0].duration_s=NaN,s=>s.routes[0].legs[0].distance_m=Infinity,s=>s.routes[0].legs[0].maneuvers[0].duration_s=-1,
  s=>s.routes[0].edge_walks[0][0].edge_id='edge_abc',s=>s.routes[0].edge_walks[0][0].osm_way_id='1'+'0'.repeat(20),s=>s.routes[0].edge_walks[0][0].forward='true',s=>s.routes[0].edge_walks[0][0].end_shape_index=s.routes[0].edge_walks[0][0].begin_shape_index,
  s=>s.routes[0].legs[0].maneuvers[0].begin_shape_index=1,s=>s.routes[0].legs[0].maneuvers[0].end_shape_index=0,
  s=>s.save_selection='a'.repeat(63),s=>s.save_selection='sha256:'+'a'.repeat(64),s=>s.save_selection='g'.repeat(64)
 ]){const s=result();mutate(s);assert.throws(()=>checkDirections(s,q),/went wrong/);}
 const coords1000=Array.from({length:1000},(_,i)=>[+(77+i*(.001/999)).toFixed(7),12]);
 assert.equal(coords1000.length,1000);assert.deepEqual(coords1000[0],[77,12]);assert.deepEqual(coords1000[999],[77.001,12]);
 const res1000=result();res1000.routes[0].legs[0].coordinates=coords1000;res1000.routes[0].legs[0].maneuvers[0].end_shape_index=999;res1000.routes[0].edge_walks[0][0].end_shape_index=999;
 assert.equal(checkDirections(res1000,q).routes[0].legs[0].coordinates.length,1000);
 const bq=routeRequest([['77','12'],['77.001','12']],'bicycle',caps,false,[]),bRes=result();
 bRes.routes[0].profile='bicycle';bRes.routes[0].maneuver_modes=[[{travel_mode:'pedestrian',travel_type:'foot'}]];
 assert.equal(checkDirections(bRes,bq).routes[0].profile,'bicycle');
 const bResBad=structuredClone(bRes);bResBad.routes[0].maneuver_modes[0][0].travel_type='car';assert.throws(()=>checkDirections(bResBad,bq),/went wrong/);
 const sToken={...result(),save_selection:'a'.repeat(64)};assert.equal(checkDirections(sToken,q).save_selection,'a'.repeat(64));
 const res3=result(),r1=structuredClone(res3.routes[0]),r2={...structuredClone(res3.routes[0]),id:hash('7')},r3={...structuredClone(res3.routes[0]),id:hash('9')};
 res3.routes=[r1,r2,r3];assert.equal(checkDirections(res3,q).routes.length,3);
 const r4={...structuredClone(res3.routes[0]),id:hash('b')};assert.throws(()=>checkDirections({...res3,routes:[r1,r2,r3,r4]},q),/went wrong/);
});
test('maneuver type, street names, exit count and via are checked, and types match the contract',async()=>{
 const step=s=>s.routes[0].legs[0].maneuvers[0],spec=JSON.parse(await readFile(new URL('../../contracts/openapi/routing-directions-candidate-v1.json',import.meta.url),'utf8'));
 assert.deepEqual([...MANEUVER_TYPES],spec.components.schemas.RouteManeuver.properties.type.enum);
 for(const type of MANEUVER_TYPES){const s=result();step(s).type=type;assert.equal(step(checkDirections(s,q)).type,type);}
 for(const accept of [
  s=>delete step(s).roundabout_exit_count,s=>step(s).roundabout_exit_count=99,s=>{step(s).street_names=[];s.routes[0].summary.via=[];},
  s=>step(s).street_names=['NH 44','b','c','d'],s=>step(s).street_names=['NH 44','x'.repeat(256)],s=>step(s).street_names=['NH 44','ರ'.repeat(85)]
 ]){const s=result();accept(s);checkDirections(s,q);}
 for(const mutate of [
  s=>delete step(s).type,s=>step(s).type=10,s=>step(s).type='hover',s=>step(s).type='toString',s=>step(s).type=['right'],
  s=>delete step(s).street_names,s=>step(s).street_names=null,s=>step(s).street_names='NH 44',s=>step(s).street_names=['NH 44','b','c','d','e'],
  s=>step(s).street_names=['NH 44',''],s=>step(s).street_names=['NH 44',7],s=>step(s).street_names=['NH 44','x'.repeat(257)],s=>step(s).street_names=['NH 44','ರ'.repeat(86)],
  s=>step(s).roundabout_exit_count=0,s=>step(s).roundabout_exit_count=100,s=>step(s).roundabout_exit_count=1.5,s=>step(s).roundabout_exit_count='2',s=>step(s).roundabout_exit_count=null,
  s=>delete s.routes[0].summary,s=>s.routes[0].summary=null,s=>s.routes[0].summary={},s=>s.routes[0].summary.via='NH 44',s=>s.routes[0].summary.via=[''],
  s=>s.routes[0].summary.via=['NH 44','NH 44'],s=>s.routes[0].summary.via=['A road the route never uses'],
  s=>{step(s).street_names=['a','b','c'];s.routes[0].summary.via=['a','b','c'];}
 ]){const s=result();mutate(s);assert.throws(()=>checkDirections(s,q),/went wrong/,mutate.toString());}
});
test('only explicit validated static modes can be offered',()=>{
 assert.equal(checkRouteCapabilities(caps),caps);
 assert.equal(checkRouteCapabilities({...caps,scope:'inactive_synthetic_validated_profiles'}).scope,'inactive_synthetic_validated_profiles');assert.throws(()=>checkRouteCapabilities({...caps,scope:'unknown_scope'}));
 for(const change of [{live_traffic:true},{production_admitted:true},{profile_gate:''},{modes:[{profile:'motorcycle',available:true}]},{departure_time:true},{eta_model:'live'},{coverage_snapshot:'bad-hash'},{modes:[...caps.modes,caps.modes[0]]},{modes:[{profile:'car',available:'true',reason:'test'}]}])assert.throws(()=>checkRouteCapabilities({...caps,...change}));
});

test('regional primary-route capability is explicit and preserves every path check',()=>{
 const regional={...caps,scope:'regional_development',alternatives_supported:false};
 const country={...regional,scope:'country_development',alternatives_supported:true};checkRouteCapabilities(country);assert.throws(()=>checkRouteCapabilities({...country,alternatives_supported:false}));
 const near=routeRequest([['77','12'],['77.001','12']],'car',country,false,[]);assert.equal(near.alternatives,true);assert.equal(checkDirections(result(),near).routes.length,result().routes.length);assert.throws(()=>checkDirections({...result(),alternatives_supported:false},near));
 assert.equal(routeRequest([['77','12'],['77.001','12'],['77.002','12']],'car',country,false,[]).alternatives,false);
 checkRouteCapabilities(regional);const request=routeRequest([['77','12'],['77.001','12']],'car',regional,false,[]);assert.equal(request.alternatives,false);
 assert.equal(routeRequest([['77','12'],['77.001','12']],'car',country,false,[]).routing_scope,'country_development');
 const response={...result(),alternatives_supported:false};assert.equal(checkDirections(response,request).routes.length,1);
 assert.throws(()=>checkDirections(response,q));assert.throws(()=>checkDirections({...response,alternatives_supported:true},request));assert.throws(()=>checkRouteCapabilities({...regional,alternatives_supported:true}));
 const corrupt=structuredClone(response);corrupt.routes[0].edge_walks[0][0].end_shape_index=0;assert.throws(()=>checkDirections(corrupt,request));
});

test('release failures have readable routing recovery without changing the pin or cancellation',async()=>{
 const original=globalThis.fetch,base='https://maps.example/api/v1/release/',release='a'.repeat(64);
 const context={contract:1,release,synthetic:true,expires_at_utc:new Date(Date.now()+60000).toISOString(),services:Object.fromEntries(['graph','tiles','search'].map(s=>[s,base+`v1/sets/${release}/${s}/`]))};
 const headers={'Content-Type':'application/json','X-Maps-Release':release,'X-Maps-Contract':'1'};
 let response=new Response(JSON.stringify(context),{headers}),requests=0;
 globalThis.fetch=async()=>{requests++;return response;};
 try{
  const client=new ReleaseClient(base);await client.connect();
  const unavailable='The map service is having trouble. Wait a moment, then try again.';
  for(const [status,message] of [[429,'Directions are busy. Try again in a moment.'],[503,unavailable]]){
   response=new Response('{}',{status,headers});
   await assert.rejects(directionRequest('directions',new AbortController().signal,q,client),{message});assert.equal(client.pin.release,release);
  }
  for(const status of [409,426]){
   response=new Response('{}',{status,headers});
   await assert.rejects(directionRequest('directions',new AbortController().signal,q,client),{message:'The map was updated. Reload the page, then try again.'});assert.equal(client.pin.release,release);
  }
  response=new Response('{}',{headers:{...headers,'X-Maps-Release':'b'.repeat(64)}});
  await assert.rejects(directionRequest('directions',new AbortController().signal,q,client),{message:'We couldn\'t trust that answer. Reload the page, then try again.'});
  let recovered=0;client.onRecovery=()=>recovered++;response=new Response('{"ok":true}',{headers});
  assert.deepEqual(await directionRequest('directions',new AbortController().signal,q,client),{ok:true});assert.equal(recovered,1);assert.equal(client.pin.release,release);assert.equal(requests,7);
  const abort=new AbortController();globalThis.fetch=async()=>{abort.abort();throw new DOMException('Request cancelled','AbortError');};
  await assert.rejects(directionRequest('directions',abort.signal,q,client),{name:'AbortError'});
 }finally{globalThis.fetch=original;}
});

const {analysisCapabilities,analysisInput,analysisResult,analysisBudgets}=await import('../../apps/web/src/map/analyses.ts');
const acaps={...caps,transit:false,fleet_optimisation:false,features:Object.fromEntries(Object.entries(analysisBudgets).map(([name,ms])=>[name,{available:true,reason:'SYNTHETIC_ONLY',deadline_ms:ms-(name==='elevation'?1000:2000),max_concurrent_requests:1,max_queued_requests:0}])),elevation_dem:{synthetic:true,source:'owned-grid',date:'2026-11-07',resolution_m:450,vertical_datum:'synthetic',dem_release:hash('7')}};
const opts={metric:'time_s',cutoffs:'60,120',policy:'fixed_start_fixed_end',spacing:'500',unit:'m'};
const selected={set:result(),alternative:0,request:q};
function envelope(data){return {id:hash('8'),graph_release:q.graph_release,profile_release:hash('6'),profile_gate:q.profile_gate,coverage_snapshot:q.coverage_snapshot,scope:'inactive_owned_synthetic_analysis',data};}
test('analysis UI keeps current route pins bounded options and unavailable capabilities explicit',()=>{
 assert.equal(analysisCapabilities(acaps).features.matrix.available,true);
 for(const bad of [{...acaps,production_admitted:true},{...acaps,features:{...acaps.features,matrix:{...acaps.features.matrix,deadline_ms:3000}}},{...acaps,elevation_dem:{...acaps.elevation_dem,synthetic:false}}])assert.throws(()=>analysisCapabilities(bad));
 for(const kind of Object.keys(analysisBudgets))assert.equal(analysisInput(kind,selected,acaps,opts).graph_release,q.graph_release);
 assert.throws(()=>analysisInput('matrix',selected,{...acaps,graph_release:hash('9')},opts));
 assert.throws(()=>analysisInput('matrix',null,acaps,opts));
 for(const cutoffs of ['0','120,60','60,','1,2,3,4,5','3601'])assert.throws(()=>analysisInput('isochrones',selected,acaps,{...opts,cutoffs}));
 for(const spacing of ['','449','10001','Infinity'])assert.throws(()=>analysisInput('elevation',selected,acaps,{...opts,spacing}));
 const truck={...selected,request:{...q,profile:'truck',vehicle:{height_m:3,width_m:2.5,length_m:8,weight_kg:10000},exclude_ferries:true}};
 assert.deepEqual(analysisInput('matrix',truck,acaps,opts).vehicle,truck.request.vehicle);assert.equal(analysisInput('matrix',truck,acaps,opts).exclude_ferries,true);
 assert.equal(analysisInput('match',selected,acaps,opts).trace.length,2);
});
test('analysis UI retains directed matrix indices and unknown costs instead of inventing zero',()=>{
 const input=analysisInput('matrix',selected,acaps,opts);
 const cells=[[{source_index:0,target_index:0,status:'IDENTITY_NO_TRAVEL',distance_m:0,duration_s:0},{source_index:0,target_index:1,status:'OK',distance_m:110,duration_s:12}],[{source_index:1,target_index:0,status:'UNREACHABLE',distance_m:null,duration_s:null},{source_index:1,target_index:1,status:'IDENTITY_NO_TRAVEL',distance_m:0,duration_s:0}]];
 const value=envelope({sources:input.sources,targets:input.targets,cells});
 assert.equal(analysisResult('matrix',value,input).matrix[1][0].duration_s,null);
 for(const mutate of [v=>v.data.cells[1][0].duration_s=0,v=>v.data.cells[0][1].source_index=1,v=>v.graph_release=hash('9'),v=>v.data.cells.pop()]){const bad=structuredClone(value);mutate(bad);assert.throws(()=>analysisResult('matrix',bad,input));}
});
test('analysis UI preserves elevation no-data units and rejects stale or mismatched responses',()=>{
 const input=analysisInput('elevation',selected,acaps,opts);
 const value=envelope({graph_release:q.graph_release,dem:acaps.elevation_dem,elevation_unit:'m',interpolation:'none',length_m:110,samples:[{position:[77,12],chainage_m:0,elevation:100,status:'sampled_nearest'},{position:[77.001,12],chainage_m:110,elevation:null,status:'no_data'}]});
 assert.equal(analysisResult('elevation',value,input).samples[1].elevation,null);
 for(const mutate of [v=>v.data.samples[1].elevation=0,v=>v.data.elevation_unit='ft',v=>v.data.dem.dem_release=hash('9'),v=>v.data.samples[1].chainage_m=0]){const bad=structuredClone(value);mutate(bad);assert.throws(()=>analysisResult('elevation',bad,input));}
});
test('a new route is asked for from the car, with its direction, to the same other stops and by the same rules',()=>{
 const country=routeRequest([['77','12'],['77.1','12']],'car',{...caps,scope:'country_development',alternatives_supported:true},true,[]),again=renewedRequest(country,[77.05,12.01],90);
 assert.deepEqual(again,{...country,alternatives:false,locations:[{lon:77.05,lat:12.01,heading:90},country.locations[1]]});
 assert.deepEqual(renewedRequest(country,[77.05,12.01],null).locations[0],{lon:77.05,lat:12.01});assert.equal(renewedRequest(country,[77.05,12.01],0).locations[0].heading,0);
 assert.equal('alternatives' in renewedRequest(q,[77.05,12.01],90),false);
 // The answer repeats the places, never the direction.
 const one=renewedRequest(q,[77,12],90),set={...result(),alternatives_supported:true};assert.equal(checkDirections(set,one),set);
});
test('a refusal keeps its code and the seconds that the service asks for',async()=>{
 const refuse=(status,code,headers={})=>{globalThis.fetch=async()=>new Response(JSON.stringify({error:{code}}),{status,headers});};const before=globalThis.fetch;
 const base='https://maps.test/api/v1/release/',release=new ReleaseClient(base),id='a'.repeat(64),services=Object.fromEntries(['graph','tiles','search'].map(s=>[s,base+'v1/sets/'+id+'/'+s+'/']));
 release.adopt({contract:1,release:id,expires_at_utc:'2099-01-01T00:00:00Z',synthetic:true,services});
 try{for(const [status,code,headers,want] of [[429,'RATE_LIMITED',{'Retry-After':'40'},['RELEASE_BUSY',40]],[503,'PROXY_API_BUSY',{'Retry-After':'1'},['RELEASE_UNAVAILABLE',1]],[409,'RELEASE_MISMATCH',{},['RELEASE_RELOAD_REQUIRED',0]],
  [422,'NO_ROUTE',{'X-Maps-Release':id,'X-Maps-Contract':'1','Retry-After':'Fri, 01 Jan 2027 00:00:00 GMT'},['NO_ROUTE',0]]]){
  refuse(status,code,headers);await assert.rejects(directionRequest('directions',new AbortController().signal,q,release),e=>e instanceof RouteError&&(assert.deepEqual([e.code,e.after],want),true));
 }}finally{globalThis.fetch=before;}
});
