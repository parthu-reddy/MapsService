import {useEffect,useRef,useState} from 'react';
import {SearchField} from '@labouffe/ui';
import type {Map as MapGL} from 'maplibre-gl';
import {checkSearchPage,discoveryRequest,featureEndpoint,type Endpoint,type SearchPage,type SuggestPage} from '../map/discovery';
import {searchText} from '../map/asked';
import {LocationProblem} from '../map/location';
import {coordinate,RequestEpoch} from '../map/model';
import type {ReleaseClient} from '../map/release';
import {OptionRow} from '../search/OptionRow';
import {readings,type Reading} from '../search/readings';
import {recents,remember} from '../search/recents';
import {addressLine} from '../search/results';
import {NO_MATCHES,type Option} from '../search/choices';
import {createTypeahead,roughly} from '../search/typeahead';
import {placeOptions,stopOptions,type StopOption} from './options';
import type {StopRow} from './stops';
import {COPY,LABEL} from '../shell/copy';
import {onlineTimeout} from '../online';

type Props={name:string;row:StopRow;map:MapGL|null;release?:ReleaseClient;suggest:boolean;
 locate?:(signal:AbortSignal)=>Promise<[number,number]>;onType:(text:string)=>void;onSet:(endpoint:Endpoint)=>void};
const coordinateStop=(reading:Reading):Endpoint=>{const [lon,lat]=reading.query.slice(7).split(',');return {label:reading.label,id:'coordinate',point:coordinate(lon,lat)};};

/** The search field of one stop. What it offers and loads is its own, and ends with it. */
export function StopField({name,row,map,release,suggest,locate,onType,onSet}:Props){
 const [suggestions,setSuggestions]=useState<SuggestPage['suggestions']>([]),[found,setFound]=useState<Option[]>([]),[message,setMessage]=useState(''),[reopen,setReopen]=useState(0),[lost,setLost]=useState(false);
 const input=useRef<HTMLInputElement>(null),epoch=useRef(new RequestEpoch()),abort=useRef<AbortController|null>(null),timer=useRef<(()=>void)|undefined>(undefined),ahead=useRef<ReturnType<typeof createTypeahead>|null>(null);
 useEffect(()=>{
  const box=createTypeahead({available:suggest,ask:(params,signal)=>discoveryRequest<SuggestPage>('suggest',params,signal,release),onChange:state=>setSuggestions(state.items)});
  ahead.current=box;return()=>{box.stop();setSuggestions([]);};
 },[suggest,release]);
 function clear(text=''){const token=epoch.current.next();abort.current?.abort();timer.current?.();ahead.current?.stop();setSuggestions([]);setFound([]);setMessage(text);setLost(false);return token;}
 useEffect(()=>()=>{epoch.current.next();abort.current?.abort();timer.current?.();},[]);
 // A stop set from anywhere, a pin drag or another level, ends what this field was still waiting for.
 useEffect(()=>{if(row.endpoint)clear();},[row.endpoint]);
 // The package closes its list on Enter; an arrow opens it again on what Enter found.
 useEffect(()=>{if(reopen&&input.current===document.activeElement)input.current!.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowDown',bubbles:true}));},[reopen]);
 async function run(work:(signal:AbortSignal,current:()=>boolean)=>Promise<void>){
  const token=clear(LABEL.searching),c=new AbortController(),current=()=>epoch.current.current(token);abort.current=c;
  timer.current=onlineTimeout(()=>{if(current())clear(COPY.search.timedOut);},8000);
  try{await work(c.signal,current);}catch(e){if(current())setMessage(e instanceof Error?e.message:COPY.search.unavailable);}
  finally{if(current())timer.current?.();}
 }
 function place(id:string,label:string){
  onType(label);
  void run(async(signal,current)=>{
   const page=checkSearchPage(await discoveryRequest<SearchPage>('features/'+id,new URLSearchParams({lang:'en'}),signal,release));if(!current())return;
   const feature=page.features[0];
   if(page.features.length!==1||feature.id!==id)throw Error(COPY.search.resultChanged);
   const endpoint=featureEndpoint(feature,page.release);
   if(!endpoint){setMessage(COPY.search.noPoint);return;}
   remember({text:feature.label.text,place:{id,label:feature.label.text,secondary:addressLine(feature.address)}});
   setMessage('');onSet(endpoint);
  });
 }
 /** Asked again, the button stays while it waits, so that focus does too. */
 function here(again=false){
  const token=clear(COPY.location.waiting),c=new AbortController(),current=()=>epoch.current.current(token);abort.current=c;setLost(again);
  locate!(c.signal).then(point=>{if(current()){setMessage('');onSet({label:LABEL.yourLocation,id:'coordinate',point});}},(e:Error)=>{if(current()){setMessage(e.message);setLost(e instanceof LocationProblem&&e.retry);}});
 }
 function choose({choice,label}:StopOption){
  if(choice.type==='here')here();
  else if(choice.type==='place')place(choice.id,label);
  else if(choice.type==='coordinate'){clear();onSet(coordinateStop(choice.reading));}
  else if(choice.type==='recent'&&choice.recent.place)place(choice.recent.place.id,choice.recent.place.label);
 }
 function submit(text:string){
  const read=readings(text);
  if(read.length===1){clear();onSet(coordinateStop(read[0]));return;}
  if(read.length){setReopen(n=>n+1);return;}
  void run(async(signal,current)=>{
   const centre=suggest?map?.getCenter().wrap():undefined;
   const v=await discoveryRequest<any>('search',new URLSearchParams({q:searchText(text),limit:'5',lang:'en',...roughly(centre&&[centre.lng,centre.lat])}),signal,release);if(!current())return;
   if(v.kind==='pin'||v.kind==='postcode_observation'){setMessage(COPY.route.pinNoPoint);return;}
   const page=checkSearchPage(v);setFound(placeOptions(page.features));setMessage(page.features.length?COPY.search.pick:NO_MATCHES);setReopen(n=>n+1);
  });
 }
 function change(text:string){
  const next=text.slice(0,128),centre=map?.getCenter().wrap();
  clear();onType(next);ahead.current?.type(next,centre?[centre.lng,centre.lat]:null);
 }
 const options:StopOption[]=found.length?found:stopOptions(row.text,row.text?[]:recents(),suggestions,!!locate&&!!navigator.geolocation);
 return <div className="stop-field">
  <SearchField ref={input} className="search-box" label={name} placeholder={name} value={row.text} onChange={change} onSubmit={submit} optionsLabel={name+' suggestions'}
   onSelect={id=>{const option=options.find(o=>o.id===id);if(option)choose(option);}}
   options={options.map(o=>({id:o.id,group:o.group,content:<OptionRow option={o}/>}))}/>
  <p role="status" aria-label={name+' search'}>{message}</p>
  {lost&&<button type="button" onClick={()=>here(true)}>{LABEL.tryAgain}</button>}
 </div>;
}
