#!/usr/bin/env node
// Replays made-up drives through the page's own route progress and trip states, and exits 1 when a promise of the plan is broken.
//   node scripts/navigate/replay.mjs [--drives 200] [--json FILE] [--part route|reroute|voice]
// The promises: docs/implementation-plan/LiveNavigation, Phase1_StartAndFollow/validation.md (V1) and Phase2_OffRouteAndNewRoute/validation.md
// (V2, with a made-up service) and Phase3_Voice/validation.md (V2, with a made-up voice of 14 letters a second). Nothing here is a real person's trip.
import {writeFileSync} from 'node:fs';
import {parseArgs} from 'node:util';
import {bengaluru,drive,driveWithRoutes,listen,offset,random,route,spokenRoute,withTexts} from '../../tests/map/drive.mjs';
const {LIMITS,pointAt,remaining,trackOf}=await import('../../apps/web/src/navigate/progress.ts');
const {newTrip,step}=await import('../../apps/web/src/navigate/trip.ts');
const {REROUTE}=await import('../../apps/web/src/navigate/reroute.ts');

const {values}=parseArgs({options:{drives:{type:'string',default:'200'},json:{type:'string'},part:{type:'string'}}}),DRIVES=Number(values.drives),part=name=>!values.part||values.part===name;
const straight=(east,to,every=200)=>Array.from({length:Math.floor(to/every)+1},(_,i)=>[east,i*every]);
const ROUTES={
 bengaluru:bengaluru(),
 loop:route([[0,0],[0,500],[200,500],[200,300],[-500,300]],[1,2,3]),
 crossing:route([[0,0],[0,900],[400,900],[400,450],[-400,450]],[1,2,3]),
 hairpin:route([[0,0],[0,600],[20,620],[40,600],[40,0]],[1]),
 parallel:route([[0,0],[0,700],[15,700],[15,0]],[1,2]),
};
const TRACKS=Object.fromEntries(Object.entries(ROUTES).map(([name,r])=>[name,trackOf(r)]));
/** Speeds of a town: slow at a turn, two stops at lights, and the car then stands where the route ends. */
function town(track,seed){
 const {next}=random(seed+9000),cruise=8+next()*6;
 return {speeds:along=>{const near=Math.min(...track.turns.slice(1).map(t=>Math.abs(t.at-along)));return near<30?5:cruise;},stops:[...[0,1].map(()=>({at:next()*(track.length-200),seconds:5+Math.floor(next()*40)})),{at:track.length,seconds:15}]};
}
function replay(track,steps){
 let trip=newTrip(track,steps[0].reading.time);
 return steps.map(({reading})=>{trip=step(step(trip,{type:'tick',now:reading.time}),{type:'reading',reading,now:reading.time});return trip;});
}
const TURN_ROOM=30;
/** The turn shown is right when it is the next one, or when the car is so near a turn that either side of it is right. */
const rightTurn=(track,trip,along)=>{const ahead=track.turns.findIndex((t,i)=>i>0&&t.at>along),shown=trip.place.turn,next=ahead<0?track.turns.length-1:ahead;return shown===next||Math.abs(track.turns[Math.min(shown,next)].at-along)<=TURN_ROOM;};
const results=[];
const promise=(name,ok,seen)=>{results.push({name,ok,...seen});console.log((ok?'ok   ':'FAIL ')+name+'  '+JSON.stringify(seen));};

if(part('route')){
for(const [name,track] of Object.entries(TRACKS))for(const noise of [10,25]){
 let wrongly=0,positions=0,right=0,back=0,grew=0,arrivals=0,early=0;
 for(let seed=1;seed<=DRIVES;seed++){
  const steps=drive(ROUTES[name],{seed,noise,...town(track,seed)}),trips=replay(track,steps);
  if(trips.some(t=>t.phase==='off_route'))wrongly++;
  let peak=0,before=null;
  trips.forEach((trip,i)=>{
   if(trip.ended){if(!trips[i-1]?.ended){arrivals++;early=Math.max(early,track.length-steps[i].along);}return;}
   positions++;if(rightTurn(track,trip,steps[i].along))right++;
   if(trip.phase!=='following'){before=null;return;}
   back=Math.max(back,peak-trip.place.along);peak=Math.max(peak,trip.place.along);
   const left=remaining(track,trip.place.along).seconds;if(before!==null&&steps[i].reading.speed>2)grew=Math.max(grew,left-before);before=left;
  });
 }
 const seen={drives:DRIVES,wrongly,right:+(right/positions).toFixed(4),back_m:Math.round(back),time_grew_s:+grew.toFixed(1),arrivals,early_m:Math.round(early)};
 if(name==='parallel'||name==='hairpin'&&noise===25)console.log('told '+name+', '+noise+' m noise  '+JSON.stringify(seen));
 else promise(`${name}, ${noise} m noise`,(noise===10?wrongly===0&&seen.right>=.99:wrongly<=DRIVES/200)&&(noise===25||back<=50)&&grew<=5&&arrivals===DRIVES&&early<=80,seen);
}
/** Drives a while on the route, then somewhere else. Gives the seconds from the moment `lost` says, until the page says so. */
function untilSaid(track,steps,lost){
 const from=steps.findIndex(lost),trips=replay(track,steps),said=trips.findIndex((t,i)=>i>=from&&t.phase==='off_route');
 return from<0||said<0?Infinity:(steps[said].reading.time-steps[from].reading.time)/1000;
}
{
 const slow=[];
 for(const [name,track] of Object.entries(TRACKS))for(let seed=1;seed<=DRIVES;seed++){
  // On at a turn instead of taking it, 700 m along the old bearing. A turn just before the end is left out: the car has then arrived.
  const {next}=random(seed),turns=track.turns.slice(1,-1).filter(t=>track.length-t.at>100),turn=turns[Math.floor(next()*turns.length)],{bearing}=pointAt(track,Math.max(0,turn.at-1)),[at]=[pointAt(track,turn.at).point];
  const way=[Math.sin(bearing*Math.PI/180),Math.cos(bearing*Math.PI/180)],wrong=route([[0,0],[way[0]*700,way[1]*700]]);
  const shift=wrong.legs[0].coordinates[0];wrong.legs[0].coordinates=wrong.legs[0].coordinates.map(([lon,lat])=>[lon-shift[0]+at[0],lat-shift[1]+at[1]]);
  const before=drive(ROUTES[name],{seed,noise:10,from:Math.max(0,turn.at-300),to:turn.at}),after=drive(wrong,{seed:seed+1,noise:10,start:before.at(-1).reading.time+1000});
  const steps=[...before,...after],distance=s=>awayOf(track,s.truth),lost=steps.findIndex((s,i)=>i>=before.length&&distance(s)>=60);
  if(lost<0)continue;
  const s=untilSaid(track,steps,(_,i)=>i===lost);slow.push(s);
 }
 promise('a wrong turn is found within 10 s of being 60 m away',slow.length>=DRIVES&&Math.max(...slow)<=10,{drives:slow.length,slowest_s:Math.max(...slow)});
}
{
 const slow=[];
 for(let seed=1;seed<=DRIVES;seed++){
  const to=500+Math.floor(random(seed).next()*1500),before=drive(ROUTES.bengaluru,{seed,noise:10,from:to-300,to}),after=drive(ROUTES.bengaluru,{seed:seed+1,noise:10,to,from:to-400,backwards:true,start:before.at(-1).reading.time+1000});
  slow.push(untilSaid(TRACKS.bengaluru,[...before,...after],(_,i)=>i===before.length));
 }
 promise('turning round and driving back is found within 10 s',Math.max(...slow)<=10,{drives:DRIVES,slowest_s:Math.max(...slow)});
}
{
 let waited=0,late=0;const track=TRACKS.bengaluru;
 for(let seed=1;seed<=DRIVES;seed++){
  const from=200+Math.floor(random(seed).next()*1200),before=drive(ROUTES.bengaluru,{seed,noise:10,to:from}),end=before.at(-1).reading.time;
  let trip=replay(track,before).at(-1);
  trip=step(trip,{type:'tick',now:end+9000});const early=trip.phase;trip=step(trip,{type:'tick',now:end+10000});if(early==='following'&&trip.phase==='waiting')waited++;
  const after=drive(ROUTES.bengaluru,{seed:seed+1,noise:10,from:from+800,start:end+60000}).slice(0,3);
  if(!after.some(s=>{trip=step(trip,{type:'reading',reading:s.reading,now:s.reading.time});return trip.phase==='following'&&rightTurn(track,trip,s.along);}))late++;
 }
 promise('60 s without a position: said after 10 s, and the right turn within 3 positions',waited===DRIVES&&late===0,{drives:DRIVES,waited,late});
}
{
 const long=route(Array.from({length:32000},(_,i)=>[Math.sin(i/300)*400,i*8]),[8000,16000,24000]),track=trackOf(long),times=[];
 let trip=newTrip(track,0);
 const {normal}=random(7);
 // The dearest case: off the route, so that all of it is looked at.
 for(let i=0;i<1000;i++){const on=pointAt(track,i*200).point,point=offset(on,3000+normal()*5,0),t=performance.now();trip=step(trip,{type:'reading',reading:{point,accuracy:10,heading:null,speed:null,time:i*4000},now:i*4000});times.push(performance.now()-t);}
 times.sort((a,b)=>a-b);const p95=times[949];
 promise('one position on 32,000 points costs under 2 ms (p95)',p95<2,{p95_ms:+p95.toFixed(2),most_ms:+times.at(-1).toFixed(2)});
}
}
// New routes by themselves. "asked" are drives in which the page would ask without a reason; "said" are those with a false "off the route", which is
// when it would have asked if it did not wait to be sure.
const busy=()=>({ms:800,code:'ROUTING_BUSY'}),said=trips=>trips.some(t=>t.phase==='off_route'&&t.joined);
/** Metres east and north of a place, as in the shapes of drive.mjs. */
const flat=([lon,lat])=>[(lon-77.6)*111195*Math.cos(12.975*Math.PI/180),(lat-12.975)*111195];
async function falsely(name,steps,ok){
 let asked=0,off=0,requests=0;
 for(let seed=1;seed<=DRIVES;seed++){const {track,drive}=steps(seed),seen=await driveWithRoutes(track,drive,busy);requests+=seen.requests.length;if(seen.requests.length)asked++;if(said(seen.trips))off++;}
 const seen={drives:DRIVES,said:off,asked,requests};
 if(ok===null)console.log('told no reason: '+name+'  '+JSON.stringify(seen));else promise('no reason: '+name,asked<=ok,seen);if(ok===null)results.push({name:'told no reason: '+name,ok:true,...seen});
}
if(part('reroute')){
// At most one drive in 200 asks for nothing's sake where the position is good to 25 m.
for(const [name,track] of Object.entries(TRACKS))for(const noise of [10,25,40,60])await falsely(name+', '+noise+' m noise',seed=>({track,drive:drive(ROUTES[name],{seed,noise,...town(track,seed)})}),noise<=25?DRIVES/200:null);
const straightRoad=route([[0,0],[0,1500],[1500,1500]],[1]);
/** A tunnel of 400 to 900 m: no position in it, and 15 s of poor ones behind it. */
const tunnel=(told,wander)=>seed=>{
 const track=trackOf(straightRoad),{next}=random(seed),from=300+next()*300,to=from+400+next()*500,steps=drive(straightRoad,{seed,noise:10,speeds:()=>14}),bad=drive(straightRoad,{seed:seed+7,noise:wander,speeds:()=>14}),out=steps.findIndex(s=>s.along>to);
 return {track,drive:steps.map((s,i)=>i>=out&&i<out+15?{...s,reading:{...bad[i].reading,accuracy:told}}:s).filter(s=>s.along<from||s.along>to)};
};
await falsely('behind a tunnel, 60 m off and says so',tunnel(60,60),DRIVES/200);
await falsely('behind a tunnel, 60 m off and says 15 m',tunnel(15,60),null);
/** Twenty minutes beside the road, standing, while the position wanders. */
const standing=noise=>seed=>{const track=TRACKS.bengaluru;return {track,drive:drive(ROUTES.bengaluru,{seed,noise,from:400,to:900,stops:[{at:700,seconds:840}]})};};
for(const noise of [25,40])await falsely('standing for 14 minutes, '+noise+' m noise',standing(noise),noise===25?DRIVES/200:null);
{
 /** Off at a turn instead of taking it, and on along the old bearing. A new route goes the way of the car and then to the old end. */
 const once=[],late=[];let other=0;
 for(let seed=1;seed<=DRIVES;seed++){
  const track=TRACKS.bengaluru,turn=track.turns[1+Math.floor(random(seed).next()*3)],at=flat(pointAt(track,turn.at).point),{bearing}=pointAt(track,Math.max(0,turn.at-1)),way=[Math.sin(bearing*Math.PI/180),Math.cos(bearing*Math.PI/180)],to=m=>[at[0]+way[0]*m,at[1]+way[1]*m];
  const before=drive(ROUTES.bengaluru,{seed,noise:10,from:Math.max(0,turn.at-300),to:turn.at}),after=drive(route([at,to(2500)]),{seed:seed+1,noise:10,start:before.at(-1).reading.time+1000});
  const {requests,trip}=await driveWithRoutes(track,[...before,...after],({from})=>{const f=flat(from);return {ms:1500,route:route([f,[f[0]+way[0]*4000,f[1]+way[1]*4000]])};});
  once.push(requests.length);const lost=[...before,...after].findIndex((s,i)=>i>=before.length&&awayOf(track,s.truth)>=60);if(requests.length&&lost>=0)late.push((requests[0].at-[...before,...after][lost].reading.time)/1000);if(trip.phase!=='following')other++;
 }
 promise('one wrong turn is one request, within 15 s of being 60 m away',once.every(n=>n===1)&&other===0&&Math.max(...late)<=15,{drives:DRIVES,most:Math.max(...once),least:Math.min(...once),slowest_s:Math.max(...late)});
}
{
 /** Ten minutes of streets that the page did not choose. `heeds` is a service whose route goes on the way of the car; the other one always wants to turn round. */
 for(const heeds of [true,false]){
  const counts=[];let least=Infinity,drops=0;
  for(let seed=1;seed<=DRIVES;seed++){
   const {next}=random(seed+500),shape=[[0,0],[0,300]];let bearing=0;
   for(let i=0;i<40;i++){bearing=(bearing+(next()<.5?90:270))%360;const long=150+next()*250,[x,y]=shape.at(-1);shape.push([x+Math.sin(bearing*Math.PI/180)*long,y+Math.cos(bearing*Math.PI/180)*long]);}
   const steps=drive(route(shape),{seed,noise:10}).slice(0,600),{requests}=await driveWithRoutes(TRACKS.loop,steps,({from,heading})=>{const f=flat(from),b=((heading??0)+(heeds?0:180))*Math.PI/180;return {ms:1200,route:route([f,[f[0]+Math.sin(b)*3000,f[1]+Math.cos(b)*3000]])};});
   counts.push(requests.length);requests.forEach((r,i)=>{if(i)least=Math.min(least,r.at-requests[i-1].at);if(r.became==='too late')drops++;});
  }
  counts.sort((a,b)=>a-b);
  promise('ten minutes of never following the route, '+(heeds?'a route onward':'a route that turns round')+': never two requests in 15 s',least>=REROUTE.every&&counts.at(-1)<=40,{drives:DRIVES,median:counts[counts.length>>1],most:counts.at(-1),least_s:least/1000,dropped:drops});
 }
}
{
 const counts=[];
 for(let seed=1;seed<=DRIVES;seed++){const before=drive(ROUTES.loop,{seed,noise:10,to:400}),after=drive(route([[0,400],[-9000,400]]),{seed,noise:10,start:before.at(-1).reading.time+1000}).slice(0,600);counts.push((await driveWithRoutes(TRACKS.loop,[...before,...after],busy)).requests.length);}
 promise('a service that is always busy is asked three times in ten minutes',counts.every(n=>n===3),{drives:DRIVES,most:Math.max(...counts),least:Math.min(...counts)});
}
}
// The voice. The truth is known here, so a sentence is wrong when its turn is already behind the car, or when it tells a distance or a nearness that is far from true.
/** Metres that a sentence tells: "In 300 metres", or a turn that is made now. */
const told=text=>{const far=/(?:In|Continue for) ([\d.]+) (kilo)?metres/.exec(text);return far?Number(far[1])*(far[2]?1000:1):null;};
/** How every sentence about a turn compares with the truth. Null is a sentence without a turn. `track` is the route driven. */
function judge(sentence,steps){
 const {turn,track,text,urgent,step,end,cut}=sentence;if(turn===null||/meters|^New route\.$/.test(text))return null;
 const until=steps.findIndex(s=>s.reading.time>=end),left=track.turns[turn].at-steps[step].along,after=track.turns[turn].at-steps[until<0?steps.length-1:until].along,far=told(text),speed=steps[step].reading.speed??0;
 return {left,behind:left<=0,late:urgent&&!cut&&after<-10,wrong:left<=0||(far===null?left>Math.max(150,speed*16):Math.abs(far-left)>Math.max(75,far*.25)),overrun:-after};
}
async function voice(name,make,{ok,letters}={}){
 const seen={drives:DRIVES,sentences:0,wrong:0,wrong_drives:0,late:0,twice:0,cut:0,turns:0,told:0,most_overrun_m:0};
 for(let seed=1;seed<=DRIVES;seed++){
  const {track,drive}=make(seed),{trips,states}=await driveWithRoutes(track,drive,busy),heard=await listen(trips,states,drive,{letters}),before=new Set;let bad=false;
  for(const sentence of heard){
   seen.sentences++;if(sentence.cut)seen.cut++;const j=judge(sentence,drive);if(!j)continue;
   const key=/^(New route\. )?Continue/.test(sentence.text)?'onward '+sentence.track.turns.length:sentence.turn+(sentence.urgent?' now':' ahead');if(before.has(key))seen.twice++;before.add(key);
   if(j.wrong){seen.wrong++;bad=true;}if(j.late)seen.late++;if(sentence.urgent)seen.most_overrun_m=Math.max(seen.most_overrun_m,Math.round(j.overrun));
  }
  if(bad)seen.wrong_drives++;
  // Turns in the first 100 m come before the page is sure where the car is. Any other turn is told in time by a sentence of its own near it, or by the one before it that joins both.
  track.turns.slice(1,-1).forEach((turn,k)=>{const i=k+1;if(!drive.some(s=>s.along>turn.at)||turn.at<drive[0].along+100)return;seen.turns++;
   if(heard.some(s=>s.turn===i&&!/^Continue/.test(s.text)||s.turn===i-1&&s.urgent&&/ Then/.test(s.text)))seen.told++;});
 }
 seen.told_share=+(seen.told/seen.turns).toFixed(4);
 if(ok)promise('voice: '+name,ok(seen),seen);else{console.log('told voice: '+name+'  '+JSON.stringify(seen));results.push({name:'told voice: '+name,ok:true,...seen});}
}
const SPOKEN=spokenRoute(),SPOKEN_TRACK=trackOf(SPOKEN),KMH=[20,40,80];
/** Turns 40 m, 150 m and 3 km apart. */
const APART=withTexts(route([[0,0],[0,600],[40,600],[40,750],[190,750],[190,3750],[1200,3750]],[1,2,3,4,5])),APART_TRACK=trackOf(APART);
const good=s=>s.wrong===0&&s.late===0&&s.twice===0;
if(part('voice')){
for(const kmh of KMH)for(const noise of [10,25])await voice(`turns 40 m, 150 m and 3 km apart, ${kmh} km/h, ${noise} m noise`,seed=>({track:APART_TRACK,drive:drive(APART,{seed,noise,speeds:()=>kmh/3.6})}),{ok:noise===10?s=>good(s)&&s.told_share>=.99:undefined});
for(const noise of [10,25,40,60])await voice(`a real route of the engine in town, ${noise} m noise`,seed=>({track:SPOKEN_TRACK,drive:drive(SPOKEN,{seed,noise,...town(SPOKEN_TRACK,seed)})}),{ok:noise===10?s=>s.wrong<=DRIVES/200&&s.late===0&&s.twice===0&&s.told_share>=.99:undefined});
await voice('the same with a slow voice, 10 letters a second',seed=>({track:SPOKEN_TRACK,drive:drive(SPOKEN,{seed,noise:10,...town(SPOKEN_TRACK,seed)})}),{letters:10});
/** A tunnel whose end is 80 to 480 m before a turn, with `poor` seconds of positions behind it that are `wander` off and say `told`. */
const LONG=withTexts(route([[0,0],[0,1500],[1500,1500],[1500,3000]],[1,2])),LONG_TRACK=trackOf(LONG);
const spokenTunnel=(told,wander,poor=15)=>seed=>{
 const {next}=random(seed),to=1500-80-next()*400,from=to-400-next()*500,steps=drive(LONG,{seed,noise:10,speeds:()=>14}),bad=drive(LONG,{seed:seed+7,noise:wander,speeds:()=>14}),out=steps.findIndex(s=>s.along>to);
 return {track:LONG_TRACK,drive:steps.map((s,i)=>s.along>=from&&s.along<=to?{...s,silent:true}:i>=out&&i<out+poor?{...s,reading:{...bad[i].reading,accuracy:told}}:s)};
};
{
 // Straight on at a turn, and a new route that goes the way of the car.
 let astray=0,wrongly=0,once=0,order=0;const BENGALURU=withTexts(bengaluru()),track=trackOf(BENGALURU);
 for(let seed=1;seed<=DRIVES;seed++){
  const turn=track.turns[1+Math.floor(random(seed).next()*3)],at=flat(pointAt(track,turn.at).point),{bearing}=pointAt(track,Math.max(0,turn.at-1)),way=[Math.sin(bearing*Math.PI/180),Math.cos(bearing*Math.PI/180)],to=m=>[at[0]+way[0]*m,at[1]+way[1]*m];
  const before=drive(BENGALURU,{seed,noise:10,from:Math.max(0,turn.at-300),to:turn.at}),steps=[...before,...drive(route([at,to(2500)]),{seed:seed+1,noise:10,start:before.at(-1).reading.time+1000})];
  const {trips,states}=await driveWithRoutes(track,steps,({from})=>{const f=flat(from);return {ms:1500,route:withTexts(route([f,[f[0]+way[0]*4000,f[1]+way[1]*4000]]))};}),heard=await listen(trips,states,steps);
  const off=heard.filter(s=>s.step>=before.length&&s.track===track&&s.turn!==null&&awayOf(track,steps[s.step].truth)>=40);astray+=off.length;if(off.length)wrongly++;
  const kinds=heard.map(s=>s.text.startsWith('You left')?'left':s.text.startsWith('New route.')?'new':null).filter(Boolean).join();if(kinds==='left,new')once++;else order++;
 }
 promise('voice: off the route nothing is said about the old one, then "You left the route" and "New route" once each',astray===0&&once===DRIVES,{drives:DRIVES,astray,wrongly,once,other:order});
}
await voice('behind a tunnel, good positions',spokenTunnel(10,10),{ok:good});
await voice('behind a tunnel, 60 m off and says so',spokenTunnel(60,60),{ok:good});
await voice('behind a tunnel, 60 m off and says 15 m',spokenTunnel(15,60));
}
if(values.json)writeFileSync(values.json,JSON.stringify({limits:LIMITS,reroute:REROUTE,results},null,1)+'\n');
process.exit(results.every(r=>r.ok)?0:1);
function awayOf(track,point){
 let best=Infinity;const cos=Math.cos(point[1]*Math.PI/180),k=111195;
 for(let i=0;i<track.points.length-1;i++){
  const ax=(track.points[i][0]-point[0])*cos*k,ay=(track.points[i][1]-point[1])*k,bx=(track.points[i+1][0]-point[0])*cos*k-ax,by=(track.points[i+1][1]-point[1])*k-ay,d=bx*bx+by*by;
  const s=d?Math.min(1,Math.max(0,-(ax*bx+ay*by)/d)):0;best=Math.min(best,Math.hypot(ax+bx*s,ay+by*s));
 }
 return best;
}
