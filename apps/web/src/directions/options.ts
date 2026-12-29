import type {Direction,Maneuver,RouteCapabilities} from '../map/directions';
import type {SearchFeature,Suggestion} from '../map/discovery';
import type {Recent} from '../search/recents';
import {metres} from '../earth';
import {addressLine} from '../search/results';
import {searchOptions,type Option} from '../search/choices';
import {COPY,LABEL} from '../shell/copy';

export type StopOption=Option|{id:'here';group:undefined;label:string;secondary:string;mark:null;choice:{type:'here'}};
/** What a stop field offers: the device's own place in an empty field, then what search offers. A PIN has no exact point,
 * so it is never offered, and a recent search is offered only where it named a place. */
export function stopOptions(query:string,recent:readonly Recent[],suggestions:readonly Suggestion[],locate:boolean):StopOption[]{
 const found=searchOptions(query,recent.filter(entry=>entry.place),suggestions).filter(option=>option.choice.type!=='pin');
 return locate&&!query?[{id:'here',group:undefined,label:LABEL.yourLocation,secondary:LABEL.asksThisDeviceOnce,mark:null,choice:{type:'here'}},...found]:found;
}
export const placeOptions=(features:readonly SearchFeature[]):Option[]=>features.map(f=>({id:'place:'+f.id,group:LABEL.places,label:f.label.text,secondary:addressLine(f.address),mark:f.group??'',choice:{type:'place',id:f.id}}));
export const stopName=(index:number,count:number)=>index===0?LABEL.from:index===count-1?LABEL.to:'Stop '+(index+1);

const ARROWS:Record<string,[number,number]>={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
/** Where an arrow key puts a pin, in screen pixels, or null for any other key. */
export function keyMove({x,y}:{x:number;y:number},key:string,shift:boolean):{x:number;y:number}|null{
 const by=Object.hasOwn(ARROWS,key)?ARROWS[key]:null,step=shift?50:10;
 return by&&{x:x+by[0]*step,y:y+by[1]*step};
}
/** Where a dragged row lands: after every other row whose middle is above the pointer. */
export const dropIndex=(middles:readonly number[],from:number,y:number)=>middles.filter((middle,i)=>i!==from&&middle<y).length;

export const MODES=[{value:'car',label:LABEL.car},{value:'bicycle',label:LABEL.bike},{value:'pedestrian',label:LABEL.walk}] as const;
const and=(names:string[])=>names.length>1?names.slice(0,-1).join(', ')+' and '+names.at(-1):names[0];
/** Which travel modes cannot be used here and why, as one line; empty where all can. */
export function unavailableModes(capabilities:RouteCapabilities):string{
 const reasons=new Map<string,string[]>();
 for(const {value,label} of [...MODES,{value:'truck',label:'Truck'}]){
  const mode=capabilities.modes.find(m=>m.profile===value);
  if(mode?.available)continue;
  const why=mode?.reason?mode.reason.toLowerCase().replace(/_/g,' '):'not offered here';
  reasons.set(why,[...reasons.get(why)??[],label]);
 }
 return [...reasons].map(([why,names])=>and(names)+(names.length>1?' are':' is')+' unavailable: '+why+'.').join(' ');
}
/** The street names a step's instruction does not already say. */
export const stepStreets=(maneuver:Maneuver)=>maneuver.street_names.filter(name=>!maneuver.instruction.includes(name)).join(', ');
export const lineFeatures=(routes:readonly Direction[],selected:number)=>routes.flatMap((route,i)=>route.legs.map(leg=>(
 {type:'Feature' as const,properties:{selected:i===selected,route_id:route.id},geometry:{type:'LineString' as const,coordinates:leg.coordinates}})));
// The ordinary search takes any road within 50 metres of a stop, and that gap needs no word.
const BESIDE_M=60;
export type RoadGap={stop:number;metres:number;text:string;line:[number,number][]};
/** The stops that this route does not reach, each with the straight line from the stop to where the route is. */
export function roadGaps(route:Direction):RoadGap[]{
 const last=route.legs.length;
 return route.requested_locations.flatMap(({lon,lat},stop)=>{
  const at:[number,number]=[lon,lat],road=stop<last?route.legs[stop].coordinates[0]:route.legs[last-1].coordinates.at(-1)!,away=metres(at,road);
  return away>BESIDE_M?[{stop,metres:away,text:stop===0?LABEL.startsAway:stop===last?LABEL.endsAway:LABEL.passesAway,line:[at,road]}]:[];
 });
}
/** A failure about reaching a road can be answered by moving a pin. */
export const failureHint=(message:string)=>message===COPY.route.offRoad||message===COPY.route.blocked?COPY.route.dragHint:'';
