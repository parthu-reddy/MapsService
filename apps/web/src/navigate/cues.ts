import {COPY} from '../shell/copy';
import type {Track} from './progress';
import {type Reroute} from './reroute';
import {turnDistance,type Phase,type Trip} from './trip';

/** Every number here is a first guess until the replayed drives and real drives set it, as in LIMITS (progress.ts). */
export const SPEAK={
 /** Seconds before a turn for its two sentences, and the metres between which the first one stays. */
 ahead:35,aheadFrom:150,aheadTo:2000,now:8,nowFrom:30,
 /** A turn this near (m) behind another was already told in the sentence of that one, where the engine joined them. */
 joined:50,
 /** A turn nearer than this share of the accuracy may already be made, so it is no longer announced. */
 doubt:1,
 /** The speed (m/s) that a slow car may soon have: two sentences must fit at that. */
 pace:8,
 /** Letters a second, the seconds before a voice begins, and the seconds left free after a sentence. */
 letters:14,begin:.5,spare:2,
 /** What the engine says after a turn: within this far (m) of it, when the next one is farther than `farNext`. */
 passed:80,farNext:1000,
 /** A position older than this (ms), less sure than this (m), or this far (m) from where the speed foretold is not trusted. Nothing about a
  * turn is said before the positions have been trusted for `steady` ms, or `steadyAfterGap` when there were none for a while. */
 gap:3000,good:35,jump:25,steady:3000,steadyAfterGap:8000,
 /** Without a position to trust for this long (ms) it is said, so that a driver knows why it is quiet. */
 lost:20000,
 /** "New route" is news for this long (ms). */
 news:15000,
} as const;

/** One sentence. It holds only in its phase, and one about a turn only until that turn is made. An urgent one does not wait for another to end. */
export type Cue={text:string;phase:Phase|null;turn:number|null;urgent:boolean};
/** What has been said of the present route. `since` is from when the positions are trusted, and `need` for how long they must be.
 * `unsure` is since when the page has not been sure where the car is. `opening` is still to come on a new route; `told` is the last thing said about the trip itself. */
export type Cues={track:Track|null;turn:number;ahead:boolean;now:boolean;after:boolean;joined:boolean;opening:boolean;since:number|null;unsure:number|null;need:number;
 last:{along:number;time:number;left:boolean}|null;told:string|null;current:Cue|null};
export const newCues=():Cues=>({track:null,turn:0,ahead:false,now:false,after:false,joined:false,opening:false,since:null,unsure:null,need:SPEAK.steady,last:null,told:null,current:null});

/** The seconds a sentence takes. */
export const lasts=(text:string)=>SPEAK.begin+text.length/SPEAK.letters;
const inWords=(m:number)=>turnDistance(m).replace(' km',' kilometres').replace(' m',' metres');
/** "In 300 metres, turn left onto Brigade Road." */
function withDistance(text:string,m:number):string{
 const far=inWords(m);
 return far?'In '+far+', '+text[0].toLowerCase()+text.slice(1):text;
}
/** From when the positions can be trusted. The place on the route is smoothed, so a jump there is a larger one of the position. */
function trust(c:Cues,trip:Trip,now:number):Cues{
 const {place}=trip,none={...c,since:null};
 if(!place||trip.hidden||trip.phase==='waiting')return c.since===null&&c.need===SPEAK.steadyAfterGap?c:{...none,need:SPEAK.steadyAfterGap,last:null};
 if(c.last?.time===place.time)return now-place.time>SPEAK.gap&&c.since!==null?{...none,need:SPEAK.steadyAfterGap}:c;
 const last={along:place.along,time:place.time,left:place.left},seconds=c.last?(place.time-c.last.time)/1000:0;
 if(c.last&&seconds*1000>SPEAK.gap)return {...c,last,since:place.time,need:SPEAK.steadyAfterGap};
 const jumped=!!c.last&&!c.last.left&&!place.left&&trip.speed!==null&&Math.abs(place.along-c.last.along-trip.speed*seconds)>SPEAK.jump*.4;
 if(place.strays>0&&!place.left||trip.accuracy>SPEAK.good||jumped)return {...c,last,since:null};
 return {...c,last,since:c.since??place.time};
}
/** What is said about the trip itself, off the route and without a position. */
function news(trip:Trip,reroute:Reroute,now:number):string|null{
 if(trip.phase==='waiting')return trip.place&&now-trip.heard>=SPEAK.lost?COPY.trip.lost:null;
 if(trip.phase!=='off_route')return null;
 return reroute.reload?COPY.trip.reload:reroute.state==='stopped'?COPY.trip.noRoute:reroute.state==='asking'?COPY.trip.sayRenewing:null;
}
const ENDS={arrived:COPY.trip.arrived,refused:COPY.trip.refused,idle:COPY.trip.idle} as const;

/** What to say now, if anything, and whether to stop what is being said. While `muted` nothing is said, and turns still ahead stay to be said. */
export function nextCue(before:Cues,trip:Trip,reroute:Reroute,now:number,{speaking,muted}:{speaking:boolean;muted:boolean}):{cues:Cues;say:Cue|null;hush:boolean}{
 const {place,track,phase}=trip;let c=trip.ended?before:trust(before,trip,now);
 const fresh=c.track!==track;
 if(fresh)c={...c,track,turn:place?.turn??1,ahead:false,now:false,after:false,joined:false,opening:true};
 else if(place&&place.turn>c.turn)c={...c,turn:place.turn,ahead:c.joined&&place.turn===c.turn+1,now:c.joined&&place.turn===c.turn+1,joined:false,after:place.turn===c.turn+1};
 // A sentence that no longer holds ends in the middle: its route, its phase or its turn is over.
 const {current}=c,stale=speaking&&!!current&&(muted||fresh&&current.turn!==null||current.phase!==null&&current.phase!==phase||current.turn!==null&&current.turn<c.turn);
 const talks=speaking&&!stale;if(!talks&&c.current)c={...c,current:null};
 const quiet=(cues=c)=>({cues,say:null,hush:stale});
 const speak=(cue:Cue,cues:Cues)=>muted?quiet(cues):talks&&!cue.urgent?quiet():{cues:{...cues,current:cue},say:cue,hush:stale||talks};
 if(trip.ended){
  const text=trip.ended in ENDS?ENDS[trip.ended as keyof typeof ENDS]:null;
  return text&&c.told!==text?speak({text,phase,turn:null,urgent:true},{...c,told:text}):quiet();
 }
 if(phase!=='following'||!place){
  const text=news(trip,reroute,now);
  return text&&c.told!==text?speak({text,phase,turn:null,urgent:false},{...c,told:text}):quiet();
 }
 if(c.since===null||now-c.since<c.need||now-place.time>SPEAK.gap){
  if(c.unsure===null)c={...c,unsure:now};
  return now-c.unsure!>=SPEAK.lost&&c.told!==COPY.trip.lost?speak({text:COPY.trip.lost,phase,turn:null,urgent:false},{...c,told:COPY.trip.lost}):quiet();
 }
 if(c.told||c.unsure!==null)c={...c,told:null,unsure:null};
 // From here the car is on its route and the page is sure where.
 const speed=trip.speed??0,turn=track.turns[c.turn],goal=c.turn===track.turns.length-1;
 const along=place.along+speed*(now-place.time)/1000,left=turn.at-along,about={phase,turn:c.turn};
 // Nearer than the position is sure, the turn may be behind the car already.
 const fits=(text:string)=>left>trip.accuracy*SPEAK.doubt&&speed*(lasts(text)+SPEAK.spare)<=left;
 // The last words come with the arrival itself.
 const near=goal?undefined:turn.say_now,nowAt=near?Math.max(SPEAK.nowFrom+trip.accuracy*SPEAK.doubt,speed*Math.max(SPEAK.now,lasts(near)+2*SPEAK.spare)):0;
 const far=turn.say_ahead&&withDistance(turn.say_ahead,left),pace=Math.max(speed,SPEAK.pace),room=!!far&&left-pace*(lasts(far)+SPEAK.spare)>Math.max(nowAt,pace*SPEAK.now);
 const aheadAt=Math.max(SPEAK.aheadFrom,Math.min(SPEAK.aheadTo,speed*SPEAK.ahead));
 if(c.opening){
  // Near the first turn its own sentence is the first one. Farther away only the way to it is told, so that no turn is announced twice.
  const opened={...c,opening:false},first=trip.renewed!==null&&now-trip.renewed<SPEAK.news?COPY.trip.newRoute:'',announce=left<=aheadAt&&room;
  const whole=(first+' '+(announce?far:left>aheadAt?COPY.trip.onward.replace('{distance}',inWords(left)):'')).trim();
  if(muted)return quiet(opened);
  if(whole&&left-speed*(lasts(whole)+SPEAK.spare)>nowAt)return speak({text:whole,urgent:false,...about},{...opened,ahead:announce});
  if(first&&left>nowAt)return speak({text:first,urgent:false,...about},opened);
  if(!talks)c=opened;
 }
 // Muted: what is still ahead is said when the voice is back, so nothing is marked as said.
 if(muted)return quiet();
 if(near&&!c.now&&left<=nowAt){
  const text=fits(near)?near:turn.say_ahead&&fits(turn.say_ahead)?turn.say_ahead:null;
  const next=track.turns[c.turn+1],joined=!!next.say_ahead&&next.at-turn.at<=SPEAK.joined&&!!text?.includes(next.say_ahead);
  return text?speak({text,urgent:true,...about},{...c,ahead:true,now:true,joined}):quiet();
 }
 if(far&&room&&!c.ahead&&!c.now&&left<=aheadAt)return speak({text:far,urgent:false,...about},{...c,ahead:true});
 const behind=track.turns[c.turn-1];
 if(c.after&&behind.say_after){
  if(along-behind.at>SPEAK.passed||left<SPEAK.farNext)return quiet({...c,after:false});
  if(left-speed*lasts(behind.say_after)>aheadAt)return speak({text:behind.say_after,urgent:false,...about},{...c,after:false});
 }
 return quiet();
}
