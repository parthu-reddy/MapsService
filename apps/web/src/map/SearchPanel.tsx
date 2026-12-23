import type {ReleaseClient} from './release';
import {AddressList,SearchProvenance} from './SearchResult';
import {useEffect,useRef,useState} from 'react';
import type {Map as MapGL,GeoJSONSource} from 'maplibre-gl';
import {type PublicSelection,RequestEpoch} from './model';
import {checkCode,type PostalCode} from './postal';
import {checkCountryPostcodeObservation,checkSearchPage,coordinateEndpoint,discoveryRequest,featureEndpoint,manualPoint,sameFeature,searchText,type Endpoint,type EndpointChoice,type PlaceRequest,type SearchFeature,type SearchPage} from './discovery';

const CHOSEN='Source result selected. Confidence is unassessed; this is not a verified delivery address.';
export function SearchPanel({map,onEndpoint,onSelection,restore,requested,onPIN,onLookupPoint,release,countrySearch=false,available=true}:{onLookupPoint?:(point:[number,number]|null)=>void;countrySearch?:boolean;available?:boolean;release?:ReleaseClient;map:MapGL|null;onEndpoint:(choice:EndpointChoice)=>void;onSelection?:(value:PublicSelection['search'])=>void;restore?:PublicSelection['search'];requested?:PlaceRequest|null;onPIN?:(code:string)=>void}){
 const [query,setQuery]=useState(''),[message,setMessage]=useState('Submit a place, address, six-digit PIN or explicit coordinate.'),[busy,setBusy]=useState(false);
 const [page,setPage]=useState<SearchPage|null>(null),[selected,setSelected]=useState<SearchFeature|null>(null),[endpoint,setEndpoint]=useState<Endpoint|null>(null),[pin,setPin]=useState<PostalCode|null>(null);
 const [observedPIN,setObservedPIN]=useState<string|null>(null);
 const [lon,setLon]=useState(''),[lat,setLat]=useState(''),[category,setCategory]=useState('amenity:cafe');
 const epoch=useRef(new RequestEpoch()),abort=useRef<AbortController|null>(null),timer=useRef<ReturnType<typeof setTimeout>|undefined>(undefined),choice=useRef(0),draw=useRef(selected),fit=useRef(false);
 draw.current=selected;
 function clear(text:string){onLookupPoint?.(null);onSelection?.(undefined);epoch.current.next();abort.current?.abort();clearTimeout(timer.current);setBusy(false);setPage(null);setSelected(null);setEndpoint(null);setPin(null);setObservedPIN(null);setMessage(text);}
 async function run(work:(signal:AbortSignal,token:number)=>Promise<void>){clear('Searching…');const c=new AbortController();abort.current=c;const token=epoch.current.next();setBusy(true);timer.current=setTimeout(()=>{if(epoch.current.current(token))clear('Search timed out. Try again.');},8000);
  try{await work(c.signal,token);}catch(e){if(epoch.current.current(token))setMessage(e instanceof Error?e.message:'Search is unavailable. Try again.');}finally{if(epoch.current.current(token)){clearTimeout(timer.current);setBusy(false);}}
 }
 const active=(token:number)=>epoch.current.current(token);
 function accept(p:SearchPage){checkSearchPage(p);setPage(p);setMessage(p.features.length?'Choose a source result. Similar names may refer to different places.':'No source-backed matches in this candidate. This is not an exhaustive inventory.');}
 async function submit(){let q;try{q=searchText(query);}catch(e){clear((e as Error).message);return;}await run(async(signal,token)=>{
  const v=await discoveryRequest<any>('search',new URLSearchParams({q,limit:'10',lang:'en'}),signal,release);if(!active(token))return;
  if(v.kind==='postcode_observation'){setObservedPIN(checkCountryPostcodeObservation(v,q.trim().replace(/^pin:/i,'').trim(),countrySearch));setMessage('This PIN is observed in the OSM index. Official directory coverage and postal boundaries are not established.');}
  else if(v.kind==='pin'){const code=q.trim().replace(/^pin:/i,'').trim();const p=checkCode(v.postal,code);setPin(p);setMessage(p.geometry_available?'PIN found. Use the postal explorer to inspect its boundary; choose an explicit point for routing.':'PIN is known in the selected directory, but its boundary is unavailable. Office locations do not define its boundary.');}
  else if(v.kind==='coordinate'){const e=coordinateEndpoint(q,v,countrySearch);setEndpoint(e);onLookupPoint?.(e.point);map?.jumpTo({center:e.point});setMessage('Exact coordinate selected. Postal boundaries may be ambiguous.');}
  else accept(v);
 });}
 async function pois(){let p;try{p=manualPoint(lon,lat);}catch(e){clear((e as Error).message);return;}await run(async(signal,token)=>{const v=await discoveryRequest<SearchPage>('pois',new URLSearchParams({category,lon:String(p[0]),lat:String(p[1]),radius_m:'1000',limit:'10',lang:'en'}),signal,release);if(active(token))accept(v);});}
 async function select(f:SearchFeature){if(!page)return;const r=page.release;await run(async(signal,token)=>{
  const detail=checkSearchPage(await discoveryRequest<SearchPage>('features/'+f.id,new URLSearchParams({lang:'en'}),signal,release),r);
  if(detail.features.length!==1||!sameFeature(f,detail.features[0]))throw Error('This result changed. Submit again before choosing it.');if(!active(token))return;
  onSelection?.({id:f.id,release:r.release_id,index:r.index_release});setPage(detail);setSelected(detail.features[0]);setEndpoint(featureEndpoint(detail.features[0],r));fit.current=true;setMessage(CHOSEN);
 });}
 function reopen(wanted:NonNullable<PublicSelection['search']>,done:string,fitted:boolean){void run(async(signal,token)=>{
  const detail=checkSearchPage(await discoveryRequest<SearchPage>('features/'+wanted.id,new URLSearchParams({lang:'en'}),signal,release));
  if(detail.release.release_id!==wanted.release||detail.release.index_release!==wanted.index||detail.features.length!==1||detail.features[0].id!==wanted.id)throw Error('The selected search release changed. Search again.');
  if(!active(token))return;setPage(detail);setSelected(detail.features[0]);setEndpoint(featureEndpoint(detail.features[0],detail.release));onSelection?.(wanted);fit.current=fitted;setMessage(done);
 });}
 useEffect(()=>{if(restore)reopen(restore,'Public selection restored from its current source response.',false);},[]);
 useEffect(()=>{if(requested)reopen({id:requested.id,release:requested.release,index:requested.index},CHOSEN,true);},[requested?.sequence]);
 useEffect(()=>()=>{epoch.current.next();abort.current?.abort();clearTimeout(timer.current);},[]);
 function update(m:MapGL){const f=draw.current;const geometry=f?.geometry;
  (m.getSource('search-selection') as GeoJSONSource|undefined)?.setData({type:'FeatureCollection',features:geometry?[{type:'Feature',properties:{},geometry:geometry as GeoJSON.Geometry}]:[]});
  if(geometry&&fit.current){fit.current=false;const points:number[][]=[];const walk=(a:any)=>{if(typeof a[0]==='number')points.push(a);else a.forEach(walk);};walk(geometry.coordinates);m.fitBounds([[Math.min(...points.map(p=>p[0])),Math.min(...points.map(p=>p[1]))],[Math.max(...points.map(p=>p[0])),Math.max(...points.map(p=>p[1]))]],{padding:40,maxZoom:15,duration:0});}
 }
 useEffect(()=>{if(!map)return;const install=()=>{if(!map.getSource('search-selection')){map.addSource('search-selection',{type:'geojson',data:{type:'FeatureCollection',features:[]}});map.addLayer({id:'search-shape',type:'line',source:'search-selection',filter:['!=',['geometry-type'],'Point'],paint:{'line-color':'#d66017','line-width':4}});map.addLayer({id:'search-point',type:'circle',source:'search-selection',filter:['==',['geometry-type'],'Point'],paint:{'circle-color':'#d66017','circle-radius':9,'circle-stroke-color':'#fff','circle-stroke-width':2}});}update(map);};if(map.isStyleLoaded())install();map.on('style.load',install);map.on('load',install);const ensure=()=>{if(map.isStyleLoaded()&&!map.getSource('search-selection'))install();};map.on('idle',ensure);return()=>{map.off('style.load',install);map.off('load',install);map.off('idle',ensure);};},[map]);
 useEffect(()=>{if(map?.getSource('search-selection'))update(map);},[map,selected]);
 if(!available)return <section className="search-panel" aria-label="Location search"><h2>Find a place.</h2><p role="status">Place search is not available yet. The map remains available.</p></section>;
 return <section className="search-panel" aria-label="Location search"><h2>Find a place.</h2><form onSubmit={e=>{e.preventDefault();void submit();}}><label htmlFor="place-query">Place, address, PIN or coordinate</label><input id="place-query" value={query} maxLength={128} onChange={e=>{clear('Query changed. Submit to search.');setQuery(e.target.value);}} aria-describedby="search-help"/><p id="search-help">Coordinates: lonlat:77.6,12.98. Suggestions appear after submit. Advanced autocomplete is unavailable.</p><button>Search places</button></form><button disabled={!busy} onClick={()=>{clear('Search cancelled.');}}>Cancel search</button><button onClick={()=>clear('Search cleared.')}>Clear search</button>
 <details><summary>Nearby places</summary><div className="coordinate-fields"><label>Search longitude<input aria-label="Search longitude" value={lon} onChange={e=>{clear('Centre changed. Submit to search.');setLon(e.target.value);}}/></label><label>Search latitude<input aria-label="Search latitude" value={lat} onChange={e=>{clear('Centre changed. Submit to search.');setLat(e.target.value);}}/></label></div><label>Place category<select aria-label="Place category" value={category} onChange={e=>{clear('Category changed. Submit to search.');setCategory(e.target.value);}}>{Object.entries({'amenity:cafe':'Cafés','amenity:library':'Libraries','amenity:hospital':'Hospitals','amenity:school':'Schools','amenity:pharmacy':'Pharmacies','shop:supermarket':'Supermarkets','tourism:museum':'Museums','leisure:park':'Parks'}).map(([value,label])=><option key={value} value={value}>{label}</option>)}</select></label><button onClick={()=>void pois()}>Find nearby places</button><p>Owned subset within 1,000 metres of your chosen coordinate. Results may be incomplete.</p></details>
 <p role="status" aria-label="Search status" aria-live="polite">{message}</p>
 {pin&&<div><p aria-label="Search PIN result">IN:{pin.postal_code} · {pin.state}</p><p aria-label="PIN source">{pin.release.source_kind==='synthetic'?'Synthetic postal directory':'Selected postal office directory'} · source review pending; coverage unverified.</p><ul aria-label="PIN offices">{pin.offices.map(o=><li key={o.source_office_id}>{o.name} · status {o.status}</li>)}</ul>{pin.geometry_available&&onPIN&&<button onClick={()=>onPIN(pin.postal_code)}>Explore PIN boundary</button>}</div>}
 {observedPIN&&<p aria-label="Search PIN result">IN:{observedPIN} · OSM observation · coverage incomplete</p>}
 {page&&<><ul aria-label="Search results">{page.features.map(f=><li key={f.id}><button onClick={()=>void select(f)} aria-label={'Select '+f.id}>{f.label.text}<span>{f.id} · {f.address['addr:state']??'State unknown'}</span></button></li>)}</ul><SearchProvenance page={page} release={release} countrySearch={countrySearch}/>{page.next_cursor&&<p>More matches exist. Narrow the query or choose a smaller area.</p>}</>}
 {selected&&<div aria-label="Selected search detail"><h3>{selected.label.text}</h3><p>{selected.id} · {selected.geometry_status}</p><AddressList address={selected.address}/>{!endpoint&&<p>This shape has no exact point endpoint. Pick route coordinates explicitly.</p>}</div>}
 {endpoint&&<div aria-label="Search route endpoint"><p>{endpoint.label} · {endpoint.point.join(', ')}</p><button onClick={()=>onEndpoint({endpoint,destination:false,sequence:++choice.current})}>Use as start</button><button onClick={()=>onEndpoint({endpoint,destination:true,sequence:++choice.current})}>Use as destination</button></div>}
 </section>;
}
