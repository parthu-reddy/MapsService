import {useEffect,useId,useRef,useState,type ReactNode} from 'react';
import {Flag,LocateFixed,Route as Whole,Volume2,VolumeX} from 'lucide-react';
import {Button,IconButton} from '@labouffe/ui';
import type {Map as MapGL} from 'maplibre-gl';
import {routeDistance,routeTime} from '../map/directions';
import {TURN_ICONS} from '../directions/turns';
import {offline} from '../online';
import {COPY,LABEL} from '../shell/copy';
import {remaining,type Turn} from './progress';
import {sayNow,turnDistance,type Said} from './trip';
import {useTripCamera,useTripLines} from './useTripCamera';
import type {useTrip} from './useTrip';
import './driving.css';

/** Two turns nearer to each other (m) than this are shown together. */
const THEN_M=200;
/** How long (ms) a new route is said to be new. */
const NEW_MS=6000;
type Running=ReturnType<typeof useTrip>&{trip:NonNullable<ReturnType<typeof useTrip>['trip']>};
const goal=(turn:Turn)=>turn.type.startsWith('destination');
/** The few words of a turn to read at a glance: where it goes, or the whole instruction where the road has no name. */
const words=(turn:Turn)=>goal(turn)?LABEL.yourDestination:(turn.roundabout_exit_count?'Exit '+turn.roundabout_exit_count+(turn.street_names[0]?' · ':''):'')+(turn.street_names[0]??(turn.roundabout_exit_count?'':turn.instruction));
const spoken=(turn:Turn,m:number)=>{const far=turnDistance(m),what=goal(turn)?LABEL.yourDestination+'.':turn.instruction;return far?'In '+far+': '+what:what;};
const clock=(seconds:number)=>new Date(Date.now()+seconds*1000).toLocaleTimeString([],{hour:'numeric',minute:'2-digit'});

/** A question over the driving view. It takes the focus, and going on is the first answer. */
function Question({text,onStay,onEnd}:{text:string;onStay:()=>void;onEnd:()=>void}){
 const id=useId(),stay=useRef<HTMLDivElement>(null);
 useEffect(()=>stay.current?.querySelector('button')?.focus(),[]);
 return <div className="drive-question" role="alertdialog" aria-modal="true" aria-labelledby={id} ref={stay} onKeyDown={event=>{if(event.key==='Escape'){event.stopPropagation();onStay();}}}><p id={id}>{text}</p>
  <Button size="lg" style={BIG} onClick={onStay}>{LABEL.goOn}</Button><Button size="lg" style={BIG} variant="secondary" onClick={onEnd}>{LABEL.endTrip}</Button></div>;
}

/** The shared button sets its own size, for a phone held still. In a car it is larger, and its text grows with the reader's. */
const BIG={minHeight:52,fontSize:'1.0625rem'};
/** The whole page while a trip runs: the next turn above, the map, and what is left below. Nothing here needs typing. */
export function DrivingView({map,running}:{map:MapGL|null;running:Running}){
 const {trip,reroute}=running,{track,place,phase}=trip,view=useRef<HTMLElement>(null),said=useRef<Said>(null);
 const [list,setList]=useState(false),[aloud,setAloud]=useState('');
 useTripLines(map,trip);const {free,recentre,overview}=useTripCamera(map,trip,view);
 useEffect(()=>view.current?.focus({preventScroll:true}),[]);
 const next=Math.min(place?.turn??1,track.turns.length-1),turn=track.turns[next],after=track.turns[next+1];
 const far=Math.max(0,turn.at-(place?.along??0)),left=remaining(track,place?.along??0),guiding=phase==='following';
 useEffect(()=>{said.current=null;},[track]);
 useEffect(()=>{if(!guiding)return;const now=sayNow(said.current,next,far);if(now!==said.current){said.current=now;setAloud((renewed?COPY.trip.newRoute+' ':'')+spoken(turn,far));}},[place,guiding]);
 const over=trip.ended!==null,question=!over&&(running.leaving||trip.asking!==null),Icon=TURN_ICONS[turn.type];
 // Said while it is new: the route under the car is another one now.
 const renewed=trip.renewed!==null&&trip.heard-trip.renewed<NEW_MS,looking=reroute.reload?COPY.trip.reload:reroute.state==='stopped'?COPY.trip.noRoute:offline()?COPY.trip.offline:reroute.state==='asking'||reroute.pressed?COPY.trip.renewing:reroute.failures?COPY.trip.notYet:null;
 let banner:ReactNode;
 if(over)banner=<div className="drive-turn" role="status">{trip.ended==='arrived'&&<Flag size={44} aria-hidden="true"/>}<div><strong className="drive-state">{trip.ended==='arrived'?COPY.trip.arrived:trip.ended==='refused'?COPY.trip.refused:COPY.trip.idle}</strong><span>{COPY.trip.arrivedNote}</span></div></div>;
 else if(guiding){const Then=after&&TURN_ICONS[after.type];banner=<button type="button" className="drive-turns" aria-expanded={list} onClick={()=>setList(open=>!open)}>
   <span className="drive-turn"><Icon size={52} aria-hidden="true"/><span><span className="drive-far">{turnDistance(far)||LABEL.now}</span><span className="drive-street">{words(turn)}</span></span></span>
   {renewed&&<span className="drive-new">{COPY.trip.newRoute}</span>}
   {after&&after.at-turn.at<=THEN_M&&<span className="drive-then">{LABEL.then} <Then size={22} aria-hidden="true"/> {words(after)}</span>}
   <span className="visually-hidden">{LABEL.allTurns}</span></button>;}
 else banner=<div><div role="status"><strong className="drive-state">{phase==='off_route'?trip.joined?COPY.trip.offRoute:COPY.trip.toRoute:COPY.trip.waiting}</strong>
   {phase==='paused'&&<span>{COPY.trip.paused}</span>}{phase==='off_route'&&!trip.joined&&place&&<span>{routeDistance(place.away)}</span>}
   {phase!=='off_route'&&place&&<span className="drive-last">Next: {words(turn)}</span>}{phase==='off_route'&&looking&&<span>{looking}</span>}</div>
   {phase==='off_route'&&reroute.state==='stopped'&&<Button size="lg" style={BIG} variant="secondary" onClick={running.tryAgain}>{LABEL.tryAgain}</Button>}</div>;
 return <section className="driving" ref={view} tabIndex={-1} aria-label={LABEL.drivingView} data-phase={phase}>
  <div className="drive-banner" inert={question}>{banner}</div>
  {list&&guiding&&<ol className="drive-list" aria-label={LABEL.turnsAhead} tabIndex={0} inert={question}>{track.turns.slice(next).map((t,i)=>{const Mark=TURN_ICONS[t.type];return <li key={next+i}><Mark size={24} aria-hidden="true"/><span>{goal(t)?LABEL.yourDestination:t.instruction}<small>{turnDistance(t.at-(place?.along??0))||LABEL.now}</small></span></li>;})}</ol>}
  <p className="visually-hidden" aria-live="polite" aria-atomic="true">{guiding?aloud:''}</p>
  {!over&&<div className="drive-side" inert={question}>
   {!(list&&guiding)&&<>{free&&<Button style={BIG} variant="secondary" icon={<LocateFixed size={22} aria-hidden="true"/>} onClick={recentre}>{LABEL.recentre}</Button>}
   <IconButton label={LABEL.wholeRoute} onClick={overview}><Whole size={24}/></IconButton></>}
   {running.voice==='on'?<IconButton label={LABEL.mute} onClick={running.toggleVoice}><Volume2 size={24}/></IconButton>
    :running.voice!=='none'&&<Button style={BIG} variant="secondary" icon={<VolumeX size={22} aria-hidden="true"/>} onClick={running.toggleVoice}>{LABEL.voiceOn}</Button>}</div>}
  <div className="drive-bar" inert={question}>
   {over?<div/>:<div><strong><small>{LABEL.about}</small> {clock(left.seconds)}</strong><span>{routeTime(left.seconds)} · {turnDistance(left.metres)||'0 m'}</span><span className="drive-note">{COPY.trip.estimate}</span>{!running.awake&&<span className="drive-note">{COPY.trip.asleep}</span>}{running.voice==='none'&&<span className="drive-note">{COPY.trip.noVoice}</span>}</div>}
   {over?<Button size="lg" style={BIG} onClick={running.close}>{LABEL.done}</Button>:<Button size="lg" style={BIG} variant="danger" onClick={running.end}>{LABEL.endTrip}</Button>}
  </div>
  {question&&<Question text={running.leaving?LABEL.leaveTrip:LABEL.stillThere} onStay={()=>{running.stay();view.current?.focus({preventScroll:true});}} onEnd={running.end}/>}
 </section>;
}
