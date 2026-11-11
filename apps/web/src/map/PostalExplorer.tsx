import type {ReleaseClient} from './release';
import {useEffect,useRef,useState} from 'react';
import type {Map as MapGL,GeoJSONSource} from 'maplibre-gl';
import {type PublicSelection,mapPoint,RequestEpoch} from './model';
import {borderLength,bounds,checkCode,checkGeometry,checkPage,PAGE_SIZE,postalMessages,postalRequest,validPIN,type PostalCode,type PostalFeature,type PostalPage} from './postal';

export function PostalExplorer({map,coordinatePicking,onStartPointPick,onSelection,restore,requestedPIN,release}:{release?:ReleaseClient;map:MapGL|null;coordinatePicking:boolean;onStartPointPick:()=>void;onSelection?:(value:PublicSelection['pin'])=>void;restore?:PublicSelection['pin'];requestedPIN?:{code:string;sequence:number}|null}){
 const [input,setInput]=useState(''),[corners,setCorners]=useState(!!restore?.corners),[picking,setPicking]=useState(false),[busy,setBusy]=useState(false);
 const [message,setMessage]=useState('Search a six-digit PIN to explore its boundary and exact neighbours.'),[target,setTarget]=useState<PostalCode|null>(null),[geometry,setGeometry]=useState<PostalFeature|null>(null),[page,setPage]=useState<PostalPage|null>(null),[features,setFeatures]=useState<PostalFeature[]>([]),[matches,setMatches]=useState<string[]>([]);
 const epoch=useRef(new RequestEpoch()),controller=useRef<AbortController|null>(null),current=useRef({geometry,features}),actions=useRef({select:(_code:string)=>{},point:(_lon:number,_lat:number)=>{}}),fit=useRef(false);
 current.current={geometry,features};
 function begin(){controller.current?.abort();const abort=new AbortController();controller.current=abort;const token=epoch.current.next();setBusy(true);return {signal:abort.signal,token};}
 const active=(token:number)=>epoch.current.current(token);
 function reset(){onSelection?.(undefined);setTarget(null);setGeometry(null);setPage(null);setFeatures([]);setMatches([]);}
 function pageParams(t:PostalCode,include:boolean,cursor?:string){const p=new URLSearchParams({release_id:t.release.release_id,include_geometry:'true',format:'geojson',include_corners:String(include),limit:String(PAGE_SIZE)});if(cursor)p.set('cursor',cursor);return p;}
 async function select(code:string,include=corners,expectedRelease?:string){
  const {signal,token}=begin();reset();setInput(code);setPicking(false);setMessage('Loading postal boundary and neighbours…');
  if(!validPIN(code)){setMessage('Enter exactly six ASCII digits for an Indian PIN.');setBusy(false);return;}
  try{
   const t=checkCode(await postalRequest<PostalCode>(code,new URLSearchParams(),signal,release),code);if(!active(token))return;if(expectedRelease&&t.release.release_id!==expectedRelease)throw Error('The selected postal release changed. Search the PIN again.');setTarget(t);onSelection?.({code,release:t.release.release_id,corners:include});
   if(!t.geometry_available){setMessage(postalMessages.GEOMETRY_UNAVAILABLE);return;}
   const g=checkGeometry(await postalRequest<PostalFeature>(code+'/geometry',new URLSearchParams({release_id:t.release.release_id}),signal,release),code,t.release.boundary_release_id);if(!active(token))return;setGeometry(g);fit.current=!expectedRelease;
   if(!t.dataset_complete||t.state==='INCOMPLETE_DATASET'){setMessage(postalMessages.INCOMPLETE_DATASET);return;}
   const p=checkPage(await postalRequest<PostalPage>(code+'/neighbors',pageParams(t,include),signal,release),t);if(!active(token))return;
   if(!include&&p.features.some(f=>f.properties.relation==='POINT_CONTACT'))throw Error('Unexpected corner contacts. Retry the search.');
   setPage(p);setFeatures(p.features);setMessage(p.state==='COMPLETE_EMPTY'?postalMessages.COMPLETE_EMPTY:'Postal boundary and exact neighbours loaded.');
  }catch(error){if(active(token)){onSelection?.(undefined);setTarget(null);setGeometry(null);setPage(null);setFeatures([]);setMessage(error instanceof Error?error.message:'Postal data is unavailable. Retry the search.');}}
  finally{if(active(token))setBusy(false);}
 }
 async function more(){if(!target||!page?.next_cursor)return;const t=target,old=page,loaded=features,{signal,token}=begin();
  try{const next=checkPage(await postalRequest<PostalPage>(t.postal_code+'/neighbors',pageParams(t,corners,old.next_cursor!),signal,release),t,old);if(!active(token))return;
   const all=[...loaded,...next.features];if(new Set(all.map(f=>f.id)).size!==all.length||all.length>next.total_count||(!next.next_cursor&&all.length!==next.total_count)||next.next_cursor===old.next_cursor)throw Error('Postal pages are inconsistent. Retry the search.');
   setPage(next);setFeatures(all);setMessage('More exact neighbours loaded.');
  }catch(error){if(active(token)){setPage(null);setFeatures([]);setMessage(error instanceof Error?error.message:'Postal neighbours are unavailable.');}}finally{if(active(token))setBusy(false);}
 }
 async function point(lon:number,lat:number){const {signal,token}=begin();reset();setPicking(false);setMessage('Looking up postal coverage at this point…');
  try{const p=await postalRequest<{state:string;matches:{postal_code:string}[];ambiguous:boolean}>('at-point',new URLSearchParams({lon:String(lon),lat:String(lat)}),signal,release);if(!active(token))return;
   if(!Array.isArray(p.matches)||p.matches.length>128||p.matches.some(m=>!validPIN(m.postal_code)))throw Error('Invalid postal point result.');
   if(p.matches.length===1&&!p.ambiguous&&p.state==='MATCH'){void select(p.matches[0].postal_code);return;}
   setMatches(p.matches.map(m=>m.postal_code));setMessage(p.ambiguous?'This point touches multiple postal boundaries. Choose a PIN below.':(p.state==='COMPLETE_EMPTY'?'No postal boundary matches this point in the complete release.':postalMessages[p.state])??'No postal boundary matches this point in the complete release.');
  }catch(error){if(active(token))setMessage(error instanceof Error?error.message:'Postal point lookup unavailable.');}finally{if(active(token))setBusy(false);}
 }
 actions.current={select:code=>{void select(code);},point:(lon,lat)=>{const p=mapPoint(lon,lat);void point(...p);}};
 useEffect(()=>{if(restore)void select(restore.code,!!restore.corners,restore.release);},[]);
 useEffect(()=>{if(requestedPIN)void select(requestedPIN.code);},[requestedPIN]);
 useEffect(()=>{if(coordinatePicking)setPicking(false);},[coordinatePicking]);
 useEffect(()=>()=>{epoch.current.next();controller.current?.abort();},[]);
 useEffect(()=>{if(!map)return;
  const install=()=>{if(!map.getSource('postal-explorer')){map.addSource('postal-explorer',{type:'geojson',data:{type:'FeatureCollection',features:[]}});map.addLayer({id:'postal-fill',type:'fill',source:'postal-explorer',paint:{'fill-color':['match',['get','relation'],'SELECTED','#2347a0','POINT_CONTACT','#a54b00','#067568'],'fill-opacity':.22}});map.addLayer({id:'postal-outline',type:'line',source:'postal-explorer',filter:['!=',['get','relation'],'POINT_CONTACT'],paint:{'line-color':['match',['get','relation'],'SELECTED','#2347a0','POINT_CONTACT','#a54b00','#067568'],'line-width':3}});map.addLayer({id:'postal-corners',type:'line',source:'postal-explorer',filter:['==',['get','relation'],'POINT_CONTACT'],paint:{'line-color':'#a54b00','line-width':4,'line-dasharray':[2,2]}});}
   update();};
  const update=()=>{const {geometry:g,features:f}=current.current;const data=g?[{...g,properties:{...g.properties,relation:'SELECTED'}},...f]:[];(map.getSource('postal-explorer') as GeoJSONSource|undefined)?.setData({type:'FeatureCollection',features:data});if(g&&fit.current){fit.current=false;map.fitBounds(bounds([g,...f]),{padding:35,maxZoom:14,duration:0});}};
  const ensure=()=>{if(map.isStyleLoaded()&&!map.getSource('postal-explorer'))install();};
  if(map.isStyleLoaded())install();map.on('style.load',install);map.on('load',install);map.on('idle',ensure);
  return ()=>{map.off('style.load',install);map.off('load',install);map.off('idle',ensure);};
 },[map]);
 useEffect(()=>{if(!map?.getSource('postal-explorer'))return;const data=geometry?[{...geometry,properties:{...geometry.properties,relation:'SELECTED'}},...features]:[];(map.getSource('postal-explorer') as GeoJSONSource).setData({type:'FeatureCollection',features:data});
  if(geometry&&fit.current){fit.current=false;map.fitBounds(bounds([geometry,...features]),{padding:35,maxZoom:14,duration:0});}
 },[map,geometry,features]);
 useEffect(()=>{if(!map)return;const click=(event:{point:{x:number;y:number};lngLat:{lng:number;lat:number}})=>{if(coordinatePicking)return;if(picking){actions.current.point(event.lngLat.lng,event.lngLat.lat);return;}if(!map.getLayer('postal-fill'))return;const hit=map.queryRenderedFeatures([event.point.x,event.point.y],{layers:['postal-fill']})[0];if(hit&&validPIN(hit.properties.postal_code))actions.current.select(hit.properties.postal_code);};map.on('click',click);return ()=>{map.off('click',click);};},[map,picking,coordinatePicking]);
 return <section className="postal-explorer" aria-label="Postal explorer"><h2>Postal boundaries</h2><form onSubmit={event=>{event.preventDefault();void select(input);}}><label htmlFor="postal-pin">Indian PIN</label><input id="postal-pin" value={input} inputMode="numeric" maxLength={6} onChange={e=>setInput(e.target.value)} aria-describedby="postal-status"/><button>Search PIN</button></form><label><input type="checkbox" checked={corners} onChange={e=>{setCorners(e.target.checked);if(target||busy&&validPIN(input))void select(target?.postal_code??input,e.target.checked);}}/>Include corner contacts</label><button disabled={!map} aria-pressed={picking} onClick={()=>{onStartPointPick();setPicking(!picking);}}>Find PIN on map</button><p id="postal-status" role="status" aria-label="Postal status" aria-live="polite">{picking?'Choose a point on the map.':message}</p>{busy&&<p>Loading postal data…</p>}{matches.length>0&&<ul aria-label="Postal point candidates">{matches.map(c=><li key={c}><button onClick={()=>void select(c)}>Select PIN {c}</button></li>)}</ul>}
  {target&&<><h3>PIN {target.postal_code}</h3><p>{target.status} · {target.offices.length} offices</p><details><summary>Postal sources and release</summary><p>{target.release.source_kind==='synthetic'?'Synthetic engineering data; these are not actual India boundaries.':'Selected source geometry and office records; source review and coverage validation remain pending.'}</p><p className="postal-release">Release {target.release.release_id}<br/>Boundary {target.release.boundary_release_id}</p>{target.release.sources.map(s=><p key={s.role}>{s.role}: {s.source_id}<br/>Source date: {s.effective_at??'Unknown'}</p>)}<ul>{target.offices.map((o,i)=><li key={i}>{o.name??o.source_office_id??'Office name unknown'}</li>)}</ul></details></>}
  <div className="postal-legend" aria-label="Postal highlight legend"><span className="selected">Selected PIN</span><span className="edge">Edge neighbour</span><span className="corner">Corner contact · dashed</span></div>
  {page&&<><p aria-label="Postal page count">Showing {features.length} of {page.total_count} {corners?'edge and corner contacts':'edge neighbours'}.</p><ul aria-label="Postal neighbours">{features.map(f=><li key={f.id} className={f.properties.relation==='POINT_CONTACT'?'corner':'edge'}><button onClick={()=>void select(f.properties.postal_code)}>Select PIN {f.properties.postal_code}</button><span>{f.properties.relation==='POINT_CONTACT'?'Corner contact · 0.00 m':'Shared edge · '+borderLength(f.properties.shared_border_m!)}</span></li>)}</ul>{page.next_cursor&&<button disabled={busy} onClick={()=>void more()}>Load more neighbours</button>}</>}
 </section>;
}
