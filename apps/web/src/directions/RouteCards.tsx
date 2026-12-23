import {routeDistance,routeTime,type Direction} from '../map/directions';

/** The routes of one answer, to choose between. The steps of the chosen one open from its card. */
export function RouteCards({routes,selected,onChoose,onSteps}:{routes:readonly Direction[];selected:number;onChoose:(index:number)=>void;onSteps:()=>void}){
 return <fieldset className="route-choices"><legend>Route choices</legend>{routes.map((r,i)=><div key={r.id} className="route-card" data-selected={selected===i||undefined}>
  <label><input type="radio" name="route-choice" checked={selected===i} onChange={()=>onChoose(i)} aria-label={'Route '+(i+1)+' · '+routeDistance(r.distance_m)+' · '+routeTime(r.duration_s)} aria-describedby={'route-about-'+i}/>
   <span className="route-time">{routeTime(r.duration_s)}</span><span>{routeDistance(r.distance_m)}</span>
   <span className="route-about" id={'route-about-'+i}>{r.summary.via.length>0&&<span>via {r.summary.via.join(', ')}</span>}<span>Typical time · no live traffic</span></span></label>
  {selected===i&&<button type="button" className="route-steps-open" onClick={onSteps}>Steps</button>}
 </div>)}</fieldset>;
}
