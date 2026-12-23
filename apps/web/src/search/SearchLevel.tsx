import {useEffect,useMemo,useRef,useState} from 'react';
import {Search} from 'lucide-react';
import {Chip,ChipRow,IconButton,SearchField} from '@labouffe/ui';
import type {Map as MapGL} from 'maplibre-gl';
import {checkCountryPostcodeObservation,checkSearchPage,coordinateEndpoint,discoveryRequest,searchText,type Endpoint,type EndpointChoice,type SearchFeature,type SearchPage,type SuggestPage} from '../map/discovery';
import {RequestEpoch} from '../map/model';
import {checkCode,type PostalCode} from '../map/postal';
import {PostalAtPoint} from './PostalAtPoint';
import type {ReleaseClient} from '../map/release';
import {SearchProvenance} from '../map/SearchResult';
import {CATEGORIES,categoryIcon} from './categories';
import {OptionRow} from './OptionRow';
import type {Reading} from './readings';
import {forget,recents,remember} from './recents';
import {addressLine,distanceText,entered,featurePoint,metres,nearbyRadius,NO_MATCHES,searchOptions,type Option} from './results';
import {createTypeahead} from './typeahead';
import {useResultPins,type ResultPin} from './useResultPins';
import {PrivateAreaCard,useYourStuff} from './useYourStuff';
import type {Wanted} from './useFoundPlace';

/** A nearby search another level asks for. `sequence` tells a repeated request from the last one. */
export type NearbyRequest={category:string;point:[number,number];sequence:number};
type Props={map:MapGL|null;release?:ReleaseClient;countrySearch?:boolean;available?:boolean;suggest?:boolean;privateContent?:boolean;postalBoundaries?:boolean;shown?:boolean;request?:NearbyRequest|null;
 onPlace:(wanted:Wanted)=>void;onDrop:()=>void;onEndpoint:(choice:EndpointChoice)=>void;onPIN?:(code:string)=>void;
 onPrivateFocus:()=>void;onShowMap:()=>void;onWhatsHere:(point:[number,number])=>void};
type Listed={page:SearchPage;centre:[number,number]|null};
const NONE:ResultPin[]=[];

export function SearchLevel({map,release,countrySearch=false,available=true,suggest=false,privateContent=false,postalBoundaries=false,shown=true,request,onPlace,onDrop,onEndpoint,onPIN,onPrivateFocus,onShowMap,onWhatsHere}:Props){
 const own=useYourStuff(map,onPrivateFocus,onShowMap);
 const [query,setQuery]=useState(''),[message,setMessage]=useState('Submit a place, address, six-digit PIN or explicit coordinate.'),[busy,setBusy]=useState(false);
 const [listed,setListed]=useState<Listed|null>(null),[endpoint,setEndpoint]=useState<Endpoint|null>(null),[pin,setPin]=useState<PostalCode|null>(null);
 const [observedPIN,setObservedPIN]=useState<string|null>(null),[asked,setAsked]=useState<Reading[]>([]),[suggestions,setSuggestions]=useState<SuggestPage['suggestions']>([]);
 const [raised,setRaised]=useState<string|null>(null),[,setForgotten]=useState(0);
 const [lookup,setLookup]=useState<{point:[number,number]|null;sequence:number}>({point:null,sequence:0});
 const epoch=useRef(new RequestEpoch()),abort=useRef<AbortController|null>(null),timer=useRef<ReturnType<typeof setTimeout>|undefined>(undefined),choice=useRef(0),ahead=useRef<ReturnType<typeof createTypeahead>|null>(null);
 useEffect(()=>{
  const box=createTypeahead({available:suggest,ask:(params,signal)=>discoveryRequest<SuggestPage>('suggest',params,signal,release),onChange:state=>setSuggestions(state.items)});
  ahead.current=box;return()=>{box.stop();setSuggestions([]);};
 },[suggest,release]);
 useEffect(()=>()=>{epoch.current.next();abort.current?.abort();clearTimeout(timer.current);},[]);
 const point=(next:[number,number]|null)=>{if(postalBoundaries)setLookup(previous=>({point:next,sequence:previous.sequence+1}));};
 /** `keep` leaves the found place as it is: a search for what is near it is not a new subject. */
 function clear(text:string,keep=false){point(null);if(!keep)onDrop();epoch.current.next();abort.current?.abort();clearTimeout(timer.current);ahead.current?.stop();own.store.stop();setSuggestions([]);setBusy(false);setListed(null);setEndpoint(null);setPin(null);setObservedPIN(null);setAsked([]);setRaised(null);setMessage(text);}
 async function run(work:(signal:AbortSignal,token:number)=>Promise<void>,keep=false){clear('Searching…',keep);own.store.close();const c=new AbortController();abort.current=c;const token=epoch.current.next();setBusy(true);timer.current=setTimeout(()=>{if(epoch.current.current(token))clear('Search timed out. Try again.',keep);},8000);
  try{await work(c.signal,token);}catch(e){if(epoch.current.current(token))setMessage(e instanceof Error?e.message:'Search is unavailable. Try again.');}finally{if(epoch.current.current(token)){clearTimeout(timer.current);setBusy(false);}}
 }
 const active=(token:number)=>epoch.current.current(token);
 function accept(p:SearchPage){checkSearchPage(p);const centre=map?.getCenter().wrap();setListed({page:p,centre:centre?[centre.lng,centre.lat]:null});setMessage(p.features.length?'Choose a source result. Similar names may refer to different places.':NO_MATCHES);}
 async function search(text:string){let q:string;try{q=searchText(text);}catch(e){clear((e as Error).message);return;}await run(async(signal,token)=>{
  const v=await discoveryRequest<any>('search',new URLSearchParams({q,limit:'10',lang:'en'}),signal,release);if(!active(token))return;
  if(v.kind==='postcode_observation'){setObservedPIN(checkCountryPostcodeObservation(v,q.trim().replace(/^pin:/i,'').trim(),countrySearch));setMessage('This PIN is observed in the OSM index. Official directory coverage and postal boundaries are not established.');}
  else if(v.kind==='pin'){const code=q.trim().replace(/^pin:/i,'').trim();const p=checkCode(v.postal,code);setPin(p);setMessage(p.geometry_available?'PIN found. Use the postal explorer to inspect its boundary; choose an explicit point for routing.':'PIN is known in the selected directory, but its boundary is unavailable. Office locations do not define its boundary.');}
  else if(v.kind==='coordinate'){const e=coordinateEndpoint(q,v,countrySearch);setEndpoint(e);point(e.point);map?.jumpTo({center:e.point});setMessage('Exact coordinate selected. Postal boundaries may be ambiguous.');return;}
  else accept(v);
  remember({text:q});
 });}
 function submit(text:string){const next=entered(text);if('ask' in next){clear('This can be read two ways. Choose latitude, longitude or longitude, latitude.');setAsked(next.ask);}else void search(next.query);}
 async function pois(category:string,centre:[number,number],radius:number,clamped:boolean,keep=false){await run(async(signal,token)=>{
  const v=await discoveryRequest<SearchPage>('pois',new URLSearchParams({category,lon:String(centre[0]),lat:String(centre[1]),radius_m:String(radius),limit:'10',lang:'en'}),signal,release);if(!active(token))return;
  accept(v);if(clamped&&v.features.length)setMessage('Showing nearest. Zoom in for more.');
 },keep);}
 /** The category, searched around the middle of the part of the map the sheet leaves free. */
 function visible(category:string){
  if(!map)return;
  const c=map.getCenter().wrap(),{top=0,left=0,right=0,bottom=0}=map.getPadding(),{clientWidth,clientHeight}=map.getContainer();
  const x=(left+clientWidth-right)/2,y=(top+clientHeight-bottom)/2;
  const edges=([[left,y],[clientWidth-right,y],[x,top],[x,clientHeight-bottom]] as [number,number][]).map((at):[number,number]=>{const e=map.unproject(at);return [e.lng,e.lat];});
  const {radius,clamped}=nearbyRadius([c.lng,c.lat],edges,countrySearch?10000:1000);
  setQuery('');void pois(category,[c.lng,c.lat],radius,clamped);
 }
 useEffect(()=>{if(request){setQuery('');void pois(request.category,request.point,1000,false,true);}},[request?.sequence]);
 function change(text:string){
  const next=text.slice(0,128);setQuery(next);clear(next?'Query changed. Submit to search.':'Search cleared.');
  const centre=map?.getCenter().wrap();ahead.current?.type(next,centre?[centre.lng,centre.lat]:null);
  if(privateContent)own.store.type(next);
 }
 function choose(option:Option){
  const c=option.choice;
  own.store.close();
  if(c.type==='place'){clear('Submit a place, address, six-digit PIN or explicit coordinate.');onPlace({id:c.id});}
  else if(c.type==='coordinate')void search(c.reading.query);
  else if(c.type==='pin'){if(onPIN){clear('PIN opened in the postal explorer.');remember({text:c.code});onPIN(c.code);}else void search(c.code);}
  else if(c.recent.place){clear('Submit a place, address, six-digit PIN or explicit coordinate.');onPlace({id:c.recent.place.id});}
  else{setQuery(c.recent.text);submit(c.recent.text);}
 }
 /** One of the account's own areas. It is private: it never joins the recent searches. */
 function openOwn(item:{id:string;revision:number}){clear('Submit a place, address, six-digit PIN or explicit coordinate.');void own.store.open(item.id,item.revision);}
 function select(f:SearchFeature){if(listed)onPlace({id:f.id,same:{feature:f,release:listed.page.release}});}
 const options=searchOptions(query,query.trim()?[]:recents(),suggestions);
 const features=listed?.page.features;
 const pins=useMemo(()=>!shown||!features?NONE:features.flatMap(f=>{const at=featurePoint(f);return at?[{id:f.id,point:at}]:[];}),[features,shown]);
 useResultPins(map,pins,raised,id=>{const f=features?.find(x=>x.id===id);if(f)select(f);});
 // The field has its own button of this name while it holds text.
 const clearable=!query&&(busy||!!(listed||endpoint||pin||observedPIN||asked.length));
 // Last in the list, so an answer that arrives late moves no public suggestion.
 const mine=own.items.map(item=>({item,id:'yours:'+item.id,group:'Your stuff',label:item.label.slice(0,200),secondary:'Private area',category:null}));
 const postal=postalBoundaries&&lookup.point&&<PostalAtPoint key={lookup.sequence} point={lookup.point} release={release} onPIN={onPIN}/>;
 if(!available)return <section className="search-level" aria-label="Location search"><p role="status">Place search is not available yet. The map remains available.</p></section>;
 return <><section className="search-level" aria-label="Location search">
  <div data-search-field><SearchField className="search-box" label="Search places, addresses, PIN codes" placeholder="Search places or PIN codes" value={query} onChange={change} optionsLabel="Suggestions" onSubmit={submit}
   onSelect={id=>{const option=options.find(o=>o.id===id),saved=mine.find(o=>o.id===id);if(option)choose(option);else if(saved)openOwn(saved.item);}}
   options={[...options,...mine].map(o=>({id:o.id,group:o.group,content:<OptionRow option={o}/>}))}
   trailing={<IconButton surface="none" label="Search" onClick={()=>submit(query)}><Search size={20}/></IconButton>}/></div>
  {!query.trim()&&options.length>0&&<button onClick={()=>{forget();setForgotten(n=>n+1);}}>Clear recent searches</button>}
  <ChipRow label="Place categories">{CATEGORIES.map(c=><Chip key={c.value} icon={<c.icon size={16}/>} disabled={!map} onClick={()=>visible(c.value)}>{c.label}</Chip>)}</ChipRow>
  {busy&&<button onClick={()=>clear('Search cancelled.')}>Cancel search</button>}
  {clearable&&<button onClick={()=>clear('Search cleared.')}>Clear search</button>}
  <p role="status" aria-label="Search status" aria-live="polite">{message}</p>
  {own.area&&<PrivateAreaCard area={own.area} onClose={own.store.close}/>}
  {asked.length>0&&<div className="level-links">{asked.map(r=><button key={r.order} onClick={()=>void search(r.query)}>{r.label}</button>)}</div>}
  {pin&&<div><p aria-label="Search PIN result">IN:{pin.postal_code} · {pin.state}</p><p aria-label="PIN source">{pin.release.source_kind==='synthetic'?'Synthetic postal directory':'Selected postal office directory'} · source review pending; coverage unverified.</p><ul aria-label="PIN offices">{pin.offices.map(o=><li key={o.source_office_id}>{o.name} · status {o.status}</li>)}</ul>{pin.geometry_available&&onPIN&&<button onClick={()=>onPIN(pin.postal_code)}>Show boundary</button>}</div>}
  {observedPIN&&<p aria-label="Search PIN result">IN:{observedPIN} · OSM observation · coverage incomplete</p>}
  {listed&&<><ul className="result-list" aria-label="Search results">{listed.page.features.map((f,i)=>{const Icon=categoryIcon(f.category),at=featurePoint(f),about='search-result-'+i;return <li key={f.id}>
    <button onClick={()=>select(f)} aria-label={'Select '+f.id} aria-describedby={about} onPointerEnter={()=>setRaised(f.id)} onPointerLeave={()=>setRaised(null)} onFocus={()=>setRaised(f.id)} onBlur={()=>setRaised(null)}>
     <Icon size={20} aria-hidden="true"/><span className="search-line"><span>{f.label.text}</span><span id={about} className="search-secondary">{addressLine(f.address)}{at&&listed.centre&&<> · {distanceText(metres(listed.centre,at))}<span className="visually-hidden"> from the map centre</span></>}</span></span></button></li>;})}</ul>
   {listed.page.next_cursor&&<p>More matches exist. Narrow the query or choose a smaller area.</p>}
   <details><summary>About these results</summary><SearchProvenance page={listed.page} release={release} countrySearch={countrySearch}/></details></>}
  {endpoint&&<div aria-label="Search route endpoint" role="group"><p>{endpoint.label} · {endpoint.point.join(', ')}</p><div className="place-actions"><button onClick={()=>onEndpoint({endpoint,destination:true,sequence:++choice.current})}>Directions to here</button><button onClick={()=>onEndpoint({endpoint,destination:false,sequence:++choice.current})}>Directions from here</button><button onClick={()=>onWhatsHere(endpoint.point)}>What&apos;s here</button></div></div>}
 </section>{postal}</>;
}
