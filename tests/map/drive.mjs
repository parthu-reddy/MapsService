// Drives made from a route: where a car truly is, and what a device would say. Nothing here is a real person's trip.
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(/^\.\.?\/[\w/-]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);}});
// Not a literal, or the type check of the browser tests would follow it into code that only Vite's own types describe.
const PROGRESS='../../apps/web/src/navigate/progress.ts',{trackOf,pointAt}=await import(PROGRESS);

const file=path=>fileURLToPath(new URL(path,import.meta.url));
/** The route through central Bengaluru that the live service answered: 2.9 km, 8 turns. */
export const bengaluru=()=>JSON.parse(readFileSync(file('../performance/fixtures/p14-live-answers.json'),'utf8')).public.route.body.routes[0];
export const HOME=[77.6,12.975];
const RAD=Math.PI/180,DEGREE=6371000*RAD;
/** @param {number[]} from @param {number} east @param {number} north */
export const offset=([lon,lat],east,north)=>[lon+east/(DEGREE*Math.cos(lat*RAD)),lat+north/DEGREE];
/** A route through points given in metres east and north of HOME, with a turn at each of `turns` (point numbers). */
export function route(shape,turns=[],{speed=10,types=[]}={}){
 const coordinates=shape.map(([east,north])=>offset(HOME,east,north)),marks=[0,...turns,shape.length-1];
 const length=(from,to)=>{let sum=0;for(let i=from;i<to;i++)sum+=Math.hypot(shape[i+1][0]-shape[i][0],shape[i+1][1]-shape[i][1]);return sum;};
 const maneuvers=marks.map((begin,i)=>{
  const last=i===marks.length-1,end=last?begin:marks[i+1],distance_m=Math.round(length(begin,end));
  return {type:i===0?'start':last?'destination':types[i-1]??'right',street_names:last?[]:['Street '+i],instruction:last?'You have arrived at your destination.':i?'Turn right onto Street '+i+'.':'Drive on Street 0.',begin_shape_index:begin,end_shape_index:end,distance_m,duration_s:length(begin,end)/speed};
 });
 const sum=key=>maneuvers.reduce((n,m)=>n+m[key],0);
 return {id:'made',profile:'car',distance_m:sum('distance_m'),duration_s:sum('duration_s'),requested_locations:[],summary:{via:[]},maneuver_modes:[maneuvers.map(()=>({travel_mode:'drive',travel_type:'car'}))],
  legs:[{index:0,coordinates,maneuvers,distance_m:sum('distance_m'),duration_s:sum('duration_s')}]};
}
/** A route that the pinned engine answered, with its own texts for speech: 8.9 km from Hosur Road, 13 turns, some of them close together. */
export function spokenRoute(){
 const [leg]=JSON.parse(readFileSync(file('../../internal/routinggraph/testdata/engine-answer-car.json'),'utf8')).trip.legs,coordinates=[],at=[0,0];
 for(let i=0;i<leg.shape.length;){for(const n of [0,1]){let bits=0,sum=0,byte;do{byte=leg.shape.charCodeAt(i++)-63;sum|=(byte&31)<<bits;bits+=5;}while(byte>=32);at[n]+=sum&1?~(sum>>1):sum>>1;}coordinates.push([at[1]/1e6,at[0]/1e6]);}
 const said=(key,text)=>text?{[key]:text}:{};
 return {id:'spoken',profile:'car',legs:[{index:0,coordinates,distance_m:leg.summary.length*1000,duration_s:leg.summary.time,maneuvers:leg.maneuvers.map(m=>({type:m.type>=4&&m.type<=6?'destination':m.type<=3?'start':'right',street_names:m.street_names??[],instruction:m.instruction,
  ...said('say_ahead',m.verbal_transition_alert_instruction),...said('say_now',m.verbal_pre_transition_instruction),...said('say_after',m.verbal_post_transition_instruction),begin_shape_index:m.begin_shape_index,end_shape_index:m.end_shape_index,distance_m:m.length*1000,duration_s:m.time}))}]};
}
/** The texts that the engine would give a made-up route: a turn at most 10 s before the next one is joined with it. */
export function withTexts(made){
 const {maneuvers}=made.legs[0],last=maneuvers.length-1;
 maneuvers.forEach((m,i)=>{
  if(i===last)Object.assign(m,{say_ahead:'You will arrive at your destination.',say_now:'You have arrived at your destination.'});
  else{if(i)m.say_ahead=m.instruction;m.say_now=m.instruction+(i&&i+1<last&&m.duration_s<=10?' Then '+maneuvers[i+1].instruction:'');m.say_after='Continue for '+Math.round(m.distance_m/100)/10+' kilometers.';}
 });
 return made;
}
/** What a driver hears on a drive: the page's own rules, and a voice of `letters` a second. Each sentence says when it began and ended and whether another one cut it off. */
export async function listen(trips,states,steps,{letters=14,muted=()=>false}={}){
 const CUES='../../apps/web/src/navigate/cues.ts',{newCues,nextCue}=await import(CUES),heard=[];let cues=newCues(),talking=null;
 trips.forEach((trip,i)=>{
  const now=steps[i].reading.time;if(talking&&talking.end<=now)talking=null;
  const next=nextCue(cues,trip,states[i],now,{speaking:!!talking,muted:muted(i)});cues=next.cues;
  if(next.hush&&talking){talking.end=now;talking.cut=true;talking=null;}
  if(next.say){if(talking)throw Error('two sentences at once');talking={...next.say,at:now,end:now+500+next.say.text.length/letters*1000,step:i,cut:false,track:trip.track};heard.push(talking);}
 });
 return heard;
}
/** The same numbers for the same seed (mulberry32). */
export function random(seed){
 let a=seed>>>0;const next=()=>{a=a+0x6D2B79F5>>>0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296;};
 return {next,normal:()=>Math.sqrt(-2*Math.log(1-next()))*Math.cos(2*Math.PI*next())};
}
/** One position a second along `route`, from `from` metres to `to`. `noise` is the accuracy that the device tells: about two
 * thirds of its positions are nearer than that, and an error lasts some seconds, as a real one does. `speeds` is a function of the metres
 * driven; a stop is `{at,seconds}`. Each step also says the truth: how far along the car is. */
export function drive(route,{seed=1,noise=0,speeds=()=>10,stops=[],from=0,to=Infinity,backwards=false,start=0}={}){
 const track=trackOf(route),{normal}=random(seed),end=Math.min(to,track.length),steps=[],waits=stops.map(stop=>({...stop}));
 const keep=.8,fresh=Math.sqrt(1-keep*keep),spread=noise/1.5;let along=backwards?end:from,east=normal()*spread,north=normal()*spread,time=start;
 for(;;){
  const wait=waits.find(w=>w.seconds>0&&(backwards?along<=w.at:along>=w.at)),speed=wait?0:speeds(along);
  if(wait)wait.seconds--;
  const {point,bearing}=pointAt(track,along),way=backwards?(bearing+180)%360:bearing;
  steps.push({along,truth:point,reading:{point:offset(point,east,north),accuracy:Math.max(5,noise),speed:Math.max(0,speed+(speed?normal()*.3:0)),heading:speed>0?(way+(noise?normal()*5:0)+360)%360:null,time}});
  if((backwards?along<=from:along>=end)&&!(wait?.seconds>0))return steps;
  along=backwards?Math.max(from,along-speed):Math.min(end,along+speed);
  east=keep*east+fresh*normal()*spread;north=keep*north+fresh*normal()*spread;time+=1000;
 }
}
/** Drives `steps` with the page's own trip and its rules for a new route, and a made-up service. `serve(request)` answers `{ms,route}` or
 * `{ms,code,after}`; `more(i)` gives a step's `{online,hidden,press}`. A step that is `silent` has no position. Gives every request with when it went out and what became of it, and the trip after each step. */
export async function driveWithRoutes(track,steps,serve=()=>({ms:800,code:'NO_ROUTE'}),more=()=>({})){
 const TRIP='../../apps/web/src/navigate/trip.ts',REROUTE='../../apps/web/src/navigate/reroute.ts';
 const [{newTrip,step},{answered,failed,newReroute,pressAgain,stillThere,watchTrip}]=await Promise.all([import(TRIP),import(REROUTE)]);
 let trip=newTrip(track,steps[0].reading.time),state=newReroute(),coming=null;const requests=[],trips=[],states=[];
 const follow=(next,now,online)=>{
  const id=state.id;state=watchTrip(next,trip,now,online);
  if(coming&&(state.state!=='asking'||state.id!==coming.request.id)){coming.request.became??='taken back';coming=null;}
  if(state.state!=='asking'||state.id===id)return;
  const request={id:state.id,at:now,from:state.last,heading:state.heading};requests.push(request);
  const answer=serve(request,requests.length);coming={request,answer,due:now+answer.ms};
 };
 steps.forEach(({reading,silent=false},i)=>{
  const now=reading.time,{online=true,hidden=false,press=false}=more(i);
  if(coming&&online&&now>=coming.due){
   const {request,answer}=coming,route=answer.route&&trackOf(answer.route);coming=null;
   if(!route){request.became=answer.code;follow(failed(state,answer.code,answer.after),now,online);}
   else if(stillThere(trip,route)){request.became='taken';trip=step(trip,{type:'route',track:route,now});follow(answered(state,true),now,online);}
   else{request.became='too late';follow(answered(state,false),now,online);}
  }
  if(hidden!==trip.hidden)trip=step(trip,{type:hidden?'hidden':'shown',now});
  if(press)follow(pressAgain(state),now,online);
  trip=step(trip,{type:'tick',now});if(!hidden&&!silent)trip=step(trip,{type:'reading',reading,now});
  follow(state,now,online);trips.push(trip);states.push(state);
 });
 return {requests,trips,states,trip,state};
}
