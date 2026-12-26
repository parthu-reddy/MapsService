import {useEffect,useRef,type KeyboardEvent,type ReactNode} from 'react';
import {routeDistance,routeTime,type Direction} from '../map/directions';
import {stepStreets} from './options';
import {stepText,TURN_ICONS} from './turns';
import type {Step} from './useRouteMap';
import {COPY,LABEL} from '../shell/copy';

/** The turns of the selected route, leg by leg, and below them what belongs to its roads. A step shows itself on the map; arrows walk from one to the next. */
export function Steps({route,step,onStep,onBack,later,children}:{children?:ReactNode;/** Live navigation does not know this kind of trip yet. */later:boolean;route:Direction;step:Step;onStep:(leg:number,index:number)=>void;onBack:()=>void}){
 const back=useRef<HTMLButtonElement>(null);
 useEffect(()=>back.current?.focus(),[]);
 function walk(event:KeyboardEvent<HTMLDivElement>){
  if(event.key!=='ArrowDown'&&event.key!=='ArrowUp'||event.altKey||event.ctrlKey||event.metaKey)return;
  const all=[...event.currentTarget.querySelectorAll<HTMLButtonElement>('li button')],at=all.indexOf(event.target as HTMLButtonElement);if(at<0)return;
  event.preventDefault();const next=all[at+(event.key==='ArrowDown'?1:-1)];next?.focus();next?.click();
 }
 return <div className="route-steps">
  <button type="button" ref={back} onClick={onBack}>{LABEL.backToRoutes}</button>
  {later&&<p className="search-secondary">{COPY.trip.later}</p>}
  <div aria-label={LABEL.selectedRouteInstructions} onKeyDown={walk}>{route.legs.map((leg,i)=><section key={i}><h3>Leg {i+1} · stop {i+1} to {i+2}</h3><ol>{leg.maneuvers.map((m,j)=>{
   const Icon=TURN_ICONS[m.type],streets=stepStreets(m);
   return <li key={j}><button type="button" aria-pressed={step?.[0]===i&&step[1]===j} onClick={()=>onStep(i,j)}><Icon size={20} aria-hidden="true"/>
    <span className="search-line"><span>{stepText(m,route.profile,route.maneuver_modes[i][j].travel_mode)}</span>{streets&&<span className="search-secondary">{streets}</span>}<span className="search-secondary">{routeDistance(m.distance_m)} · {routeTime(m.duration_s)}</span></span></button></li>;})}</ol></section>)}</div>
  {children}
 </div>;
}
