import {metres} from '../search/results';
import {advance,arrived,type Place,type Reading,type Track} from './progress';

/** Why a trip ended. `null` while it runs. */
export type Cause='end_pressed'|'arrived'|'refused'|'idle'|'page_closed'|null;
export type Phase='following'|'waiting'|'off_route'|'paused'|'arrived'|'refused';
/** A trip lives in the memory of the page only: the route, the last place and a few times. `heard` is the last good position's time,
 * `still` is where and since when the car has not moved, and `asking` is since when the page asks whether the trip goes on. `joined` says that the car has been on this route. */
export type Trip={track:Track;phase:Phase;place:Place|null;accuracy:number;speed:number|null;heard:number;still:{point:[number,number]|null;since:number};asking:number|null;joined:boolean;hidden:boolean;ended:Cause;entered:number;spent:Partial<Record<Phase,number>>};
export type TripEvent={now:number}&({type:'reading';reading:Reading}|{type:'tick'|'hidden'|'shown'|'refused'|'stay'}|{type:'route';track:Track}|{type:'end';cause:Exclude<Cause,null>});

const SILENT_MS=10000,SLOW=2;
/** A car that has not gone this far (m) in this time is asked whether the trip goes on, and the trip ends without an answer. */
export const STILL_M=100,STILL_MS=15*60000,ANSWER_MS=60000;

export const newTrip=(track:Track,now:number):Trip=>({track,phase:'waiting',place:null,accuracy:0,speed:null,heard:now,still:{point:null,since:now},asking:null,joined:false,hidden:false,ended:null,entered:now,spent:{}});
/** Enters a phase and counts the time spent in the one before it. */
function enter(trip:Trip,phase:Phase,now:number):Trip{
 if(phase===trip.phase)return trip;
 return {...trip,phase,entered:now,spent:spentBy(trip,now)};
}
/** The milliseconds spent in each phase up to `now`. */
export const spentBy=(trip:Trip,now:number)=>({...trip.spent,[trip.phase]:(trip.spent[trip.phase]??0)+Math.max(0,now-trip.entered)});
const finish=(trip:Trip,cause:Exclude<Cause,null>,now:number):Trip=>({...enter(trip,cause==='arrived'||cause==='refused'?cause:trip.phase,now),ended:cause,asking:null});

/** What happens to a trip. Once it has ended, nothing does. */
export function step(trip:Trip,event:TripEvent):Trip{
 const {now}=event;
 if(trip.ended)return trip;
 switch(event.type){
  case 'end':return finish(trip,event.cause,now);
  case 'refused':return finish(trip,'refused',now);
  case 'stay':return {...trip,asking:null,still:{...trip.still,since:now}};
  // A new route begins without a place on it: the next position gives one.
  case 'route':return enter({...trip,track:event.track,place:null,joined:false},'waiting',now);
  case 'hidden':return enter({...trip,hidden:true},'paused',now);
  // The ten seconds for a good position begin when the page is back, not when it was left.
  case 'shown':return {...trip,hidden:false,heard:now};
  case 'tick':{
   if(trip.asking!==null&&now-trip.asking>=ANSWER_MS)return finish(trip,'idle',now);
   // A hidden page hears nothing, and nobody sees a question on it.
   if(trip.hidden)return trip;
   const next=trip.asking===null&&now-trip.still.since>=STILL_MS?{...trip,asking:now}:trip;
   return now-trip.heard>=SILENT_MS?enter(next,'waiting',now):next;
  }
  case 'reading':{
   const {reading}=event,place=advance(trip.track,trip.place,reading);
   // The same place back: the position said too little.
   if(!place||place===trip.place)return trip;
   const seconds=trip.place?(reading.time-trip.place.time)/1000:0;
   const speed=reading.speed??(seconds>0&&trip.place&&!trip.place.left&&!place.left?Math.abs(place.along-trip.place.along)/seconds:null);
   const moved=!trip.still.point||metres(trip.still.point,reading.point)>STILL_M;
   const next={...trip,place,joined:trip.joined||!place.left,accuracy:reading.accuracy,speed,heard:now,...(moved?{still:{point:reading.point,since:now},asking:null}:{})};
   if(arrived(trip.track,place,speed!==null&&speed<SLOW))return finish(next,'arrived',now);
   return enter(next,place.left?'off_route':'following',now);
  }
 }
}

/** A distance to a turn, rounded for reading at a glance. Empty when the turn is here. */
export function turnDistance(m:number):string{
 if(m<950)return m<25?'':(m<475?Math.round(m/50)*50:Math.round(m/100)*100)+' m';
 return (Math.round(m/100)/10).toFixed(1)+' km';
}
/** Metres before a turn at which it is read out a second time. */
export const SAY_AGAIN=150;
export type Said={turn:number;near:boolean}|null;
/** Whether the turn is read out now: when it becomes the next one, and once more near it. */
export function sayNow(said:Said,turn:number,m:number):Said{
 const near=m<=SAY_AGAIN;
 return said?.turn===turn&&(said.near||!near)?said:{turn,near};
}
