import {useEffect,useRef,useState} from 'react';
import type {Direction} from '../map/directions';
import {fixReader,headingOf,LocationProblem,type Fix} from '../map/location';
import type {useLocation} from '../map/useLocation';
import {COPY} from '../shell/copy';
import {routeDistance,RouteError} from '../map/directions';
import {offline} from '../online';
import {newCues,nextCue} from './cues';
import {awayFrom,trackOf,type Reading} from './progress';
import {answered,failed,newReroute,pressAgain,REROUTE,stillThere,watchTrip} from './reroute';
import {speaker,type Speaker,type VoiceState} from './speaker';
import {newTrip,spentBy,step,type Cause,type Trip,type TripEvent} from './trip';

/** From farther than this (m) from the route a trip does not start: the route must begin where the car is. */
const TOO_FAR=100;
/** An older position than this (ms) says where the car was, not where it is. */
const OLDEST=10000;
/** Why a trip did not start. `from` is where the car is when that is too far from the route: a new route can begin there. */
export type StartProblem={message:string;retry:boolean;from?:[number,number]};
/** Asks for a route from a place, in a direction where one is known, to the stops that are left. */
export type AskRoute=(from:[number,number],heading:number|null,signal:AbortSignal)=>Promise<Direction>;
type Rest<T>=T extends unknown?Omit<T,'now'>:never;

/** A trip from the press on Start to its end. The only file that touches the device for it: one position watch and one screen lock, held
 * only while a trip runs and the page is seen, and both given back at every end. Positions stay in the memory of this page.
 * `load` brings the driving view, which is not needed before the first trip. */
export function useTrip<View>({place,load}:{place:Pick<ReturnType<typeof useLocation>,'forTrip'|'revoked'>;load:()=>Promise<View>}){
 const [trip,setTrip]=useState<Trip|null>(null),[view,setView]=useState<{View:View}|null>(null);
 const [starting,setStarting]=useState(false),[problem,setProblem]=useState<StartProblem|null>(null);
 // Whether the screen stays on, whether Back asked for the end, and how far a new route is.
 const [awake,setAwake]=useState(true),[leaving,setLeaving]=useState(false),[reroute,setReroute]=useState(newReroute),renewing=useRef(reroute),request=useRef<AbortController|null>(null);
 const [voice,setVoice]=useState<VoiceState>('on'),aloud=useRef<Speaker|null>(null),cues=useRef(newCues());
 const now=useRef<Trip|null>(null),asking=useRef<AbortController|null>(null),begun=useRef<{run:string;at:number;ask:AskRoute|null}>({run:'',at:0,ask:null});
 const watch=useRef<(()=>void)|null>(null),clock=useRef<ReturnType<typeof setInterval>|undefined>(undefined);
 const lock=useRef<WakeLockSentinel|null>(null),wanted=useRef(0);

 function silence(){watch.current?.();watch.current=null;}
 function sleep(){wanted.current++;const held=lock.current;lock.current=null;void held?.release().catch(()=>{});}
 /** Keeps the screen on, or says that the phone does not. The phone takes the lock back whenever the page is hidden. */
 async function wake(){
  sleep();const mine=wanted.current;
  try{
   const held=await navigator.wakeLock.request('screen');
   if(mine!==wanted.current){void held.release().catch(()=>{});return;}
   lock.current=held;setAwake(true);
   held.addEventListener('release',()=>{if(lock.current===held){lock.current=null;setAwake(false);}});
  }catch{if(mine===wanted.current)setAwake(false);}
 }
 /** One line for a start that failed, a route that did not come, and the end. Never where the car is. */
 function log(stage:'start'|'new_route'|'end',cause:string,trip:Trip|null){
  const at=Date.now(),seconds=trip&&Object.fromEntries(Object.entries(spentBy(trip,at)).map(([phase,ms])=>[phase,Math.round(ms/1000)]));
  console.info(JSON.stringify({operation:'navigation_trip',stage,run_id:begun.current.run,elapsed_ms:Math.max(0,at-begun.current.at),...(seconds?{cause,seconds,routes_asked:renewing.current.id,voice:aloud.current!.state(),sentences:aloud.current!.count()}:{error_kind:cause})}));
 }
 /** Keeps the new route in step with the trip: takes back a request that is no longer wanted, and sends the next one. */
 function follow(next=renewing.current){
  const trip=now.current!,before=renewing.current,after=watchTrip(next,trip,Date.now(),!offline());
  if(after===before)return;
  renewing.current=after;setReroute(after);
  if(after.state==='asking'&&after.id===before.id)return;
  request.current?.abort();request.current=null;
  if(after.state==='asking')void renew(after.id,after.last!,after.heading);
 }
 async function renew(id:number,from:[number,number],heading:number|null){
  const mine=request.current=new AbortController(),limit=setTimeout(()=>mine.abort(),REROUTE.limit),wanted=()=>renewing.current.state==='asking'&&renewing.current.id===id;
  try{
   const track=trackOf(await begun.current.ask!(from,heading,mine.signal));
   if(!wanted())return;
   // The old route stays unless the car is still where the new one begins.
   const fits=stillThere(now.current!,track),next=answered(renewing.current,fits);
   if(!fits)log('new_route','car_moved_on',null);
   renewing.current=next;setReroute(next);
   if(fits)tell({type:'route',track});
  }catch(error){
   if(!wanted())return;
   const code=mine.signal.aborted?'deadline_exceeded':error instanceof RouteError?error.code:'request_failed';
   log('new_route',code.toLowerCase(),null);follow(failed(renewing.current,code,error instanceof RouteError?error.after:0));
  }finally{clearTimeout(limit);}
 }
 /** Says what the trip has to say now. Nothing of it is kept or written down. */
 function talk(){
  const out=aloud.current!,next=nextCue(cues.current,now.current!,renewing.current,Date.now(),{speaking:out.speaking(),muted:out.state()!=='on'});
  cues.current=next.cues;if(next.say)out.say(next.say.text);else if(next.hush)out.stop();
 }
 function tell(event:Rest<TripEvent>){
  const before=now.current;if(!before||before.ended)return;
  const after=step(before,{...event,now:Date.now()} as TripEvent);
  if(after!==before){now.current=after;setTrip(after);}
  follow();talk();
  if(after.ended){release();log('end',after.ended,after);}
 }
 /** Gives back everything the device lent. */
 function release(){silence();sleep();clearInterval(clock.current);place.revoked.current=null;setLeaving(false);}
 const readingOf=(fix:Fix,coords?:GeolocationCoordinates):Reading=>({point:fix.point,accuracy:fix.accuracy,heading:headingOf(coords?.heading??null),
  speed:coords?.speed!=null&&Number.isFinite(coords.speed)&&coords.speed>=0?coords.speed:null,time:Date.now()-fix.age});
 function listen(){
  silence();
  const read=fixReader(),{geolocation}=navigator;let live=true,id:number|undefined;
  watch.current=()=>{live=false;if(id!==undefined)geolocation.clearWatch(id);};
  id=geolocation.watchPosition(position=>{
   if(!live)return;
   // A poor position is passed over. Ten seconds without a good one are then said by the clock.
   let fix:Fix;try{fix=read(position);}catch{return;}
   if(fix.age<=OLDEST)tell({type:'reading',reading:readingOf(fix,position.coords)});
  // A watch goes on after a lost signal, so only a refusal ends the trip.
  },error=>{if(live&&error.code===1)tell({type:'refused'});},{enableHighAccuracy:true,maximumAge:0});
  // Refused before the watch had its number.
  if(!live)geolocation.clearWatch(id);
 }
 /** Only ever called by a press: it asks the phone for the screen and for where it is. `ask` gets a new route while the trip runs. */
 async function start(route:Direction,ask:AskRoute){
  if(now.current||asking.current)return;
  const mine=asking.current=new AbortController();begun.current={run:crypto.randomUUID(),at:Date.now(),ask};
  setProblem(null);setStarting(true);void wake();
  // The first words belong in the press itself: an iPhone speaks only after one.
  (aloud.current??=speaker(setVoice)).begin();cues.current=newCues();
  const failed=(why:StartProblem,kind:string)=>{sleep();aloud.current!.stop();setProblem(why);log('start',kind,null);};
  try{
   const [fix,found]=await Promise.all([place.forTrip(mine.signal),load().catch(()=>{throw new LocationProblem(COPY.trip.notLoaded);})]);
   if(mine.signal.aborted)return;
   const track=trackOf(route),away=awayFrom(track,fix.point);
   if(away>TOO_FAR){failed({message:COPY.trip.tooFar.replace('{distance}',routeDistance(away)),retry:false,from:fix.point},'away_from_route');return;}
   now.current=newTrip(track,Date.now());setTrip(now.current);renewing.current=newReroute();setReroute(renewing.current);setView({View:found});
   place.revoked.current=()=>tell({type:'refused'});
   tell({type:'reading',reading:readingOf(fix)});
   if(now.current.ended)return;
   clock.current=setInterval(()=>tell({type:'tick'}),1000);
   // The page can have been hidden while the phone was looking for itself.
   if(document.visibilityState==='hidden')tell({type:'hidden'});else listen();
  }catch(error){
   if(!mine.signal.aborted)failed({message:(error as Error).message,retry:!(error instanceof LocationProblem)||error.retry},'position_unavailable');
  }finally{
   // Whatever else waits for the start is over with it.
   mine.abort();if(asking.current===mine){asking.current=null;setStarting(false);}
  }
 }
 function cancel(){if(!asking.current)return;asking.current.abort();asking.current=null;sleep();aloud.current!.stop();setStarting(false);}
 const end=(cause:Exclude<Cause,null>)=>tell({type:'end',cause});
 function close(){now.current=null;setTrip(null);}

 useEffect(()=>{
  const seen=()=>{
   if(!now.current||now.current.ended)return;
   // No browser gives a position to a hidden page, so the watch ends there and a fresh one begins on return.
   if(document.visibilityState==='hidden'){silence();tell({type:'hidden'});aloud.current!.stop();}
   else{tell({type:'shown'});listen();void wake();}
  };
  // The page is closed, reloaded or left: also one that the browser keeps to bring back.
  const gone=()=>{cancel();if(now.current&&!now.current.ended){end('page_closed');aloud.current!.stop();close();}};
  document.addEventListener('visibilitychange',seen);window.addEventListener('pagehide',gone);
  return()=>{document.removeEventListener('visibilitychange',seen);window.removeEventListener('pagehide',gone);gone();};
 },[]);

 return {trip,View:view?.View??null,starting,problem,awake,leaving,reroute,voice,start,cancel,
  /** Mutes the voice, or turns it on again. Only the voice: the banner and what a screen reader hears stay. */
  toggleVoice(){aloud.current?.toggle();if(now.current&&!now.current.ended)talk();},
  forget(){setProblem(null);},
  /** The visitor's own end, from the button or from the question that Back asks. */
  end(){end('end_pressed');aloud.current?.stop();close();},
  /** Leaves the last words of a trip that has ended by itself. */
  close,
  /** Back or Escape: a running trip asks first, and the last words of one that is over just go. */
  askToLeave(){if(now.current?.ended)close();else if(now.current)setLeaving(true);},
  stay(){setLeaving(false);tell({type:'stay'});},
  /** Looks for a new route again, after the page has stopped by itself. */
  tryAgain(){if(now.current&&!now.current.ended)follow(pressAgain(renewing.current));}};
}
