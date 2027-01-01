import {useEffect,useLayoutEffect,useMemo,useRef,useState,type SyntheticEvent} from 'react';
import {ArrowLeft,Briefcase,House,Star} from 'lucide-react';
import {IconButton,SearchField} from '@labouffe/ui';
import type {Map as MapGL} from 'maplibre-gl';
import {checkCountryPostcodeObservation,coordinateEndpoint,searchText} from '../map/asked';
import {checkSearchPage,discoveryRequest,type Endpoint,type EndpointChoice,type SearchFeature,type SearchPage,type SuggestPage} from '../map/discovery';
import {askBusinessPlaces,createNamedPlaces,linkedTo,type BusinessPlace,type NamedState} from '../map/business-places';
import {RequestEpoch} from '../map/model';
import {checkCode,type PostalCode} from '../map/postal';
import type {ReleaseClient} from '../map/release';
import {SearchProvenance} from '../map/SearchResult';
import {boundsOf} from '../map/uncover';
import type {Place} from '../places/api';
import type {Places} from '../places/usePlaces';
import {onlineTimeout} from '../online';
import {COPY,LABEL} from '../shell/copy';
import {BarButtons,BarFrame,homeLink,passing,type Beside} from './BarFrame';
import {BookHere} from './BookHere';
import {OptionRow,RowMark,type Row} from './OptionRow';
import {PostalAtPoint} from './PostalAtPoint';
import type {Reading} from './readings';
import {forget,recents,remember} from './recents';
import {featurePoint} from './details';
import {metres} from '../earth';
import {addressLine,distanceText,placeHeading} from './results';
import {entered,meant,NO_MATCHES,searchOptions,type Option} from './choices';
import {pinText,textSearch} from './text-search';
import {createTypeahead,roughly,type TypeaheadState} from './typeahead';
import type {Wanted} from './useFoundPlace';
import {useResultPins,type ResultPin} from './useResultPins';
import {PrivateAreaCard,useYourStuff} from './useYourStuff';
import {savedRows} from './your-places';

type Listed={page:SearchPage};
type Props={map:MapGL|null;release?:ReleaseClient;countrySearch:boolean;available:boolean;suggest:boolean;privateContent:boolean;postalBoundaries:boolean;wide:boolean;
 /** The list is open: the map waits behind it. */
 open:boolean;covered:boolean;onOpen:()=>void;onClose:()=>void;
 /** What the page shows now, which the closed bar names. A private name is not carried over into the field. */
 shown:{text:string;own:boolean}|null;
 /** Where distances are counted from, and how that is said. */
 origin:()=>{point:[number,number];said:string}|null;
 onPlace:(wanted:Wanted,instead:boolean)=>void;onDrop:()=>void;/** Given while a place's card is over the map. */onCloseCard?:()=>void;onEndpoint:(choice:EndpointChoice)=>void;onPIN?:(code:string)=>void;onWhatsHere:(point:[number,number])=>void;
 onPrivateFocus:()=>void;onShowMap:()=>void;
 places?:Places;onSaved:(place:Place)=>void;onSignIn:()=>void;/** Opens a place that can be booked. Without it none is offered. */onOurs?:(place:BusinessPlace)=>void}&Beside;
const NONE:ResultPin[]=[],QUIET:TypeaheadState={text:'',items:[],known:false},NO_OURS:NamedState={text:'',places:[]},KIND={home:House,work:Briefcase,starred:Star};

/** The one search field of the page. Closed it is a bar over the map; a press opens it where it is, and its suggestions,
 * its results and what the visitor kept hang from it as one surface. */
export function SearchBar({map,release,countrySearch,available,suggest,privateContent,postalBoundaries,wide,open,covered,onOpen,onClose,shown,origin,onPlace,onDrop,onCloseCard,onEndpoint,onPIN,onWhatsHere,onPrivateFocus,onShowMap,places,onSaved,onSignIn,onOurs,directions,account}:Props){
 const own=useYourStuff(map,onPrivateFocus,onShowMap);
 const [query,setQuery]=useState(''),[message,setMessage]=useState(''),[busy,setBusy]=useState(false),[ahead,setAhead]=useState<TypeaheadState>(QUIET);
 const [listed,setListed]=useState<Listed|null>(null),[endpoint,setEndpoint]=useState<Endpoint|null>(null),[pin,setPin]=useState<PostalCode|null>(null);
 const [observedPIN,setObservedPIN]=useState<string|null>(null),[asked,setAsked]=useState<Reading[]>([]),[raised,setRaised]=useState<string|null>(null),[typing,setTyping]=useState(false),[round,setRound]=useState(0);
 const [lookup,setLookup]=useState<{point:[number,number]|null;sequence:number}>({point:null,sequence:0});
 const input=useRef<HTMLInputElement>(null),epoch=useRef(new RequestEpoch()),abort=useRef<AbortController|null>(null),timer=useRef<(()=>void)|undefined>(undefined),choice=useRef(0),typeahead=useRef<ReturnType<typeof createTypeahead>|null>(null),emptied=useRef(false);
 useEffect(()=>{
  const box=createTypeahead({available:suggest,ask:(params,signal)=>discoveryRequest<SuggestPage>('suggest',params,signal,release),onChange:setAhead});
  typeahead.current=box;return()=>{box.stop();setAhead(QUIET);};
 },[suggest,release]);
 const [ours,setOurs]=useState(NO_OURS),named=useRef<ReturnType<typeof createNamedPlaces>|null>(null),offered=!!onOurs;
 useEffect(()=>{
  if(!offered)return;
  const box=createNamedPlaces({ask:askBusinessPlaces,onChange:setOurs});
  named.current=box;return()=>{box.stop();named.current=null;setOurs(NO_OURS);};
 },[offered]);
 useEffect(()=>()=>{epoch.current.next();abort.current?.abort();timer.current?.();},[]);
 // A closed bar is a fresh field: the package's own list would otherwise stay dismissed at the next press.
 const wasOpen=useRef(open),pressed=useRef(false);
 useLayoutEffect(()=>{
  if(wasOpen.current&&!open){setRound(n=>n+1);setTyping(false);}
  // What the bar named is typed over. A press puts the caret in it once more after this, so its end selects again.
  // Text typed into the closed bar opened it, and goes on.
  if(!wasOpen.current&&open){if(!emptied.current)input.current?.select();emptied.current=false;}
  wasOpen.current=open;
 },[open]);
 // The field was pressed before this code had arrived.
 useLayoutEffect(()=>{if(wasOpen.current)input.current?.focus();},[]);
 const point=(next:[number,number]|null)=>{if(postalBoundaries)setLookup(previous=>({point:next,sequence:previous.sequence+1}));};
 function clear(text=''){point(null);epoch.current.next();abort.current?.abort();timer.current?.();typeahead.current?.stop();own.store.stop();setAhead(QUIET);setBusy(false);setListed(null);setEndpoint(null);setPin(null);setObservedPIN(null);setAsked([]);setRaised(null);setMessage(text);}
 async function run(work:(signal:AbortSignal,token:number)=>Promise<void>){clear(LABEL.searching);own.store.close();const c=new AbortController();abort.current=c;const token=epoch.current.next();setBusy(true);timer.current=onlineTimeout(()=>{if(epoch.current.current(token))clear(COPY.search.timedOut);},8000);
  try{await work(c.signal,token);}catch(e){if(epoch.current.current(token))setMessage(e instanceof Error?e.message:COPY.search.unavailable);}finally{if(epoch.current.current(token)){timer.current?.();setBusy(false);}}
 }
 const active=(token:number)=>epoch.current.current(token);
 function accept(page:SearchPage){
  checkSearchPage(page);setListed({page});
  setMessage(!page.features.length?NO_MATCHES:page.features.every(f=>f.match==='near')?LABEL.nearNames:COPY.search.pick);
  // The pins say nothing where none of them is on screen.
  const points=page.features.map(featurePoint).filter(at=>at!==null),box=boundsOf(points),view=map?.getBounds();
  if(map&&box&&view&&!points.some(at=>view.contains(at)))map.fitBounds(box,{padding:60,maxZoom:15,duration:600});
 }
 /** Where the map is, for the index that ranks businesses by distance; a server without that index is not told. */
 const near=()=>{const centre=suggest?map?.getCenter().wrap():undefined;return roughly(centre&&[centre.lng,centre.lat]);};
 async function search(text:string){let q:string;try{q=searchText(text);}catch(e){clear((e as Error).message);return;}onDrop();named.current?.type(text,near());await run(async(signal,token)=>{
  const v=await textSearch(q,new URLSearchParams({q,limit:'10',lang:'en',...near()}),signal,release,postalBoundaries);if(!active(token))return;
  if(v.kind==='postcode_observation'){setObservedPIN(checkCountryPostcodeObservation(v,pinText(q),countrySearch));setMessage(COPY.search.pinObserved);}
  else if(v.kind==='pin'){const code=pinText(q);const p=checkCode(v.postal,code);setPin(p);setMessage(p.geometry_available?COPY.search.pinFound:COPY.search.pinNoBoundary);}
  else if(v.kind==='coordinate'){const e=coordinateEndpoint(q,v,countrySearch);setEndpoint(e);point(e.point);map?.jumpTo({center:e.point});setMessage(COPY.search.coordinate);return;}
  else accept(v);
  remember({text:q});
 });}
 function submit(text:string){
  const next=entered(text),exact=meant(text,options);
  if('ask' in next){clear(COPY.search.twoWays);setAsked(next.ask);}
  else if(exact)choose(exact);
  // The answer needs the room that a phone's keyboard takes.
  else{setTyping(false);if(!wide)input.current?.blur();void search(next.query);}
 }
 function change(text:string){
  const next=text.slice(0,128);setQuery(next);clear();setTyping(true);
  if(!open){emptied.current=true;onDrop();if(next)onOpen();}
  const centre=map?.getCenter().wrap();typeahead.current?.type(next,centre?[centre.lng,centre.lat]:null);
  named.current?.type(next,near());
  if(privateContent)own.store.type(next);
 }
 /** The closed bar's cross, or Escape in it: with a card over the map both close the card, and the list stays shut. */
 function leaveCard(event:SyntheticEvent){if(open||!onCloseCard)return;event.preventDefault();event.stopPropagation();setQuery('');clear();onCloseCard();}
 /** A press on the field, or its key. What the closed bar named is taken over as text, to be typed over. */
 function focused(){
  setTyping(true);if(open)return;
  if(!emptied.current&&shown)setQuery(shown.own?'':shown.text);
  emptied.current=false;pressed.current=true;onOpen();
 }
 function choose(option:Option){
  const c=option.choice;own.store.close();
  if(c.type==='ours')openOurs(ours.places.find(place=>place.id===c.id));
  else if(c.type==='place'){clear();setQuery('');onPlace({id:c.id,name:option.label,kind:c.kind},true);}
  else if(c.type==='coordinate')void search(c.reading.query);
  else if(c.type==='pin'){if(onPIN){clear();remember({text:c.code});onPIN(c.code);}else void search(c.code);}
  else if(c.recent.place){clear();setQuery('');onPlace({id:c.recent.place.id,name:c.recent.place.label,kind:c.recent.place.kind},true);}
  else{setQuery(c.recent.text);submit(c.recent.text);}
 }
 function openOurs(place?:BusinessPlace){if(place&&onOurs){clear();setQuery('');named.current?.clear();onOurs(place);}}
 /** One of the account's own areas. It is private: it never joins the recent searches. */
 function openOwn(item:{id:string;revision:number}){clear();void own.store.open(item.id,item.revision);}
 function select(f:SearchFeature){if(listed)onPlace({id:f.id,name:placeHeading(f).title,kind:{category:f.category??'',group:f.group??''},same:{feature:f,release:listed.page.release}},false);}
 const from=open?origin():null,empty=!query.trim();
 const options=searchOptions(query,empty?recents():[],ahead.items,from?.point,empty?[]:ours.places);
 const linked=useMemo(()=>linkedTo(ours.places),[ours]),features=useMemo(()=>listed?.page.features.filter(f=>!linked.has(f.id)),[listed,linked]);
 const pins=useMemo(()=>!open||!features?NONE:features.flatMap(f=>{const at=featurePoint(f);return at?[{id:f.id,point:at}]:[];}),[features,open]);
 useResultPins(map,pins,raised,id=>{const f=features?.find(x=>x.id===id);if(f)select(f);});
 // Last in the list, so an answer that arrives late moves no public suggestion.
 const areas=own.items.map(item=>({item,id:'yours:'+item.id,group:LABEL.yourStuff,label:item.label.slice(0,200),secondary:LABEL.privateArea,mark:null}));
 const saved=savedRows(query,places);
 const rows:Row[]=[...(empty?saved:[]),...options,...(empty?[]:saved),...areas].map(row=>'kind' in row?{...row,icon:KIND[row.kind]}:row);
 function pick(id:string){
  const kept=saved.find(o=>o.id===id),area=areas.find(o=>o.id===id),option=options.find(o=>o.id===id);
  if(option)choose(option);else if(area)openOwn(area.item);
  else if(kept?.place){clear();setQuery('');onSaved(kept.place);}
  else if(places?.signedIn){setMessage(kept?.kind==='work'?COPY.search.addWork:COPY.search.addHome);}
  else onSignIn();
 }
 const nothing=open&&!empty&&!busy&&!message&&ahead.known&&!rows.length,answered=!!(listed||endpoint||pin||observedPIN||asked.length);
 const said=nothing?COPY.search.unknownName.replace('{name}',query.trim()):message;
 const postal=postalBoundaries&&lookup.point&&<PostalAtPoint key={lookup.sequence} point={lookup.point} release={release} onPIN={onPIN}/>;
 // A phone's list covers the map; what Enter found leaves half of it, where the pins are.
 const ground=open&&!wide&&(typing||!answered&&!own.area);
 return <>{ground&&<div className="search-ground"/>}
  <BarFrame open={open} covered={covered} ground={ground}
   onKeyDownCapture={event=>{if(event.key==='Escape'&&open&&!event.nativeEvent.isComposing){event.preventDefault();event.stopPropagation();onClose();}}}>
   <div id="search-field" data-search-field onClickCapture={event=>{if((event.target as Element).closest('[aria-label="Clear search"]'))leaveCard(event);}} onClick={event=>{if(!open&&event.target===input.current)focused();if(pressed.current)input.current?.select();pressed.current=false;}}
    onKeyDownCapture={event=>{pressed.current=false;if(event.key==='Escape')leaveCard(event);else if(!open&&event.target===input.current&&(event.key==='ArrowDown'||event.key==='Enter')){event.preventDefault();event.stopPropagation();focused();}}}
    onFocus={event=>{if(event.target===input.current&&!passing())focused();}} onBlur={event=>{if(event.target===input.current&&!wide)setTyping(false);}}>
    <SearchField key={round} ref={input} className="search-box" label={LABEL.searchPlacesAddressesPin} placeholder={LABEL.searchPlacesOrPin} value={open?query:shown?.text??query} onChange={change} optionsLabel={LABEL.suggestions} onSubmit={submit} onSelect={pick}
     options={!open||answered?[]:rows.map(row=>({id:row.id,group:row.group,content:<OptionRow option={row} from={from?.said}/>}))}
     leading={open?<IconButton surface="none" label={LABEL.backToMap} onClick={onClose}><ArrowLeft size={22}/></IconButton>:homeLink}
     trailing={open?undefined:<BarButtons directions={directions} account={account}/>}/>
   </div>
   <section className="search-answer" aria-label={LABEL.locationSearch} hidden={!open}>
    {!available&&<p>{COPY.search.notYet}</p>}
    <p role="status" aria-label={LABEL.searchStatus} aria-live="polite" className={said?'search-said':'visually-hidden'}>{said}</p>
    {busy&&<button type="button" onClick={()=>clear(COPY.search.cancelled)}>{LABEL.cancelSearch}</button>}
    {own.area&&<PrivateAreaCard area={own.area} onClose={own.store.close}/>}
    {asked.length>0&&<div className="level-links">{asked.map(r=><button type="button" key={r.order} onClick={()=>void search(r.query)}>{r.label}</button>)}</div>}
    {pin&&<div><p aria-label={LABEL.searchPinResult}>IN:{pin.postal_code} · {pin.state}</p><p aria-label={LABEL.pinSource}>{pin.release.source_kind==='synthetic'?LABEL.syntheticPostalDirectory:LABEL.selectedPostalOfficeDirectory} · source review pending; coverage unverified.</p><ul aria-label={LABEL.pinOffices}>{pin.offices.map(o=><li key={o.source_office_id}>{o.name} · status {o.status}</li>)}</ul>{pin.geometry_available&&onPIN&&<button type="button" onClick={()=>onPIN(pin.postal_code)}>{LABEL.showBoundary}</button>}</div>}
    {observedPIN&&<p aria-label={LABEL.searchPinResult}>IN:{observedPIN} · OSM observation · coverage incomplete</p>}
    {listed&&<><BookHere places={ours.places} from={from} onOpen={openOurs}/><ul className="result-list" aria-label={LABEL.searchResults}>{features?.map((f,i)=>{const at=featurePoint(f),about='search-result-'+i,{title}=placeHeading(f);return <li key={f.id}>
      <button type="button" onClick={()=>select(f)} aria-label={'Select '+f.id} aria-describedby={about} onPointerEnter={()=>setRaised(f.id)} onPointerLeave={()=>setRaised(null)} onFocus={()=>setRaised(f.id)} onBlur={()=>setRaised(null)}>
       <RowMark mark={f.group??''}/><span className="search-line" id={about}><span>{title}</span><span className="search-secondary">{addressLine(f.address)}</span></span>{at&&from&&<span className="row-away">{distanceText(metres(from.point,at))}<span className="visually-hidden"> {from.said}</span></span>}</button></li>;})}</ul>
     {listed.page.next_cursor&&<p>{COPY.search.more}</p>}
     <details><summary>{LABEL.aboutTheseResults}</summary><SearchProvenance page={listed.page} release={release} countrySearch={countrySearch}/></details></>}
    {endpoint&&<div aria-label={LABEL.searchRouteEndpoint} role="group"><p>{endpoint.label} · {endpoint.point.join(', ')}</p><div className="place-actions"><button type="button" onClick={()=>onEndpoint({endpoint,destination:true,sequence:++choice.current})}>{LABEL.directionsToHere}</button><button type="button" onClick={()=>onEndpoint({endpoint,destination:false,sequence:++choice.current})}>{LABEL.directionsFromHere}</button><button type="button" onClick={()=>onWhatsHere(endpoint.point)}>{LABEL.whatsHere}</button></div></div>}
    {postal}
    {open&&empty&&!answered&&recents().length>0&&<button type="button" className="search-forget" onMouseDown={event=>event.preventDefault()} onClick={()=>{forget();setAhead({...QUIET});}}>{LABEL.clearRecentSearches}</button>}
   </section>
  </BarFrame></>;
}
