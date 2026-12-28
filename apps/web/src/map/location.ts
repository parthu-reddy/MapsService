import {EARTH_RADIUS_M} from '../earth';
import {COPY} from '../shell/copy';

/** Why there is no location, in words for the visitor. `retry` is false where asking again cannot help. */
export class LocationProblem extends Error{
 readonly retry:boolean;
 constructor(message:string,retry=true){super(message);this.retry=retry;}
}
/** `age` is in ms, from when the device measured it to when the page got it. */
export type Fix={point:[number,number];accuracy:number;age:number;message:string};
const OLDEST=30000,EARLIEST=-5000,ROUGHEST=1000;

/** Reads the updates of one watch. A fix is useful only with a known age and accuracy: anything else is a problem, never an
 * apparently precise point.
 * No position comes from the future, so a time ahead of this device's clock means that the two clocks disagree, and the age is
 * then unknown. It is known again after three updates whose times move on as fast as this device counts: they are live, and not
 * kept positions given again or all at once. A time in the past is refused whatever follows, because it can be a position that really is old. */
export function fixReader(){
 let ahead=0,early:{measured:number;received:number;live:number}[]=[];
 return ({coords,timestamp}:GeolocationPosition,now=Date.now(),elapsed=performance.now()):Fix=>{
  const {longitude,latitude,accuracy}=coords,usable=(age:number)=>age>=EARLIEST&&age<=OLDEST;
  if(![longitude,latitude,accuracy,timestamp].every(Number.isFinite)||Math.abs(longitude)>180||Math.abs(latitude)>90||accuracy<0)throw new LocationProblem(COPY.location.unavailable);
  let age=now-timestamp;if(!usable(age)&&ahead)age+=ahead;
  if(age<EARLIEST){
   const live=1+Math.max(0,...early.filter(e=>elapsed-e.received>=750&&Math.abs(timestamp-e.measured-(elapsed-e.received))<=500).map(e=>e.live));
   if(live<3){early=[...early.slice(-20),{measured:timestamp,received:elapsed,live}];throw new LocationProblem(COPY.location.clock);}
   ahead=timestamp-now;age=0;
  }
  if(age>OLDEST)throw new LocationProblem(COPY.location.old);
  if(accuracy>ROUGHEST)throw new LocationProblem(COPY.location.rough);
  return {point:[longitude,latitude],accuracy,age:Math.max(0,age),message:`Location shown in this tab: ±${Math.ceil(accuracy)} m, ${Math.max(0,Math.floor(age/1000))} s old at receipt. View sharing is paused to protect your location.`};
 };
}

/** One usable fix. A device can give an old or rough position first, so this listens until a good one comes or the time is up, and
 * then says what was wrong with the last one. Only a refusal ends it early. It never listens on after it has answered. */
export function askForFix(signal:AbortSignal,limit=10000):Promise<Fix>{
 return new Promise((resolve,reject)=>{
  if(signal.aborted)return reject(signal.reason);
  const {geolocation}=navigator,read=fixReader();
  let watch:number|undefined,over=false,problem=new LocationProblem(COPY.location.timedOut);
  function end(answer:()=>void){
   if(over)return;
   over=true;clearTimeout(timer);signal.removeEventListener('abort',cancelled);
   if(watch!==undefined)geolocation.clearWatch(watch);
   answer();
  }
  const cancelled=()=>end(()=>reject(signal.reason));
  // The platform's own limit does not cover a permission question left open.
  const timer=setTimeout(()=>end(()=>reject(problem)),limit);
  signal.addEventListener('abort',cancelled);
  watch=geolocation.watchPosition(position=>{
   if(over)return;
   let fix:Fix;try{fix=read(position);}catch(error){problem=error as LocationProblem;return;}
   end(()=>resolve(fix));
  },error=>{
   if(error.code===1)end(()=>reject(new LocationProblem(COPY.location.denied,false)));
   else problem=new LocationProblem(error.code===3?COPY.location.timedOut:COPY.location.unavailable);
  },{enableHighAccuracy:true,maximumAge:0});
  // An answer given before the watch had its number.
  if(over)geolocation.clearWatch(watch);
 });
}
/** Why a fix cannot be shown on this map, or null when it can. */
export function outsideCoverage([lon,lat]:[number,number],isCountry:boolean,bounds:{contains(point:[number,number]):boolean}|null|undefined):string|null{
 if(isCountry)return lon<67||lon>99||lat<5||lat>38?'Your location is outside this India basemap extract and cannot be shown here. View sharing remains paused.':null;
 return bounds?.contains([lon,lat])===false?'Your location is outside this preview’s Bengaluru map coverage and cannot be shown here. You can still browse and pick coordinates. View sharing remains paused.':null;
}
/** How many screen pixels a length on the ground covers: MapLibre's 512-pixel tiles on its own sphere. */
export function accuracyPixels(metres:number,lat:number,zoom:number):number{
 return metres*512*2**zoom/(2*Math.PI*EARTH_RADIUS_M*Math.cos(lat*Math.PI/180));
}
/** The way the device is going, or null where the platform does not say: a still device reports NaN. */
export const headingOf=(heading:number|null):number|null=>heading!==null&&Number.isFinite(heading)?heading:null;
