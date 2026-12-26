import {Navigation} from 'lucide-react';
import {routeDistance,routeTime,type Direction} from '../map/directions';
import {LABEL} from '../shell/copy';
import {roadGaps} from './options';

/** Where the route cannot reach a stop itself, as in the middle of a park, how far from it the route starts or ends. */
export function RoadGaps({route,names}:{route:Direction;names:readonly string[]}){
 const gaps=roadGaps(route);
 return gaps.length?<ul className="route-gaps" aria-label={LABEL.awayFromStops}>{gaps.map(gap=><li key={gap.stop}>{gap.text}, {routeDistance(gap.metres)} from {names[gap.stop]}.</li>)}</ul>:null;
}

/** The routes of one answer, to choose between. The steps of the chosen one open from its card. */
export function RouteCards({routes,selected,onChoose,onSteps,onStart,starting}:{routes:readonly Direction[];selected:number;onChoose:(index:number)=>void;onSteps:()=>void;
 /** Not given where live navigation is not offered. */
 onStart?:()=>void;starting:boolean}){
 return <fieldset className="route-choices"><legend>{LABEL.routeChoices}</legend>{routes.map((r,i)=><div key={r.id} className="route-card" data-selected={selected===i||undefined}>
  <label><input type="radio" name="route-choice" checked={selected===i} onChange={()=>onChoose(i)} aria-label={'Route '+(i+1)+' · '+routeDistance(r.distance_m)+' · '+routeTime(r.duration_s)} aria-describedby={'route-about-'+i}/>
   <span className="route-time">{routeTime(r.duration_s)}</span><span>{routeDistance(r.distance_m)}</span>
   <span className="route-about" id={'route-about-'+i}>{r.summary.via.length>0&&<span>via {r.summary.via.join(', ')}</span>}<span>{LABEL.typicalTimeNoLive}</span></span></label>
  {selected===i&&<div className="route-acts">{onStart&&<button type="button" className="route-start" disabled={starting} onClick={onStart}><Navigation size={18} aria-hidden="true"/>{starting?LABEL.findingYou:LABEL.startTrip}<small>{LABEL.beta}</small></button>}
   <button type="button" className="route-steps-open" onClick={onSteps}>{LABEL.steps}</button></div>}
 </div>)}</fieldset>;
}
