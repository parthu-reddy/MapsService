#!/usr/bin/env node
// Replays made-up drives through the page's own route progress and trip states, and exits 1 when a promise of the plan is broken.
//   node scripts/navigate/replay.mjs [--drives 200] [--json FILE]
// The promises: docs/implementation-plan/LiveNavigation/Phase1_StartAndFollow/validation.md, V1. Nothing here is a real person's trip.
import {writeFileSync} from 'node:fs';
import {parseArgs} from 'node:util';
import {bengaluru,drive,offset,random,route} from '../../tests/map/drive.mjs';
const {LIMITS,pointAt,remaining,trackOf}=await import('../../apps/web/src/navigate/progress.ts');
const {newTrip,step}=await import('../../apps/web/src/navigate/trip.ts');

const {values}=parseArgs({options:{drives:{type:'string',default:'200'},json:{type:'string'}}}),DRIVES=Number(values.drives);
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
if(values.json)writeFileSync(values.json,JSON.stringify({limits:LIMITS,results},null,1)+'\n');
process.exit(results.every(r=>r.ok)?0:1);
function awayOf(track,point){
 let best=Infinity;const cos=Math.cos(point[1]*Math.PI/180),k=111195;
 for(let i=0;i<track.points.length-1;i++){
  const ax=(track.points[i][0]-point[0])*cos*k,ay=(track.points[i][1]-point[1])*k,bx=(track.points[i+1][0]-point[0])*cos*k-ax,by=(track.points[i+1][1]-point[1])*k-ay,d=bx*bx+by*by;
  const s=d?Math.min(1,Math.max(0,-(ax*bx+ay*by)/d)):0;best=Math.min(best,Math.hypot(ax+bx*s,ay+by*s));
 }
 return best;
}
