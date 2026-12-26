// When the page asks for a new route by itself, on the real trip code and made-up drives. The replay (scripts/navigate/replay.mjs) counts the same over many.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {drive,driveWithRoutes,HOME,offset,route} from './drive.mjs';
const {trackOf}=await import('../../apps/web/src/navigate/progress.ts');
const {REROUTE}=await import('../../apps/web/src/navigate/reroute.ts');

const ROUTE=route([[0,0],[0,1000],[1000,1000]],[1]),track=trackOf(ROUTE);
/** Drives north for 300 m, then straight away east, `seconds` long. */
const AWAY=route([[0,300],[6000,300]]);
function leaving(seconds,change=x=>x){
 const before=drive(ROUTE,{to:300}),after=drive(AWAY,{start:before.at(-1).reading.time+1000}).slice(0,seconds);
 return [...before,...after].map((s,i)=>({...s,reading:change({...s.reading},i-before.length)}));
}
const from=31;// The first step off the route.
const onward=request=>{const [east,north]=[(request.from[0]-HOME[0])*108400,(request.from[1]-HOME[1])*111195];return {ms:800,route:route([[east,north],[east+3000,north]])};};
const times=requests=>requests.map(r=>Math.round((r.at-from*1000)/1000));

test('a car that left the route asks once, with its place and direction, and takes the answer',async()=>{
 const {requests,trips}=await driveWithRoutes(track,leaving(60),onward);
 assert.equal(requests.length,1);assert.equal(requests[0].became,'taken');assert.equal(requests[0].heading,90);assert.ok(times(requests)[0]<=15,String(times(requests)));
 // The old route stays until the new one is there, and the car is on the new one at once.
 const taken=trips.findIndex(t=>t.track!==track);assert.equal(trips[taken-1].phase,'off_route');assert.equal(trips[taken-1].track,track);assert.equal(trips[taken].phase,'following');assert.equal(trips[taken].renewed!==null,true);
 assert.equal(trips.at(-1).phase,'following');
});
test('it waits four seconds after leaving, and a car that is back by then asks nothing',async()=>{
 const {requests,trips}=await driveWithRoutes(track,leaving(40),onward),left=trips.findIndex(t=>t.phase==='off_route');
 assert.equal(requests[0].at/1000-left,REROUTE.sure/1000);
 const back=[...leaving(left-from+2),...drive(ROUTE,{from:320,to:900,start:(left+2)*1000})];
 const again=await driveWithRoutes(track,back,onward);assert.ok(again.trips.some(t=>t.phase==='off_route'));assert.equal(again.requests.length,0);assert.equal(again.trip.phase,'following');
});
test('nothing is asked while standing, with a poor or old position, on a hidden page, or without a connection',async()=>{
 const still=await driveWithRoutes(track,leaving(90,(r,i)=>i>11?{...r,point:offset(HOME,130,300),speed:0,heading:null}:i>=0?{...r,speed:Math.min(r.speed,1.9)}:r),onward);
 assert.equal(still.trip.phase,'off_route');assert.equal(still.requests.length,0);
 for(const accuracy of [51,90]){const poor=await driveWithRoutes(track,leaving(60,(r,i)=>i>=0?{...r,accuracy}:r),onward);assert.equal(poor.trip.phase,'off_route');assert.equal(poor.requests.length,0,'accuracy '+accuracy);}
 const hidden=await driveWithRoutes(track,leaving(60),onward,i=>({hidden:i>=from+8}));assert.equal(hidden.trip.phase,'paused');assert.equal(hidden.requests.length,0);
 const lost=await driveWithRoutes(track,leaving(60),onward,i=>({online:i<from}));assert.equal(lost.trip.phase,'off_route');assert.equal(lost.requests.length,0);
 // Back online it asks, and from where the car is then.
 const found=await driveWithRoutes(track,leaving(60),onward,i=>({online:i<from||i>=from+40}));assert.deepEqual(times(found.requests),[40]);assert.equal(found.requests[0].became,'taken');
});
test('a device without a speed has to have moved, and sends no direction',async()=>{
 const {requests}=await driveWithRoutes(track,leaving(60,r=>({...r,speed:null})),onward);assert.equal(requests.length,1);assert.equal(requests[0].heading,null);
 const jitter=await driveWithRoutes(track,leaving(120,(r,i)=>i>=9?{...r,speed:null,point:offset(HOME,150+(i%2)*25,300)}:{...r,speed:null}),onward);
 assert.equal(jitter.trip.phase,'off_route');assert.equal(jitter.requests.length,0);
});
test('a slow car sends its place without a direction, and the direction is whole degrees under 360',async()=>{
 const slow=await driveWithRoutes(track,leaving(90,(r,i)=>i>=0?{...r,speed:2.5}:r),onward);assert.equal(slow.requests[0].heading,null);
 const north=await driveWithRoutes(track,leaving(60,(r,i)=>i>=0?{...r,heading:359.7}:r),()=>({ms:800,code:'ROUTING_BUSY'}));assert.equal(north.requests[0].heading,0);
});
test('a service that is always busy is asked three times, 15 and 30 s apart, and then only after a press',async()=>{
 const busy=()=>({ms:1000,code:'ROUTING_BUSY'}),long=await driveWithRoutes(track,leaving(400),busy),at=times(long.requests);
 assert.equal(at.length,3);assert.deepEqual([at[1]-at[0],at[2]-at[1]],[15,30]);assert.equal(long.state.state,'stopped');
 const press=from+at[2]+100,pressed=await driveWithRoutes(track,leaving(400),busy,i=>({press:i===press||i===press+3}));
 assert.deepEqual(times(pressed.requests).slice(3),[press-from,press-from+15].slice(0,pressed.requests.length-3));assert.equal(pressed.requests.length,5);
 // A press works in a car that stands.
 const stood=await driveWithRoutes(track,leaving(400,(r,i)=>i>at[2]+20?{...r,speed:0}:r),busy,i=>({press:i===press}));assert.equal(stood.requests.length,4);
});
test('the time that the service wants to be left alone is kept, also after a press',async()=>{
 const long=await driveWithRoutes(track,leaving(200),(_,n)=>n===1?{ms:500,code:'RELEASE_UNAVAILABLE',after:70}:{ms:500,code:'ROUTING_BUSY',after:100},i=>({press:i===from+125})),at=times(long.requests);
 assert.equal(at[1]-at[0],70);assert.ok(at.length<3||at[2]-at[1]>=100,String(at));
});
test('a refusal that the direction may have caused is asked again without it',async()=>{
 const {requests}=await driveWithRoutes(track,leaving(90),(request,n)=>n===1?{ms:500,code:'NO_ROUTE'}:onward(request));
 assert.deepEqual(requests.map(r=>[r.heading,r.became]),[[90,'NO_ROUTE'],[null,'taken']]);assert.equal(requests[1].at-requests[0].at,15000);
});
test('after a new map version nothing more is asked, press or not',async()=>{
 for(const code of ['RELEASE_RELOAD_REQUIRED','RELEASE_MISMATCH']){
  const {requests,state}=await driveWithRoutes(track,leaving(200),()=>({ms:500,code}),i=>({press:i===from+100}));assert.equal(requests.length,1);assert.equal(state.reload,true);
 }
});
test('an answer for a place that the car has left is dropped, and the next request keeps its time',async()=>{
 const {requests}=await driveWithRoutes(track,leaving(90),(request,n)=>({...onward(request),...(n===1?{ms:9000,route:route([[0,300],[0,-3000]])}:{})}));
 assert.deepEqual(requests.map(r=>r.became),['too late','taken']);assert.equal(requests[1].at-requests[0].at,15000);
});
test('back on the old route before the answer, the request is taken back and the route stays',async()=>{
 const steps=leaving(12),start=steps.at(-1).reading.time+1000,back=[...steps,...drive(ROUTE,{from:400,to:900,start})];
 const {requests,trip}=await driveWithRoutes(track,back,request=>({...onward(request),ms:7000}));
 assert.deepEqual(requests.map(r=>r.became),['taken back']);assert.equal(trip.track,track);assert.equal(trip.phase,'following');
});
test('a hidden page and a lost connection take the request back, and it is not sent later by itself',async()=>{
 for(const more of [i=>({hidden:i>=from+13}),i=>({online:i<from+13})]){
  const {requests,trip}=await driveWithRoutes(track,leaving(60),request=>({...onward(request),ms:5000}),more);assert.deepEqual(requests.map(r=>r.became),['taken back']);assert.equal(trip.track,track);
 }
});
test('a driver who ignores every new route is never asked for twice within 15 s',async()=>{
 const {requests}=await driveWithRoutes(track,leaving(550),request=>{const [e,n]=[(request.from[0]-HOME[0])*108400,(request.from[1]-HOME[1])*111195];return {ms:800,route:route([[e,n],[e,n+3000]])};});
 assert.ok(requests.length>5);for(let i=1;i<requests.length;i++)assert.ok(requests[i].at-requests[i-1].at>=15000);
});
test('a trip that begins beside its route asks only when it goes farther away',async()=>{
 const beside=route([[80,0],[80,900]]),near=await driveWithRoutes(track,drive(beside),onward);assert.equal(near.trips.some(t=>t.joined),false);assert.equal(near.requests.length,0);
 const gone=await driveWithRoutes(track,drive(route([[80,0],[900,0]])),onward);assert.equal(gone.requests.length,1);
});
