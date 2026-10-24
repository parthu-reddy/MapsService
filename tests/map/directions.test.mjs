import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({resolve(specifier,context,nextResolve){return nextResolve(specifier==='./model'&&context.parentURL?.endsWith('/directions.ts')?'./model.ts':specifier,context);}});
const {checkDirections,checkRouteCapabilities,routeRequest}=await import('../../apps/web/src/map/directions.ts');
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
});
test('response identity geometry SI summaries and narrative are one checked unit',()=>{
 assert.equal(checkDirections(result(),q).routes[0].edge_walks[0][0].edge_id,'9007199254740993');
 for(const mutate of [s=>s.profile_gate=hash('8'),s=>s.routes[0].profile='truck',s=>s.routes[0].graph_release=hash('8'),s=>s.routes[0].requested_locations=[...q.locations].reverse(),s=>s.routes[0].legs[0].maneuvers[0].end_shape_index=99,s=>s.routes[0].legs[0].coordinates[0][0]=NaN,s=>s.routes[0].distance_m=9999,s=>s.routes[0].maneuver_modes[0][0].travel_mode='transit',s=>s.routes.push(structuredClone(s.routes[0])),s=>s.routes[0].coverage_validated=false,s=>s.routes[0]=null,s=>s.routes[0].legs[0]=null,s=>s.coverage_source_release_id='not-a-release',s=>s.routes[0].legs[0].coordinates=Array(1001).fill([77,12])]){const s=result();mutate(s);assert.throws(()=>checkDirections(s,q),/inconsistent/);}
});
test('only explicit validated static modes can be offered',()=>{
 assert.equal(checkRouteCapabilities(caps),caps);for(const change of [{live_traffic:true},{production_admitted:true},{profile_gate:''},{modes:[{profile:'motorcycle',available:true}]}])assert.throws(()=>checkRouteCapabilities({...caps,...change}));
});
