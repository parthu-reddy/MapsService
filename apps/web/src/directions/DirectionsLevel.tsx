import {useEffect,useLayoutEffect,useMemo,useRef,useState,type PointerEvent} from 'react';
import {ArrowDown,ArrowUp,ArrowUpDown,GripVertical,Plus,X} from 'lucide-react';
import {Button,IconButton,Modal,SegmentedControl,Switch} from '@labouffe/ui';
import type {Map as MapGL} from 'maplibre-gl';
import {mapsIdentity} from '../auth-lifecycle';
import {Inspector} from '../LazyInspector';
import type {RouteSelection} from '../map/analyses';
import {checkRouteCapabilities,directionRequest,routeDistance,routeTime,type DirectionSet,type Mode,type RouteCapabilities} from '../map/directions';
import type {Endpoint,EndpointChoice} from '../map/discovery';
import type {ReleaseClient} from '../map/release';
import {SaveSelection} from '../map/SaveSelection';
import {SkeletonRows} from '../map/SkeletonRows';
import {keptStops} from '../places/forget';
import {usePrivateScope,useSession} from '../Session';
import {createCalculator,type RouteState} from './calculate';
import {dropIndex,failureHint,MODES,stopName,unavailableModes} from './options';
import {hintDone,hintWanted} from '../shell/hints';
import {RoadGaps,RouteCards} from './RouteCards';
import {StopField} from './StopField';
import {Steps} from './Steps';
import {addStop,dragged,emptyStops,MAX_STOPS,moveStop,removeStop,setStop,swapStops,typeStop,type StopRow} from './stops';
import {useRouteMap,useStopPins,type Step,type StopPin} from './useRouteMap';
import {COPY,LABEL} from '../shell/copy';
import {onlineTimeout} from '../online';
import type {useTrip} from '../navigate/useTrip';

type Props={map:MapGL|null;release?:ReleaseClient;routes?:RouteCapabilities;shown:boolean;suggest:boolean;endpointChoice?:EndpointChoice|null;
 locate:(signal:AbortSignal)=>Promise<[number,number]>;onSaved:(id:string)=>void;onSelection:(value:RouteSelection|null)=>void;
 navigation:ReturnType<typeof useTrip>};
const WAITING:RouteState={phase:'waiting',message:LABEL.chooseAStartAnd,request:null,result:null,retryable:false};
const DIMENSIONS=[LABEL.heightM,LABEL.widthM,LABEL.lengthM,LABEL.weightKg];
// The sheet drags by a finger on its content; a finger on a drag handle is the handle's.
const keepTouch=(event:Event)=>event.stopPropagation();

/** Choose where from and where to, and the route appears by itself. */
export function DirectionsLevel({map,release,routes,shown,suggest,endpointChoice,locate,onSaved,onSelection,navigation}:Props){
 const [rows,setRows]=useState<readonly StopRow[]>(emptyStops),[cleared,setCleared]=useState(0),[profile,setProfile]=useState<Mode>('car'),[ferry,setFerry]=useState(false);
 const [vehicle,setVehicle]=useState(['','','','']),[draft,setDraft]=useState(vehicle),[over,setOver]=useState<number|null>(null),[note,setNote]=useState(''),[hinting,setHinting]=useState(()=>hintWanted('drag-stop'));
 const endHint=()=>{if(hinting){hintDone('drag-stop');setHinting(false);}};
 const [route,setRoute]=useState(WAITING),[selected,setSelected]=useState(0),[step,setStep]=useState<Step>(null),[steps,setSteps]=useState(false);
 const [seen,setSeen]=useState(shown),[asked,setAsked]=useState<{caps?:RouteCapabilities;error?:string}>({}),[attempt,setAttempt]=useState(0);
 const {session}=useSession(),caps=routes??asked.caps,{result,request}=route,active=result?.routes[selected];
 const root=useRef<HTMLElement>(null),focus=useRef(''),drag=useRef<number|null>(null),calculator=useRef<ReturnType<typeof createCalculator>|null>(null);
 useEffect(()=>{if(shown)setSeen(true);},[shown]);
 // Without a release there is no startup document, so the capabilities are read when directions are first wanted.
 useEffect(()=>{
  if(routes||!seen)return;
  const abort=new AbortController(),started=performance.now(),run=crypto.randomUUID();
  const log=(error_kind:'capability_unavailable'|'deadline_exceeded')=>console.info(JSON.stringify({operation:'routing_workflow',stage:'capabilities',request_id:run,elapsed_ms:Math.round(performance.now()-started),error_kind}));
  const endTimer=onlineTimeout(()=>{log('deadline_exceeded');abort.abort();setAsked({error:COPY.route.timedOut});},8000);setAsked({});
  void (async()=>{
   try{const found=checkRouteCapabilities(await directionRequest<RouteCapabilities>('capabilities',abort.signal,undefined,release));if(!abort.signal.aborted)setAsked({caps:found});}
   catch(e){if(!abort.signal.aborted){log('capability_unavailable');setAsked({error:e instanceof Error?e.message:COPY.route.unavailable});}}
   finally{endTimer();}
  })();
  return ()=>{endTimer();abort.abort();};
 },[routes,seen,release,attempt]);
 function showRoute(next:RouteState){setRoute(next);setSelected(0);setStep(null);setSteps(false);}
 const calculate=(capabilities:RouteCapabilities)=>createCalculator({capabilities,onChange:showRoute,ask:(q,signal)=>directionRequest<DirectionSet>('directions',signal,q,release)});
 useEffect(()=>{if(!caps)return;calculator.current=calculate(caps);return ()=>{calculator.current?.stop();calculator.current=null;};},[caps,release]);
 useEffect(()=>{setNote('');if(seen)calculator.current?.plan({stops:rows,profile,ferry,vehicle});},[caps,release,seen,rows,profile,ferry,vehicle]);
 /** Drops this request and keeps the stops: the next change asks again. */
 function cancel(){if(!caps)return;calculator.current?.stop();calculator.current=calculate(caps);showRoute({...WAITING,message:COPY.route.cancelled});}
 useEffect(()=>onSelection(result&&request?{set:result,alternative:selected,request}:null),[result,selected]);
 useEffect(()=>{if(endpointChoice)setRows(old=>setStop(old,endpointChoice.destination?old.length-1:0,endpointChoice.endpoint));},[endpointChoice]);
 useLayoutEffect(()=>{if(focus.current){root.current?.querySelector<HTMLElement>(focus.current)?.focus();focus.current='';}});
 usePrivateScope({validate:async()=>{},clear:reason=>setRows(old=>keptStops(reason,old))},'saved_places');
 const rowID=(row:StopRow)=>cleared+':'+row.key;
 const at=(list:readonly StopRow[],key:number)=>list.findIndex(r=>r.key===key);
 const set=(key:number,endpoint:Endpoint)=>setRows(old=>setStop(old,at(old,key),endpoint));
 function choose(index:number){setSelected(index);setStep(null);}
 // Live navigation: a car, between two stops. The trip keeps its own route, so this level can calculate a new one meanwhile.
 const driving=!!navigation.trip,car=profile==='car'&&rows.length===2,[reading,setReading]=useState(false);
 /** Calculates again with the first stop at this place. False where there is no destination to go to. */
 function fromHere(point:[number,number]){
  if(!caps||!rows.at(-1)!.endpoint)return false;
  cancel();setRows(old=>setStop(old,0,{label:LABEL.yourLocation,id:'coordinate',point}));return true;
 }
 const again=useRef(fromHere);again.current=fromHere;
 function go(){if(active)void navigation.start(active,from=>again.current(from));}
 useEffect(()=>{
  if(!driving||!navigation.renewal?.asked)return;
  if(route.phase==='ready'&&route.result)navigation.renewed(route.result.routes[0]);else if(route.phase==='failed')navigation.notRenewed(route.message);
 },[route]);
 // What stopped a start was about the route that was shown then.
 useEffect(()=>{navigation.cancel();navigation.forget();},[active]);
 const drove=useRef(false);
 useEffect(()=>{if(drove.current&&!driving)root.current?.querySelector<HTMLElement>('.route-start')?.focus();drove.current=driving;},[driving]);
 useRouteMap(map,driving?null:result,selected,step,choose);
 const visible=(shown||!!result)&&!driving;
 const pins=useMemo(()=>!visible?[]:rows.flatMap((row,i):StopPin[]=>row.endpoint?[{key:rowID(row),name:stopName(i,rows.length),point:row.endpoint.point,
  tone:i===0?'customer':'destination',text:i===0||i===rows.length-1?'':String(i+1)}]:[]),[rows,visible,cleared]);
 useStopPins(map,pins,(key,point)=>{
  try{const row=rows.find(r=>rowID(r)===key),endpoint=dragged(point,row?.endpoint);if(row)set(row.key,endpoint);endHint();return true;}
  catch(e){setNote((e as Error).message);return false;}
 });
 function addOne(){const next=addStop(rows);focus.current='[data-stop="'+next[next.length-2].key+'"] input';setRows(next);}
 function dragOver(event:PointerEvent,from:number){
  const middles=[...root.current!.querySelectorAll('.route-stops>li')].map(li=>{const box=li.getBoundingClientRect();return box.top+box.height/2;});
  return dropIndex(middles,from,event.clientY);
 }
 const endDrag=()=>{drag.current=null;setOver(null);};
 function showStep(leg:number,index:number){
  setStep([leg,index]);const target=active?.legs[leg];
  // Not essential, so that reduced motion jumps there.
  if(map&&target)map.easeTo({center:target.coordinates[target.maneuvers[index].begin_shape_index],zoom:16,duration:800,essential:false});
 }
 const truck=profile==='truck',usable=(mode:string)=>!caps||caps.modes.some(m=>m.profile===mode&&m.available),missing=caps?unavailableModes(caps):'';
 const commit=()=>{if(draft.some((value,i)=>value!==vehicle[i]))setVehicle(draft);};
 const none=caps&&!caps.modes.some(m=>m.available);
 const message=note||(!caps&&seen?asked.error??LABEL.checkingRoutingAvailability:none?COPY.route.notReady
  :route.phase==='ready'?LABEL.directionsReady:route.phase==='failed'?[route.message,failureHint(route.message)].filter(Boolean).join(' '):route.message);
 const country=caps?.scope==='country_development',regional=caps?.scope==='regional_development';
 return <section ref={root} className="directions-panel" aria-label={LABEL.directions}>
  <div hidden={steps&&!!active}>
   <div className="stops">
    <ol className="route-stops" aria-label={LABEL.orderedStops}>{rows.map((row,i)=>{const n=i+1,name=stopName(i,rows.length);return <li key={rowID(row)} data-stop={row.key} data-over={over===i||undefined}>
     <button type="button" className="stop-handle" data-handle={row.key} aria-label={'Reorder stop '+n} ref={el=>{el?.addEventListener('touchstart',keepTouch);}}
      onPointerDown={e=>{if(e.button!==0)return;e.currentTarget.setPointerCapture(e.pointerId);drag.current=i;}}
      onPointerMove={e=>{if(drag.current!==null)setOver(dragOver(e,drag.current));}}
      onPointerUp={e=>{const from=drag.current;if(from===null)return;const to=dragOver(e,from);endDrag();setRows(old=>moveStop(old,from,to));}}
      onPointerCancel={endDrag}
      onKeyDown={e=>{if(e.key!=='ArrowUp'&&e.key!=='ArrowDown')return;e.preventDefault();focus.current='[data-handle="'+row.key+'"]';setRows(moveStop(rows,i,i+(e.key==='ArrowUp'?-1:1)));}}><GripVertical size={18} aria-hidden="true"/></button>
     <StopField name={name} row={row} map={map} release={release} suggest={suggest} locate={locate} onType={text=>setRows(old=>typeStop(old,at(old,row.key),text))} onSet={endpoint=>set(row.key,endpoint)}/>
     <div className="stop-tools">
      <IconButton surface="none" label={'Move stop '+n+' up'} disabled={i===0} onClick={()=>setRows(moveStop(rows,i,i-1))}><ArrowUp size={18}/></IconButton>
      <IconButton surface="none" label={'Move stop '+n+' down'} disabled={i===rows.length-1} onClick={()=>setRows(moveStop(rows,i,i+1))}><ArrowDown size={18}/></IconButton>
      <IconButton surface="none" label={'Remove stop '+n} disabled={rows.length===2} onClick={()=>setRows(removeStop(rows,i))}><X size={18}/></IconButton>
     </div>
    </li>;})}</ol>
    <div className="stop-actions">
     <IconButton surface="none" label={LABEL.swapStartAndDestination} onClick={()=>setRows(swapStops)}><ArrowUpDown size={20}/></IconButton>
     <button type="button" disabled={rows.length>=MAX_STOPS} onClick={addOne}><Plus size={16} aria-hidden="true"/> Add stop</button>
     <button type="button" onClick={()=>{setCleared(c=>c+1);setRows(emptyStops());}}>{LABEL.clearRoute}</button>
    </div>
   </div>
   <div role="group" aria-describedby={missing?'route-modes-missing':undefined}>
    <SegmentedControl label={LABEL.travelMode} value={profile} onChange={setProfile} options={MODES.map(m=>({...m,disabled:!usable(m.value)}))}/>
   </div>
   {missing&&<p id="route-modes-missing" className="search-secondary">{missing}</p>}
   <details><summary>{LABEL.moreOptions}</summary>
    <Switch label="Truck" checked={truck} disabled={!truck&&!usable('truck')} onChange={on=>setProfile(on?'truck':MODES.find(m=>usable(m.value))?.value??'car')}>Truck</Switch>
    {truck&&<fieldset><legend>{LABEL.truckDimensionsSiUnits}</legend>{DIMENSIONS.map((label,i)=><label key={label}>{label}<input aria-label={label} inputMode="decimal" maxLength={16} value={draft[i]}
      onChange={e=>setDraft(old=>old.map((v,j)=>i===j?e.target.value:v))} onBlur={commit} onKeyDown={e=>{if(e.key==='Enter')commit();}}/></label>)}</fieldset>}
    <label><input type="checkbox" checked={ferry} disabled={!caps?.ferry_exclusion} onChange={e=>setFerry(e.target.checked)}/>Exclude ferries</label>
   </details>
   <p role="status" aria-label={LABEL.directionsStatus} aria-live="polite">{message}</p>
   {!caps&&asked.error&&<button type="button" onClick={()=>setAttempt(n=>n+1)}>{LABEL.tryAgain}</button>}
   {route.phase==='calculating'&&<><SkeletonRows/><button type="button" onClick={cancel}>{LABEL.cancelDirections}</button></>}
   {route.phase==='failed'&&route.retryable&&<button type="button" onClick={()=>calculator.current?.retry()}>{LABEL.tryAgain}</button>}
   {active&&result&&<><RoadGaps route={active} names={rows.map((row,i)=>row.endpoint?.label.split(',')[0]??stopName(i,rows.length))}/>{hinting&&<p className="level-links"><span>{COPY.map.dragStop}</span><button type="button" onClick={endHint}>{LABEL.gotIt}</button></p>}<RouteCards routes={result.routes} selected={selected} onChoose={choose} onSteps={()=>setSteps(true)} starting={navigation.starting} onStart={car?()=>{if(hintWanted('first-trip'))setReading(true);else go();}:undefined}/>
    {navigation.starting&&<button type="button" onClick={navigation.cancel}>{LABEL.cancel}</button>}
    {navigation.problem&&<div className="trip-problem"><p role="alert">{navigation.problem.message}</p>{navigation.problem.retry&&<button type="button" onClick={go}>{LABEL.tryAgain}</button>}{navigation.problem.from&&<button type="button" onClick={()=>fromHere(navigation.problem!.from!)}>{LABEL.routeFromHere}</button>}</div>}
    <Modal open={reading} onClose={()=>setReading(false)} title={LABEL.beforeYouStart} size="sm"><div className="trip-words"><p><strong>{COPY.trip.safety}</strong></p><p>{COPY.trip.screen}</p><p>{COPY.trip.privacy}</p><p>{COPY.trip.kept}</p>
     <Button size="lg" fullWidth onClick={()=>{hintDone('first-trip');setReading(false);go();}}>{LABEL.startTrip}</Button><Button size="lg" fullWidth variant="secondary" onClick={()=>setReading(false)}>{LABEL.notNow}</Button></div></Modal><p aria-label={LABEL.selectedRouteSummary}>Route {selected+1} · {routeDistance(active.distance_m)} · {routeTime(active.duration_s)} · static-model estimate</p>
    {!release&&<SaveSelection key={(result.save_selection??result.id)+':'+selected} set={result} alternative={selected} onSaved={onSaved}/>}</>}
   {caps&&<details><summary>{LABEL.aboutTheseDirections}</summary>
    {rows.map((row,i)=>row.endpoint&&<p key={rowID(row)} aria-label={'Stop '+(i+1)+' source'}>{row.endpoint.label} · {row.endpoint.id}{row.endpoint.release&&<><br/>Search release: {row.endpoint.release}</>}</p>)}
    {(country||regional)&&<p>{country?'India development directions use the existing OSM extract. Source access is checked; complete coverage and road-law validation remain pending. Other routes are offered between two stops less than 50 km apart.':'Regional development directions show one verified route. Native alternatives are unavailable.'}</p>}
    {!none&&<p className="routing-disclosure">{country?'India development routing · static-model estimate. No live traffic. No timezone database. Complete legal and geographic validation pending.':regional?'Regional development routing · static-model time estimate. No live traffic. One verified route; stops keep their exact visit order.':'Synthetic routing preview · static-model time estimate. No live traffic. Alternatives are available for two stops; added stops keep their exact visit order.'}</p>}
    {active&&result&&<><div aria-label={LABEL.routeEndpointSnapping}>{active.legs.map((l,i)=><p key={i}>Leg {i+1}: requested {active.requested_locations[i].lon}, {active.requested_locations[i].lat} → {active.requested_locations[i+1].lon}, {active.requested_locations[i+1].lat}. Routed path starts {l.coordinates[0].join(', ')} and ends {l.coordinates.at(-1)!.join(', ')}.</p>)}</div>
     <details><summary>{LABEL.routeDataAndIdentity}</summary><p>Selected route: <output aria-label={LABEL.selectedRouteIdentity}>{active.id}</output></p><p>Graph: {active.graph_release}<br/>Profile: {active.profile_release}<br/>Coverage: {result.coverage_snapshot}</p><p>Exact directed walk retained for the selected path. Saving preserves this calculation and its ordered stops.</p></details></>}
   </details>}
  </div>
  {steps&&active&&<Steps later={!truck&&!car} route={active} step={step} onStep={showStep} onBack={()=>{setSteps(false);setStep(null);focus.current='.route-steps-open';}}>
   {result&&!release&&(!mapsIdentity||session?.authenticated&&result.road_inspection?.includes(selected))&&<Inspector label={LABEL.calculatedRouteRoadMetadata} key={'inspection:'+(result.save_selection??result.id)+':'+selected} target={result.save_selection?`routes/${result.save_selection}/${selected}`:null}/>}</Steps>}
 </section>;
}
