import {test} from 'node:test';
import assert from 'node:assert/strict';
import {drive,offset,route} from './drive.mjs';
const {trackOf}=await import('../../apps/web/src/navigate/progress.ts');
const {ANSWER_MS,newTrip,sayNow,spentBy,STILL_MS,step,turnDistance}=await import('../../apps/web/src/navigate/trip.ts');

const ROUTE=route([[0,0],[0,1000],[1000,1000]],[1]),track=trackOf(ROUTE),HOME=track.points[0];
const read=(trip,reading,now=reading.time)=>step(trip,{type:'reading',reading,now});
const run=(trip,steps)=>steps.reduce((t,{reading})=>read(t,reading),trip);
const tick=(trip,now)=>step(trip,{type:'tick',now});
const at=(point,time,more={})=>({point,accuracy:10,heading:null,speed:0,time,...more});

test('a trip waits for a position, follows the route and arrives once',()=>{
 const steps=drive(ROUTE);let trip=newTrip(track,0);assert.equal(trip.phase,'waiting');
 const phases=[];for(const {reading} of steps){trip=read(trip,reading);if(phases.at(-1)!==trip.phase)phases.push(trip.phase);}
 assert.deepEqual(phases,['following','arrived']);assert.equal(trip.ended,'arrived');
});
test('an ended trip stays as it ended, whatever comes',()=>{
 for(const cause of ['end_pressed','arrived','idle','page_closed','refused']){
  const over=step(newTrip(track,0),{type:'end',cause,now:5});assert.equal(over.ended,cause);
  for(const event of [{type:'reading',reading:at(HOME,9)},{type:'tick'},{type:'hidden'},{type:'shown'},{type:'refused'},{type:'stay'},{type:'route',track},{type:'end',cause:'end_pressed'}])assert.equal(step(over,{...event,now:1e9}),over);
 }
});
test('ten seconds without a good position are waiting, and the last place stays until one comes',()=>{
 const trip=run(newTrip(track,0),drive(ROUTE,{to:300})),last=trip.heard;
 assert.equal(tick(trip,last+9999).phase,'following');
 const waiting=tick(trip,last+10000);assert.equal(waiting.phase,'waiting');assert.equal(waiting.place,trip.place);
 // One that is hardly known does not end the wait.
 assert.equal(read(waiting,at(HOME,last+11000,{accuracy:101})),waiting);
 assert.equal(read(waiting,at(offset(HOME,0,400),last+12000)).phase,'following');
});
test('leaving the route is said, and coming back or a new route ends it',()=>{
 let trip=run(newTrip(track,0),drive(ROUTE,{to:300}));const from=trip.heard;
 for(let i=1;i<=6;i++)trip=read(trip,at(offset(HOME,80,300),from+i*1000));
 assert.equal(trip.phase,'off_route');
 const back=[7,8].reduce((t,i)=>read(t,at(offset(HOME,0,350),from+i*1000)),trip);assert.equal(back.phase,'following');
 const other=trackOf(route([[80,300],[80,1300]])),renewed=step(trip,{type:'route',track:other,now:from+9000});
 // The last position is found on the new route at once.
 assert.equal(renewed.phase,'following');assert.equal(renewed.joined,true);assert.equal(renewed.renewed,from+9000);assert.ok(renewed.place.along<1);
 const elsewhere=step(trip,{type:'route',track,now:from+9000});assert.equal(elsewhere.phase,'off_route');assert.equal(elsewhere.joined,false);
 assert.equal(step(newTrip(track,0),{type:'route',track:other,now:9}).phase,'waiting');
});
test('a hidden page pauses, and has ten seconds from its return to find the car',()=>{
 const trip=run(newTrip(track,0),drive(ROUTE,{to:300})),left=trip.heard;
 const back=step(step(trip,{type:'hidden',now:left}),{type:'shown',now:left+300000});assert.equal(back.phase,'paused');
 assert.equal(tick(back,left+305000).phase,'paused');assert.equal(tick(back,left+310000).phase,'waiting');
 assert.equal(read(back,at(offset(HOME,500,1000),left+301000)).phase,'following');
});
test('a car that does not move is asked about, and the trip ends without an answer',()=>{
 let trip=read(newTrip(track,0),at(HOME,0));
 // The position of a still car wanders.
 for(let now=30000;now<STILL_MS;now+=30000)trip=tick(read(trip,at(offset(HOME,now%60000?20:-20,0),now)),now);
 assert.equal(trip.asking,null);trip=tick(trip,STILL_MS);assert.equal(trip.asking,STILL_MS);
 assert.equal(tick(trip,STILL_MS+ANSWER_MS-1).ended,null);assert.equal(tick(trip,STILL_MS+ANSWER_MS).ended,'idle');
 const unheard=tick(newTrip(track,0),STILL_MS);assert.equal(unheard.asking,STILL_MS,'also a trip that never had a position');
 const stay=step(trip,{type:'stay',now:STILL_MS+1});assert.equal(stay.asking,null);assert.equal(tick(stay,STILL_MS+ANSWER_MS).ended,null);
 const moves=read(trip,at(offset(HOME,0,200),STILL_MS+2000));assert.equal(moves.asking,null);assert.equal(tick(moves,STILL_MS+ANSWER_MS).ended,null);
});
test('a stop shortly before the end is an arrival, also where the device tells no speed',()=>{
 const near=run(newTrip(track,0),drive(ROUTE,{to:1953})),place=offset(HOME,953,1000);assert.equal(near.ended,null);
 assert.equal(read(near,at(place,near.heard+1000)).ended,'arrived');
 const silent=[1,2,3,4,5].reduce((t,i)=>read(t,at(place,near.heard+i*1000,{speed:null})),near);assert.equal(silent.ended,'arrived');
});
test('the time in each state is counted',()=>{
 let trip=read(newTrip(track,0),at(HOME,4000));trip=step(trip,{type:'hidden',now:10000});trip=read(trip,at(HOME,30000));
 assert.deepEqual(spentBy(trip,31000),{waiting:4000,following:7000,paused:20000});
});
test('distances are rounded for a glance',()=>{
 assert.deepEqual([0,24,25,74,76,240,474,480,520,949,950,1249,12340].map(turnDistance),['','','50 m','50 m','100 m','250 m','450 m','500 m','500 m','900 m','1.0 km','1.2 km','12.3 km']);
});
test('a turn is read out when it becomes the next one and once near it, and no more',()=>{
 let said=null;const heard=[];
 for(const [turn,m] of [[1,900],[1,600],[1,151],[1,150],[1,90],[1,5],[2,120],[2,60],[2,10]]){const now=sayNow(said,turn,m);if(now!==said)heard.push([turn,m]);said=now;}
 assert.deepEqual(heard,[[1,900],[1,150],[2,120]]);
});
