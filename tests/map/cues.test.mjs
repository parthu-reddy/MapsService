// What a driver hears and when, on the real trip code and made-up drives. The replay (scripts/navigate/replay.mjs) counts the same over many.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {drive,driveWithRoutes,HOME,listen,offset,route,withTexts} from './drive.mjs';
const {trackOf}=await import('../../apps/web/src/navigate/progress.ts');
const {lasts,newCues,nextCue}=await import('../../apps/web/src/navigate/cues.ts');
const {newTrip,step}=await import('../../apps/web/src/navigate/trip.ts');
const {newReroute}=await import('../../apps/web/src/navigate/reroute.ts');
const {COPY}=await import('../../apps/web/src/shell/copy.ts');

const ROUTE=withTexts(route([[0,0],[0,2000],[2000,2000],[2000,2030],[4000,2030]],[1,2,3])),track=trackOf(ROUTE);
async function hear(steps,{on=track,serve,more,...options}={}){const {trips,states}=await driveWithRoutes(on,steps,serve,more);return (await listen(trips,states,steps,options)).map(s=>({...s,left:s.turn===null?null:s.track.turns[s.turn].at-steps[s.step].along}));}
const texts=heard=>heard.map(s=>s.text);

test('each turn is told once ahead with its distance and once near it, and the way after it when the next one is far',async()=>{
 const heard=await hear(drive(ROUTE));
 assert.deepEqual(texts(heard),['Continue for 2.0 kilometres.','In 350 metres, turn right onto Street 1.','Turn right onto Street 1.','Continue for 2 kilometers.','In 350 metres, turn right onto Street 2.',
  // The engine joined these two, 30 m apart, so the second one has no sentence of its own.
  'Turn right onto Street 2. Then Turn right onto Street 3.','Continue for 2 kilometers.','In 350 metres, you will arrive at your destination.',COPY.trip.arrived]);
 for(const s of heard.filter(s=>s.urgent&&s.turn))assert.ok(s.left/10>lasts(s.text)&&s.left<=130,s.text+' '+s.left);
 assert.ok(heard.every(s=>!s.cut));
 // A slow car would have the time to hear the joined one again.
 assert.ok(!(await hear(drive(ROUTE,{speeds:()=>3}))).some(s=>s.turn===3&&!/^Continue/.test(s.text)));
});
test('a slower car hears it nearer, a faster one farther, and never less than the sentence takes',async()=>{
 const near=async speed=>(await hear(drive(ROUTE,{speeds:()=>speed}))).find(s=>s.text==='Turn right onto Street 1.').left,[slow,fast]=[await near(5),await near(22)];
 assert.ok(slow>=30&&slow<=60,String(slow));assert.ok(fast>=22*lasts('Turn right onto Street 1.')&&fast<=220,String(fast));
});
test('too near a turn for its sentence nothing is said about it, not even late',async()=>{
 const heard=await hear(drive(ROUTE,{from:1980,to:2600}));assert.ok(!heard.some(s=>/Street 1/.test(s.text)),texts(heard).join('|'));
 // The short text is used where only the joined one is too long.
 const close=structuredClone(ROUTE);close.legs[0].maneuvers[1].say_now='Turn right onto Street 1. Then, in a quarter of a kilometre or so, keep to the left at the fork and follow the signs to the ring road.';
 const short=await hear(drive(close,{from:1890,to:2600}),{on:trackOf(close)});assert.equal(short.find(s=>s.turn===1)?.text,'Turn right onto Street 1.');
});
test('a turn without texts is silent, and the others are not',async()=>{
 const bare=structuredClone(ROUTE);for(const key of ['say_ahead','say_now','say_after'])delete bare.legs[0].maneuvers[1][key];
 const heard=await hear(drive(bare),{on:trackOf(bare)});assert.ok(!heard.some(s=>/Street 1\b/.test(s.text)));assert.ok(heard.some(s=>/Street 2/.test(s.text)));
});
test('off the route the old sentences end, and the new route is said once with the way to its first turn',async()=>{
 const before=drive(ROUTE,{to:1700}),AWAY=route([[0,1700],[6000,1700]]),steps=[...before,...drive(AWAY,{start:before.at(-1).reading.time+1000}).slice(0,60)];
 const heard=await hear(steps,{serve:({from})=>{const [e,n]=[(from[0]-HOME[0])*108400,(from[1]-HOME[1])*111195];return {ms:800,route:withTexts(route([[e,n],[e+3000,n],[e+3000,n+900]],[1]))};}});
 const at=texts(heard),left=at.indexOf(COPY.trip.sayRenewing);assert.ok(left>0);assert.match(at[left+1],/^New route\. Continue for \d\.\d kilometres\.$/);
 assert.equal(at.filter(t=>t.startsWith('New route.')).length,1);assert.equal(at.filter(t=>t===COPY.trip.sayRenewing).length,1);assert.ok(!heard.slice(left).some(s=>s.track===track&&s.turn!==null));
});
/** One sentence about the first turn under way at 10 m/s, and then `change`. */
function talking(change){
 let trip=newTrip(track,0),cues=newCues(),said=null,now=0;const at=m=>({type:'reading',now,reading:{point:offset(HOME,Math.max(0,m-2000),Math.min(m,2000)),accuracy:5,heading:m>2000?90:0,speed:10,time:now}});
 const tell=(event,speaking)=>{trip=step(trip,{...event,now});const next=nextCue(cues,trip,newReroute(),now,{speaking,muted:false});cues=next.cues;return next;};
 for(let m=1800;!said?.urgent;m+=10,now+=1000){const next=tell(at(m),false);said=next.say;}
 return change({tell,at,now:()=>now,wait:ms=>{now+=ms;}});
}
test('a sentence under way ends with its turn, its route, its phase and the trip',()=>{
 assert.equal(talking(t=>t.tell(t.at(1930),true)).hush,false);
 assert.equal(talking(t=>{for(let m=1800+t.now()/100;;m+=10,t.wait(1000)){const next=t.tell(t.at(m),true);if(next.hush||m>2030)return {...next,m};}}).hush,true,'the turn is made');
 assert.equal(talking(t=>t.tell({type:'route',track:trackOf(route([[0,0],[0,6000],[900,6000]],[1]))},true)).hush,true,'a new route');
 assert.equal(talking(t=>t.tell({type:'hidden'},true)).hush,true,'a hidden page');
 assert.equal(talking(t=>t.tell({type:'end',cause:'end_pressed'},true)).say,null);
 assert.deepEqual((({say,hush})=>[say.text,hush])(talking(t=>t.tell({type:'refused'},true))),[COPY.trip.refused,true]);
});
test('after a gap nothing about a turn is said until the positions have been good for a while',async()=>{
 const steps=drive(ROUTE),dark=steps.map(s=>s.along>=1200&&s.along<=1700?{...s,silent:true}:s),heard=await hear(dark),again=heard.find(s=>s.step>=steps.findIndex(s=>s.along>1700)&&s.turn!==null);
 assert.ok(again.at-steps.find(s=>s.along>1700).reading.time>=8000,JSON.stringify(again));
 assert.equal(heard.filter(s=>s.text===COPY.trip.lost).length,1);assert.equal(heard.find(s=>s.text===COPY.trip.lost).at-steps.findLast(s=>s.along<1200).reading.time,20000);
});
test('with positions that jump or are poor the voice keeps quiet about turns, and says why once',async()=>{
 const steps=drive(ROUTE,{to:1990}),poor=steps.map(s=>({...s,reading:{...s.reading,accuracy:36}})),jumping=steps.map((s,i)=>({...s,reading:{...s.reading,point:offset(s.reading.point,0,i%2?28:-28)}}));
 for(const bad of [poor,jumping])assert.deepEqual(texts(await hear(bad)),[COPY.trip.lost]);
});
test('muted there is nothing, and with the voice back only what is still ahead',async()=>{
 const steps=drive(ROUTE);assert.deepEqual(await hear(steps,{muted:()=>true}),[]);
 const back=steps.findIndex(s=>s.along>1900),heard=await hear(steps,{muted:i=>i<back});
 assert.equal(heard[0].text,'Turn right onto Street 1.');assert.ok(heard.every(s=>s.left===null||s.left>0));
 const early=await hear(steps,{muted:i=>i<steps.findIndex(s=>s.along>1850)});assert.equal(early[0].text,'In 150 metres, turn right onto Street 1.');
 // Muted in the middle of a sentence it ends at once.
 const all=await hear(steps),mid=all.find(s=>s.urgent),cut=await hear(steps,{muted:i=>i>mid.step});assert.equal(cut.at(-1).cut,true);assert.equal(cut.at(-1).end-cut.at(-1).at,1000);
});
