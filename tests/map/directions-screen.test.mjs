import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(/^\.\.?\/[\w/-]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);}});
const {stopOptions,placeOptions,stopName,keyMove,dropIndex,unavailableModes,stepStreets,lineFeatures,roadGaps,failureHint}=await import('../../apps/web/src/directions/options.ts');
const {emptyStops,addStop,setStop,moveStop}=await import('../../apps/web/src/directions/stops.ts');
const {routeTime}=await import('../../apps/web/src/map/directions.ts');
const {otherRouteAt}=await import('../../apps/web/src/map/gestures.ts');

const suggestion=(kind,id,label)=>({kind,id,label,secondary:'Bengaluru',category:'',point:[77,12],match:'exact'});
const recent=[{text:'mg road'},{text:'Cafe',place:{id:'osm:node:1',label:'Cafe',secondary:'MG Road'}}];
const found=[suggestion('place','osm:node:7','Cafe'),suggestion('pin_code','pin:560001','560001')];
const kinds=options=>options.map(o=>[o.label,o.choice.type]);

test('an empty stop offers the device and recent places; typed text offers places and coordinates, never a PIN',()=>{
 assert.deepEqual(kinds(stopOptions('',recent,[],true)),[['Your location','here'],['Cafe','recent']]);
 assert.deepEqual(kinds(stopOptions('',recent,[],false)),[['Cafe','recent']]);
 assert.deepEqual(kinds(stopOptions('ca',[],found,true)),[['Cafe','place']]);
 // Without type-ahead there are no suggestions, and a coordinate is still read.
 assert.deepEqual(stopOptions('ca',[],[],true),[]);
 assert.deepEqual(stopOptions('10, 20',[],[],true).map(o=>o.choice.type),['coordinate','coordinate']);
 assert.deepEqual(kinds(placeOptions([{id:'osm:node:2',label:{text:'Park'},address:{'addr:city':'Bengaluru'},category:'leisure:park'}])),[['Park','place']]);
 assert.deepEqual([0,1,2].map(i=>stopName(i,3)),['From','Stop 2','To']);
});
test('an arrow moves a pin by 10 pixels, or 50 with Shift, and no other key does',()=>{
 const at={x:100,y:100};
 assert.deepEqual(['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].map(k=>keyMove(at,k,false)),[{x:90,y:100},{x:110,y:100},{x:100,y:90},{x:100,y:110}]);
 assert.deepEqual(keyMove(at,'ArrowUp',true),{x:100,y:50});
 for(const key of ['Enter','a','toString'])assert.equal(keyMove(at,key,false),null);
});
test('a dragged row lands after the rows whose middle it passed',()=>{
 let rows=addStop(emptyStops());
 rows.forEach((_,i)=>{rows=setStop(rows,i,{label:'ABC'[i],id:'coordinate',point:[77+i,12]});});
 const middles=[10,50,90],order=(from,y)=>moveStop(rows,from,dropIndex(middles,from,y)).map(r=>r.text).join('');
 assert.equal(order(0,5),'ABC');assert.equal(order(0,60),'BAC');assert.equal(order(0,200),'BCA');
 assert.equal(order(2,0),'CAB');assert.equal(order(2,30),'ACB');assert.equal(order(1,55),'ABC');
});
test('unavailable travel modes are named with their reason, and nothing is said when all work',()=>{
 const caps=modes=>({modes:modes.map(([profile,available,reason='GRAPH_NOT_BUILT'])=>({profile,available,reason}))});
 assert.equal(unavailableModes(caps([['car',true],['truck',true],['bicycle',true],['pedestrian',true]])),'');
 assert.equal(unavailableModes(caps([['car',true],['truck',true],['bicycle',false],['pedestrian',false]])),'Bike and Walk are unavailable: graph not built.');
 assert.equal(unavailableModes(caps([['car',true],['bicycle',true],['pedestrian',false,'']])),'Walk and Truck are unavailable: not offered here.');
});
test('a route time says hours',()=>{
 assert.deepEqual([59,61,3540,3541,3600,4800,7200].map(routeTime),['59 sec','2 min','59 min','1 hr','1 hr','1 hr 20 min','2 hr']);
});
test('a step names only the streets its instruction does not',()=>{
 assert.equal(stepStreets({instruction:'Turn left onto MG Road.',street_names:['MG Road','NH 44']}),'NH 44');
 assert.equal(stepStreets({instruction:'Turn left.',street_names:[]}),'');
});
test('every leg is a line, marked as of the selected route or another',()=>{
 const route=(id,...legs)=>({id,legs:legs.map(coordinates=>({coordinates}))});
 const features=lineFeatures([route('a',[[0,0],[1,1]],[[1,1],[2,2]]),route('b',[[0,0],[2,2]])],1);
 assert.deepEqual(features.map(f=>f.properties),[{selected:false,route_id:'a'},{selected:false,route_id:'a'},{selected:true,route_id:'b'}]);
 assert.deepEqual(features[1].geometry,{type:'LineString',coordinates:[[1,1],[2,2]]});
 assert.deepEqual(lineFeatures([],0),[]);
});
test('a stop that the route does not reach is told, with how far away the road is',()=>{
 const route=(stops,...legs)=>({requested_locations:stops.map(([lon,lat])=>({lon,lat})),legs:legs.map(coordinates=>({coordinates}))});
 // 0.001 of a degree of latitude is 111 metres; 0.0005 is 56, which the ordinary search also gives.
 assert.deepEqual(roadGaps(route([[77,13.0005],[77.1,13]],[[77,13],[77.1,13]])),[]);
 const gaps=roadGaps(route([[77,13.001],[77.1,13.002],[77.2,13.003]],[[77,13],[77.1,13]],[[77.1,13],[77.2,13]]));
 assert.deepEqual(gaps.map(g=>[g.stop,Math.round(g.metres),g.text]),[[0,111,'Starts at the nearest open road'],[1,222,'Stops at the nearest open road'],[2,334,'Ends at the nearest open road']]);
 assert.deepEqual(gaps[2].line,[[77.2,13.003],[77.2,13]]);
});
test('a press chooses a grey line, unless the selected line lies over it or no route is drawn',()=>{
 const map=(layers,hits)=>({getLayer:id=>layers?{id}:undefined,queryRenderedFeatures:(_,{layers:[id]})=>hits[id]??[]});
 const grey={'directions-others-hit':[{properties:{route_id:'b'}}]};
 assert.equal(otherRouteAt(map(true,grey),{x:1,y:1}),'b');
 assert.equal(otherRouteAt(map(true,{...grey,'directions-selected-casing':[{}]}),{x:1,y:1}),null);
 assert.equal(otherRouteAt(map(true,{}),{x:1,y:1}),null);
 assert.equal(otherRouteAt(map(false,grey),{x:1,y:1}),null);
});
test('a failure about a road adds how to answer it',()=>{
 for(const message of ['One stop is too far from any open road. Move it closer to one.','A private or restricted road blocks this route. Move the start or destination to a public road.'])
  assert.equal(failureHint(message),'Drag its pin to a road nearby.');
 for(const message of ['Directions are busy. Try again in a moment.','Directions took too long. Try again.','No road joins these stops. Try different ones.'])assert.equal(failureHint(message),'');
});
