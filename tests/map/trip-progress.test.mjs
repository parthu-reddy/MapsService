import {test} from 'node:test';
import assert from 'node:assert/strict';
import {bengaluru,drive,offset,route} from './drive.mjs';
const {advance,angleBetween,arrived,awayFrom,remaining,trackOf}=await import('../../apps/web/src/navigate/progress.ts');

const follow=(track,steps,place=null)=>steps.map(({reading})=>place=advance(track,place,reading));
const at=(point,more={})=>({point,accuracy:10,heading:null,speed:null,time:0,...more});
// 1 km north, 1 km east, 500 m south.
const CORNERS=route([[0,0],[0,1000],[1000,1000],[1000,500]],[1,2]),corners=trackOf(CORNERS),[HOME]=corners.points;

test('a drive on the route is followed to its end, turn by turn',()=>{
 const track=trackOf(bengaluru()),places=follow(track,drive(bengaluru())),turns=[...new Set(places.map(p=>p.turn))];
 assert.deepEqual(turns,[1,2,3,4,5,6,7,8]);assert.ok(places.every(p=>!p.left));
 assert.ok(Math.abs(places.at(-1).along-track.length)<1);
});
test('the first position is placed wherever on the route it is, and one far away is off it',()=>{
 const middle=advance(corners,null,at(offset(HOME,500,1010)));
 assert.ok(Math.abs(middle.along-1500)<1);assert.equal(middle.turn,2);assert.equal(middle.left,false);
 const far=advance(corners,null,at(offset(HOME,-300,500)));assert.equal(far.left,true);assert.ok(Math.abs(far.away-300)<1);
 assert.ok(Math.abs(awayFrom(corners,offset(HOME,-300,500))-300)<1);
});
test('one bad position changes nothing, and three over five seconds are off the route',()=>{
 const steps=drive(CORNERS,{to:300}),place=follow(corners,steps).at(-1),aside=(time,east=60)=>at(offset(HOME,east,300),{time:place.time+time});
 const first=advance(corners,place,aside(1000));assert.equal(first.left,false);assert.equal(first.along,place.along);assert.deepEqual(first.point,place.point);
 let next=advance(corners,advance(corners,first,aside(2000)),aside(3000));assert.equal(next.left,false,'three within two seconds');
 next=advance(corners,next,aside(6000));assert.equal(next.left,true);assert.equal(Math.round(next.away),60);assert.deepEqual(next.point,aside(0).point);
 // One good position between them begins the count again.
 const mended=advance(corners,advance(corners,first,aside(2000,0)),aside(8000));assert.equal(mended.left,false);assert.equal(mended.strays,1);
});
test('a car that left the route is back on it after two positions, also far ahead or behind',()=>{
 const off={...advance(corners,null,at(offset(HOME,-300,900))),along:900,turn:1};assert.equal(off.left,true);
 for(const [point,along] of [[offset(HOME,1000,600),2400],[offset(HOME,0,100),100]]){
  const once=advance(corners,off,at(point,{time:1000}));assert.equal(once.left,true);
  const twice=advance(corners,once,at(point,{time:2000}));assert.equal(twice.left,false);assert.ok(Math.abs(twice.along-along)<1);assert.equal(twice.turn,along>2000?3:1);
 }
});
test('the road must point the way the car goes, unless the car is too slow for a direction',()=>{
 const place=follow(corners,drive(CORNERS,{to:500})).at(-1),here=offset(HOME,0,500);
 const against=advance(corners,place,at(here,{heading:180,speed:10,time:place.time+1000}));assert.equal(against.strays,1);
 for(const more of [{heading:180,speed:1},{heading:null,speed:10},{heading:55,speed:10}])assert.equal(advance(corners,place,at(here,{...more,time:place.time+1000})).strays,0);
 assert.equal(angleBetween(350,10),20);assert.equal(angleBetween(10,350),20);assert.equal(angleBetween(0,180),180);
});
test('a road that crosses itself does not jump ahead, with and without a direction',()=>{
 // North, then round a square, back across the first road at 300 m.
 const loop=route([[0,0],[0,400],[150,400],[150,300],[-300,300]],[1,2,3]),track=trackOf(loop);
 for(const strip of [r=>r,r=>({...r,heading:null}),r=>({...r,heading:null,speed:null})]){
  const steps=drive(loop).map(s=>({...s,reading:strip(s.reading)})),places=follow(track,steps);
  places.forEach((p,i)=>assert.ok(Math.abs(p.along-steps[i].along)<25,`${steps[i].along} m was taken for ${p.along} m`));
 }
});
test('a road back beside this one is not taken for a jump ahead, however slow the car',()=>{
 const there=route([[0,0],[0,400],[20,400],[20,0]],[1,2]),track=trackOf(there),place=follow(track,drive(there,{to:200})).at(-1);
 // Nearer to the road back, by an error of the device.
 const next=advance(track,place,at(offset(HOME,12,200),{speed:0,time:place.time+1000}));assert.equal(next.strays,0);assert.ok(Math.abs(next.along-place.along)<5,String(next.along));
});
test('a long gap in the signal is made up for by looking further ahead',()=>{
 const straight=route([[0,0],[0,5000]]),track=trackOf(straight),place=follow(track,drive(straight,{to:200})).at(-1);
 const after=advance(track,place,at(offset(HOME,0,2000),{speed:15,heading:0,time:place.time+60000}));assert.equal(after.left,false);assert.ok(Math.abs(after.along-2000)<1);
 // The same place one second later is no movement of this car.
 assert.equal(advance(track,place,at(offset(HOME,0,2000),{speed:15,heading:0,time:place.time+1000})).strays,1);
});
test('a position that is hardly known moves nothing',()=>{
 const place=follow(corners,drive(CORNERS,{to:300})).at(-1);
 assert.equal(advance(corners,place,at(offset(HOME,500,0),{accuracy:101,time:99000})),place);
 assert.equal(advance(corners,null,at(HOME,{accuracy:101})),null);
});
test('the time left is that of the turns not reached and the share of the present one',()=>{
 assert.deepEqual([0,500,2000,2500].map(along=>Math.round(remaining(corners,along).seconds)),[250,200,50,0]);
 assert.equal(Math.round(remaining(corners,500).metres),2000);
});
test('two turns close together are each shown',()=>{
 const near=route([[0,0],[0,300],[8,300],[8,600]],[1,2]),turns=follow(trackOf(near),drive(near,{speeds:()=>3})).map(p=>p.turn);
 assert.deepEqual([...new Set(turns)],[1,2,3]);
});
test('arrival is near the end, or a stop a little before it after the last turn',()=>{
 const place=along=>advance(corners,null,at(offset(HOME,1000,1000-(along-2000))));
 assert.deepEqual([2430,2465,2475].map(along=>arrived(corners,place(along),false)),[false,false,true]);
 assert.deepEqual([2440,2455].map(along=>arrived(corners,place(along),true)),[false,true]);
 const short=trackOf(route([[0,0],[0,100],[45,100]],[1]));
 assert.equal(arrived(short,advance(short,null,at(offset(HOME,0,90))),true),false,'the last turn is still to come');
});
