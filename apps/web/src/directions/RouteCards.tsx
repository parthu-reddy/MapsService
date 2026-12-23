import {routeDistance,routeTime,type Direction} from '../map/directions';
import {LABEL} from '../shell/copy';

/** The routes of one answer, to choose between. The steps of the chosen one open from its card. */
export function RouteCards({routes,selected,onChoose,onSteps}:{routes:readonly Direction[];selected:number;onChoose:(index:number)=>void;onSteps:()=>void}){
 return <fieldset className="route-choices"><legend>{LABEL.routeChoices}</legend>{routes.map((r,i)=><div key={r.id} className="route-card" data-selected={selected===i||undefined}>
  <label><input type="radio" name="route-choice" checked={selected===i} onChange={()=>onChoose(i)} aria-label={'Route '+(i+1)+' · '+routeDistance(r.distance_m)+' · '+routeTime(r.duration_s)} aria-describedby={'route-about-'+i}/>
   <span className="route-time">{routeTime(r.duration_s)}</span><span>{routeDistance(r.distance_m)}</span>
   <span className="route-about" id={'route-about-'+i}>{r.summary.via.length>0&&<span>via {r.summary.via.join(', ')}</span>}<span>{LABEL.typicalTimeNoLive}</span></span></label>
  {selected===i&&<button type="button" className="route-steps-open" onClick={onSteps}>{LABEL.steps}</button>}
 </div>)}</fieldset>;
}
