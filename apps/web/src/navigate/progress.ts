import {EARTH_RADIUS_M} from '../earth';
import type {Direction,Maneuver} from '../map/directions';
import {metres} from '../search/results';

/** One position of the car. `heading` and `speed` are null where the device does not say. `time` is in ms. */
export type Reading={point:[number,number];accuracy:number;heading:number|null;speed:number|null;time:number};
export type Turn=Maneuver&{at:number;end:number};
/** A route measured along its own shape: `at[i]` is how far point `i` is from the start, in metres. */
export type Track={points:readonly [number,number][];at:Float64Array;length:number;turns:Turn[]};
/** Where the car is. `along` is the last place on the route and stays while the car is off it; `turn` is the next one. */
export type Place={along:number;turn:number;point:[number,number];bearing:number|null;left:boolean;away:number;time:number;strays:number;strayed:number;returns:number};

/** Every number here is a first guess until the replayed drives (scripts/navigate/replay.mjs) and real drives set it. */
export const LIMITS={
 /** A position less sure than this moves nothing. */
 roughest:100,
 /** How far from the road still counts as on it: this, or `perAccuracy` times the accuracy, at most `farthest`. */
 near:40,perAccuracy:2.5,farthest:100,
 /** What is looked at: this far behind the last place, and this far ahead or as far as `fastest` (m/s) could have gone. */
 behind:50,ahead:500,fastest:40,
 /** Under this speed (m/s) the direction is not reliable. Over it, the road must point within `turned` degrees of it. */
 moving:2,turned:60,
 /** Off the route after this many positions in a row over this many ms, and back on it after `returns` in a row. */
 strays:3,straying:5000,returns:2,
 /** A turn is behind the car this far past it. */
 passed:10,
 /** Metres before the end that count as there: while driving, and when stopped with every turn made. */
 arrive:30,arriveSlowly:50,
} as const;
/** What a metre of difference from the expected place counts against a metre away from the road. */
const JUMP=.05;
/** How far a new position moves the place that the speed foretells. */
const TRUST=.4;
const RAD=Math.PI/180,DEGREE=EARTH_RADIUS_M*RAD;

export function trackOf(route:Direction):Track{
 const leg=route.legs[0],points=leg.coordinates,at=new Float64Array(points.length);
 for(let i=1;i<points.length;i++)at[i]=at[i-1]+metres(points[i-1],points[i]);
 return {points,at,length:at[at.length-1],turns:leg.maneuvers.map(m=>({...m,at:at[m.begin_shape_index],end:at[m.end_shape_index]}))};
}
/** The segment that holds `along`: the first point of it. */
function segmentAt({at}:Track,along:number):number{
 let low=0,high=at.length-2;
 while(low<high){const middle=(low+high+1)>>1;if(at[middle]<=along)low=middle;else high=middle-1;}
 return Math.max(0,low);
}
const bearingOf=(track:Track,i:number)=>{
 const [a,b]=[track.points[i],track.points[i+1]];
 return (Math.atan2((b[0]-a[0])*Math.cos(a[1]*RAD),b[1]-a[1])/RAD+360)%360;
};
export const angleBetween=(a:number,b:number)=>Math.abs(((a-b)%360+540)%360-180);
export function pointAt(track:Track,along:number):{point:[number,number];bearing:number}{
 const i=segmentAt(track,along),[a,b]=[track.points[i],track.points[i+1]],long=track.at[i+1]-track.at[i];
 const share=long>0?Math.min(1,Math.max(0,(along-track.at[i])/long)):0;
 return {point:[a[0]+(b[0]-a[0])*share,a[1]+(b[1]-a[1])*share],bearing:bearingOf(track,i)};
}
type Found={along:number;away:number};
/** The best place for a position between `from` and `to` metres: near, and not far from the expected place. `near` is null when no
 * road there is close enough and points the right way; `away` is the distance to the nearest road of all. */
function look(track:Track,reading:Reading,from:number,to:number,expected:number,range:number):{near:Found|null;away:number}{
 const {points,at}=track,[lon,lat]=reading.point,across=DEGREE*Math.cos(lat*RAD),sure=reading.heading!==null&&(reading.speed??0)>=LIMITS.moving;
 let near:Found|null=null,best=Infinity,away=Infinity;
 for(let i=segmentAt(track,from);i<points.length-1&&at[i]<=to;i++){
  const long=at[i+1]-at[i];if(long===0)continue;
  const ax=(points[i][0]-lon)*across,ay=(points[i][1]-lat)*DEGREE,bx=(points[i+1][0]-lon)*across-ax,by=(points[i+1][1]-lat)*DEGREE-ay;
  const share=Math.min(1,Math.max(0,-(ax*bx+ay*by)/(bx*bx+by*by))),distance=Math.hypot(ax+bx*share,ay+by*share);
  if(distance<away)away=distance;
  if(distance>range)continue;
  const along=at[i]+long*share,score=distance+JUMP*Math.abs(along-expected);
  if(score>=best||along<from||along>to||sure&&angleBetween(bearingOf(track,i),reading.heading!)>LIMITS.turned)continue;
  best=score;near={along,away:distance};
 }
 return {near,away};
}
/** The first turn still ahead of `along`. Two turns close together each get half of the way between them. */
function turnAfter({turns}:Track,along:number,from=1):number{
 let i=Math.max(1,from);
 while(i<turns.length-1&&along>=turns[i].at+Math.min(LIMITS.passed,(turns[i+1].at-turns[i].at)/2))i++;
 return i;
}
/** How far a position is from the route, or from its first `to` metres. */
export const awayFrom=(track:Track,point:[number,number],to=track.length)=>look(track,{point,accuracy:0,heading:null,speed:null,time:0},0,to,0,0).away;

/** The place after one more position, or the same place where the position says too little. */
export function advance(track:Track,last:Place|null,reading:Reading):Place|null{
 if(reading.accuracy>LIMITS.roughest)return last;
 const range=Math.max(LIMITS.near,Math.min(LIMITS.farthest,LIMITS.perAccuracy*reading.accuracy));
 const known=last&&!last.left,seconds=last?Math.max(0,reading.time-last.time)/1000:0;
 // Only a car on the route is somewhere near its last place. One that left it can come back anywhere.
 const expected=known?last.along+(reading.speed??0)*seconds:last?.along??0;
 const {near,away}=known?look(track,reading,Math.max(0,last.along-LIMITS.behind),last.along+Math.max(LIMITS.ahead,LIMITS.fastest*seconds),expected,range)
  :look(track,reading,0,track.length,expected,range);
 const raw={point:reading.point,bearing:reading.heading,away,time:reading.time};
 if(!near){
  const strays=(last?.strays??0)+1,strayed=last?.strays?last.strayed:reading.time;
  const left=!last||last.left||strays>=LIMITS.strays&&reading.time-strayed>=LIMITS.straying;
  // Until it is sure, the last place stays: one bad position changes nothing.
  return left||!last?{along:last?.along??0,turn:last?.turn??1,...raw,left,strays,strayed,returns:0}:{...last,strays,strayed,time:reading.time};
 }
 if(last?.left){
  const returns=last.returns+1;
  if(returns<LIMITS.returns)return {...last,...raw,returns};
 }
 // Where the speed is known, a jump of the position is smoothed; a long one is a gap that has ended.
 const smooth=known&&reading.speed!==null&&Math.abs(near.along-expected)<100;
 const along=smooth?Math.min(track.length,Math.max(0,expected+TRUST*(near.along-expected))):near.along,on=pointAt(track,along);
 return {along,turn:turnAfter(track,along,known?last.turn:1),...on,left:false,away:near.away,time:reading.time,strays:0,strayed:0,returns:0};
}
/** Metres and seconds to the end. The time is the typical time of the turns not reached, and the share of the present one. */
export function remaining(track:Track,along:number):{metres:number;seconds:number}{
 let seconds=0;
 for(const turn of track.turns)if(turn.end>along)seconds+=turn.duration_s*(turn.at>=along?1:(turn.end-along)/(turn.end-turn.at));
 return {metres:Math.max(0,track.length-along),seconds};
}
/** At the end: close to it, or stopped a little before it with every turn made. */
export function arrived(track:Track,place:Place,slow:boolean):boolean{
 const left=track.length-place.along;
 return !place.left&&(left<=LIMITS.arrive||slow&&left<=LIMITS.arriveSlowly&&place.turn===track.turns.length-1);
}
