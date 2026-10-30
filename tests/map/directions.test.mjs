import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({resolve(specifier,context,nextResolve){return nextResolve(['./model','./release'].includes(specifier)&&context.parentURL?.endsWith('/directions.ts')?specifier+'.ts':specifier,context);}});
const {checkDirections,checkRouteCapabilities,routeRequest,directionRequest}=await import('../../apps/web/src/map/directions.ts');
const {ReleaseClient}=await import('../../apps/web/src/map/release.ts');
const hash=c=>'sha256:'+c.repeat(64);
const caps={graph_release:hash('1'),coverage_snapshot:hash('2'),profile_gate:hash('3'),production_admitted:false,eta_model:'static_model',live_traffic:false,departure_time:false,ferry_exclusion:true,modes:['car','truck','bicycle','pedestrian'].map(profile=>({profile,available:true,reason:'SYNTHETIC_CORPUS_ONLY'}))};
const q=routeRequest([['77','12'],['77.001','12']],'car',caps,false,[]);
function result(){return {id:hash('4'),coverage_snapshot:hash('2'),coverage_source_release_id:'00000000-0000-4000-8000-000000000905',profile_gate:hash('3'),alternatives_supported:true,routes:[{id:hash('5'),graph_release:hash('1'),profile_release:hash('6'),profile:'car',eta_model:'static_model',production_admitted:false,coverage_validated:true,requested_locations:q.locations,distance_m:110,duration_s:12,legs:[{index:0,coordinates:[[77,12],[77.001,12]],distance_m:110,duration_s:12,maneuvers:[{instruction:'Continue east.',begin_shape_index:0,end_shape_index:1,distance_m:110,duration_s:12}]}],maneuver_modes:[[{travel_mode:'drive',travel_type:'car'}]],edge_walks:[[{edge_id:'9007199254740993',osm_way_id:'41',forward:true,begin_shape_index:0,end_shape_index:1}]]}]};}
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
 assert.throws(()=>routeRequest([['1','2'],['2','2']],'car',unavailCarCaps,false,[]),/travel mode is unavailable/);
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
 ]){const s=result();mutate(s);assert.throws(()=>checkDirections(s,q),/inconsistent/);}
 const coords1000=Array.from({length:1000},(_,i)=>[+(77+i*(.001/999)).toFixed(7),12]);
 assert.equal(coords1000.length,1000);assert.deepEqual(coords1000[0],[77,12]);assert.deepEqual(coords1000[999],[77.001,12]);
 const res1000=result();res1000.routes[0].legs[0].coordinates=coords1000;res1000.routes[0].legs[0].maneuvers[0].end_shape_index=999;res1000.routes[0].edge_walks[0][0].end_shape_index=999;
 assert.equal(checkDirections(res1000,q).routes[0].legs[0].coordinates.length,1000);
 const bq=routeRequest([['77','12'],['77.001','12']],'bicycle',caps,false,[]),bRes=result();
 bRes.routes[0].profile='bicycle';bRes.routes[0].maneuver_modes=[[{travel_mode:'pedestrian',travel_type:'foot'}]];
 assert.equal(checkDirections(bRes,bq).routes[0].profile,'bicycle');
 const bResBad=structuredClone(bRes);bResBad.routes[0].maneuver_modes[0][0].travel_type='car';assert.throws(()=>checkDirections(bResBad,bq),/inconsistent/);
 const sToken={...result(),save_selection:'a'.repeat(64)};assert.equal(checkDirections(sToken,q).save_selection,'a'.repeat(64));
 const res3=result(),r1=structuredClone(res3.routes[0]),r2={...structuredClone(res3.routes[0]),id:hash('7')},r3={...structuredClone(res3.routes[0]),id:hash('9')};
 res3.routes=[r1,r2,r3];assert.equal(checkDirections(res3,q).routes.length,3);
 const r4={...structuredClone(res3.routes[0]),id:hash('b')};assert.throws(()=>checkDirections({...res3,routes:[r1,r2,r3,r4]},q),/inconsistent/);
});
test('only explicit validated static modes can be offered',()=>{
 assert.equal(checkRouteCapabilities(caps),caps);
 assert.equal(checkRouteCapabilities({...caps,scope:'inactive_synthetic_validated_profiles'}).scope,'inactive_synthetic_validated_profiles');assert.throws(()=>checkRouteCapabilities({...caps,scope:'unknown_scope'}));
 for(const change of [{live_traffic:true},{production_admitted:true},{profile_gate:''},{modes:[{profile:'motorcycle',available:true}]},{departure_time:true},{eta_model:'live'},{coverage_snapshot:'bad-hash'},{modes:[...caps.modes,caps.modes[0]]},{modes:[{profile:'car',available:'true',reason:'test'}]}])assert.throws(()=>checkRouteCapabilities({...caps,...change}));
});

test('regional primary-route capability is explicit and preserves every path check',()=>{
 const regional={...caps,scope:'regional_development',alternatives_supported:false};
 const country={...regional,scope:'country_development'};checkRouteCapabilities(country);assert.equal(routeRequest([['77','12'],['77.001','12']],'car',country,false,[]).alternatives,false);assert.throws(()=>checkRouteCapabilities({...country,alternatives_supported:true}));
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
  const unavailable='Map services are temporarily unavailable. Wait a moment, then calculate again.';
  for(const status of [429,503]){
   response=new Response('{}',{status,headers});
   await assert.rejects(directionRequest('directions',new AbortController().signal,q,client),{message:unavailable});assert.equal(client.pin.release,release);
  }
  for(const status of [409,426]){
   response=new Response('{}',{status,headers});
   await assert.rejects(directionRequest('directions',new AbortController().signal,q,client),{message:'This map release has expired or changed. Reload the current map, then calculate again.'});assert.equal(client.pin.release,release);
  }
  response=new Response('{}',{headers:{...headers,'X-Maps-Release':'b'.repeat(64)}});
  await assert.rejects(directionRequest('directions',new AbortController().signal,q,client),{message:'The map response could not be verified. Reload the current map, then calculate again.'});
  let recovered=0;client.onRecovery=()=>recovered++;response=new Response('{"ok":true}',{headers});
  assert.deepEqual(await directionRequest('directions',new AbortController().signal,q,client),{ok:true});assert.equal(recovered,1);assert.equal(client.pin.release,release);assert.equal(requests,7);
  const abort=new AbortController();globalThis.fetch=async()=>{abort.abort();throw new DOMException('Request cancelled','AbortError');};
  await assert.rejects(directionRequest('directions',abort.signal,q,client),{name:'AbortError'});
 }finally{globalThis.fetch=original;}
});
