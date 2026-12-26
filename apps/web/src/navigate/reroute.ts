import {metres} from '../search/results';
import {awayFrom,type Track} from './progress';
import type {Trip} from './trip';

/** Every number here is the plan's first guess until real drives set it, as in LIMITS (progress.ts) for leaving the route. */
export const REROUTE={
 /** Off the route for this long (ms) before a new one is asked for. In the replay a false "off the route" is over after 2 s. */
 sure:4000,
 /** A position less sure (m) or older (ms) than this asks for nothing. */
 good:50,fresh:3000,
 /** Slower than this (m/s) the car stands. Where the device gives no speed, it has to be this far (m) from where it was. */
 moving:2,moved:30,
 /** From this speed (m/s) the direction is sent too. */
 directed:3,
 /** A trip can start beside its route. It has left it only from farther than this (m). */
 beside:100,
 /** The least time (ms) between two requests, whatever happens. */
 every:15000,
 /** The waits after the first and the second failure. After one more the page stops and waits for a press. */
 waits:[15000,30000],
 /** The longest a request may take (ms). */
 limit:12000,
 /** A new route is taken only when the car is this near (m) to its first `start` metres. */
 near:60,start:500,
} as const;

/** How far the page is with a new route. `off` is since when and where the car is off the route; `id` names the latest request, `asked` when it went out,
 * and `wait` how long after that the next one may. `last` is where the car was then. `plain` leaves the direction out, after a refusal that it may have caused. `reload` lasts for the rest of the trip. */
export type Reroute={state:'idle'|'asking'|'stopped';off:{since:number;point:[number,number]}|null;id:number;asked:number|null;wait:number;
 last:[number,number]|null;heading:number|null;failures:number;plain:boolean;pressed:boolean;reload:boolean};
/** The page has to be loaded again before any route can come: more requests would all be refused. */
const RELOAD=['RELEASE_RELOAD_REQUIRED','RELEASE_MISMATCH','RELEASE_CONTEXT_MISMATCH'];
/** Refusals that another direction, or none, may change. */
const DIRECTED=['NO_ROUTE','ROUTE_ACCESS_REJECTED','PATH_VERIFICATION_UNAVAILABLE'];

export const newReroute=():Reroute=>({state:'idle',off:null,id:0,asked:null,wait:REROUTE.every,last:null,heading:null,failures:0,plain:false,pressed:false,reload:false});
/** An answer to a request that is no longer `asking` comes to nothing. The time of the request still counts. */
const dropped=(r:Reroute):Reroute=>r.state==='asking'?{...r,state:'idle'}:r;

/** What the page does after each change of the trip. It asks when the answer is `asking` with a new `id`, and takes a request back when it no longer is. */
export function watchTrip(r:Reroute,trip:Trip,now:number,online:boolean):Reroute{
 const {place,phase}=trip;
 // Back on the route, on a new one, or over: this time off the route is forgotten, but not when the last request went out.
 if(trip.ended||phase==='following')return r.off||r.state!=='idle'||r.failures?{...newReroute(),id:r.id,asked:r.asked,wait:r.wait,reload:r.reload}:r;
 if(phase==='paused')return r.off||r.state==='asking'?{...dropped(r),off:null}:r;
 // After a time without positions, the first ones are not trusted at once. A request under way goes on.
 if(phase!=='off_route'||!place)return r.off?{...r,off:null}:r;
 const next=r.off?r:{...r,off:{since:now,point:place.point}};
 if(!online)return dropped(next);
 if(next.state!=='idle'||next.reload||next.asked!==null&&now-next.asked<next.wait)return next;
 if(trip.accuracy>REROUTE.good||now-place.time>REROUTE.fresh||place.returns>0)return next;
 const sure=now-next.off!.since>=REROUTE.sure&&(trip.joined||place.away>REROUTE.beside);
 const moving=trip.speed!==null?trip.speed>=REROUTE.moving:metres(next.last??next.off!.point,place.point)>=Math.max(REROUTE.moved,2*trip.accuracy);
 if(!next.pressed&&!(sure&&moving))return next;
 const heading=!next.plain&&place.bearing!==null&&(trip.speed??0)>=REROUTE.directed?Math.round(place.bearing)%360:null;
 return {...next,state:'asking',id:next.id+1,asked:now,wait:REROUTE.every,last:place.point,heading,pressed:false};
}
/** Whether a new route still begins where the car is. */
export const stillThere=(trip:Trip,track:Track)=>trip.phase==='off_route'&&!!trip.place&&awayFrom(track,trip.place.point,REROUTE.start)<=REROUTE.near;
/** A route came. One that came too late is not taken, and the next request waits its time. */
export const answered=(r:Reroute,taken:boolean):Reroute=>({...dropped(r),off:taken?null:r.off,failures:0,plain:false});
/** No route came. `after` is how many seconds the service wants to be left alone. */
export function failed(r:Reroute,code:string,after=0):Reroute{
 const failures=r.failures+1,over=failures>REROUTE.waits.length;
 return {...r,state:over?'stopped':'idle',failures,reload:RELOAD.includes(code),plain:DIRECTED.includes(code),wait:Math.max(over?REROUTE.every:REROUTE.waits[failures-1],after*1000)};
}
/** The press on Try again: one more request, as soon as the time for it has come. */
export const pressAgain=(r:Reroute):Reroute=>r.state==='stopped'?{...r,state:'idle',failures:REROUTE.waits.length,pressed:true}:r;
