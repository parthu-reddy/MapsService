import {useEffect,useRef,useState} from 'react';
import type {ExpressionSpecification,GeoJSONSource,Map as MapGL} from 'maplibre-gl';
import {otherRouteAt} from '../map/gestures';
import {type PublicSelection,RequestEpoch} from '../map/model';
import {borderLength,bounds,checkCode,checkGeometry,checkPage,PAGE_SIZE,postalMessages,postalRequest,validPIN,type PostalCode,type PostalFeature,type PostalPage} from '../map/postal';
import type {ReleaseClient} from '../map/release';
import {SkeletonRows} from '../map/SkeletonRows';
import {neighboursMessage,NO_PIN,officeName,splitOffices} from './pin';
import {COPY,LABEL} from '../shell/copy';

type Props={map:MapGL|null;release?:ReleaseClient;quiet?:boolean;onSelection?:(value:PublicSelection['pin'])=>void;restore?:PublicSelection['pin'];requestedPIN?:{code:string;sequence:number}|null;onSearch:()=>void};

/** One PIN: its offices, boundary, neighbours and sources. It has no field of its own; a PIN is opened from a search, a
 * place or a shared link, or by tapping a neighbour. While `quiet`, its areas leave the map to a route. */
export function PinLevel({map,onSelection,restore,requestedPIN,release,onSearch,quiet}:Props){
 const [corners,setCorners]=useState(!!restore?.corners),[busy,setBusy]=useState(false);
 const [message,setMessage]=useState(NO_PIN),[target,setTarget]=useState<PostalCode|null>(null),[geometry,setGeometry]=useState<PostalFeature|null>(null),[page,setPage]=useState<PostalPage|null>(null),[features,setFeatures]=useState<PostalFeature[]>([]);
 const epoch=useRef(new RequestEpoch()),controller=useRef<AbortController|null>(null),current=useRef({geometry,features,quiet}),actions=useRef({select:(_code:string)=>{}}),fit=useRef(false),asked=useRef('');
 current.current={geometry,features,quiet};
 function begin(){controller.current?.abort();const abort=new AbortController();controller.current=abort;const token=epoch.current.next();setBusy(true);return {signal:abort.signal,token};}
 const active=(token:number)=>epoch.current.current(token);
 function reset(){onSelection?.(undefined);setTarget(null);setGeometry(null);setPage(null);setFeatures([]);}
 function pageParams(t:PostalCode,include:boolean,cursor?:string){const p=new URLSearchParams({release_id:t.release.release_id,include_geometry:'true',format:'geojson',include_corners:String(include),limit:String(PAGE_SIZE)});if(cursor)p.set('cursor',cursor);return p;}
 async function select(code:string,include=corners,expectedRelease?:string){
  const {signal,token}=begin();reset();asked.current=code;setMessage(LABEL.loadingPostalBoundaryAnd);
  if(!validPIN(code)){setMessage(COPY.postal.digits);setBusy(false);return;}
  try{
   const t=checkCode(await postalRequest<PostalCode>(code,new URLSearchParams(),signal,release),code);if(!active(token))return;if(expectedRelease&&t.release.release_id!==expectedRelease)throw Error(COPY.postal.moved);setTarget(t);onSelection?.({code,release:t.release.release_id,corners:include});
   if(!t.geometry_available){setMessage(postalMessages.GEOMETRY_UNAVAILABLE);return;}
   const g=checkGeometry(await postalRequest<PostalFeature>(code+'/geometry',new URLSearchParams({release_id:t.release.release_id}),signal,release),code,t.release.boundary_release_id);if(!active(token))return;setGeometry(g);fit.current=!expectedRelease;
   if(!t.dataset_complete||t.state==='INCOMPLETE_DATASET'){setMessage(postalMessages.INCOMPLETE_DATASET);return;}
   const p=checkPage(await postalRequest<PostalPage>(code+'/neighbors',pageParams(t,include),signal,release),t);if(!active(token))return;
   if(!include&&p.features.some(f=>f.properties.relation==='POINT_CONTACT'))throw Error(LABEL.unexpectedCornerContactsRetry);
   setPage(p);setFeatures(p.features);setMessage(neighboursMessage(p.state));
  }catch(error){if(active(token)){onSelection?.(undefined);setTarget(null);setGeometry(null);setPage(null);setFeatures([]);setMessage(error instanceof Error?error.message:COPY.postal.unavailable);}}
  finally{if(active(token))setBusy(false);}
 }
 async function more(){if(!target||!page?.next_cursor)return;const t=target,old=page,loaded=features,{signal,token}=begin();
  try{const next=checkPage(await postalRequest<PostalPage>(t.postal_code+'/neighbors',pageParams(t,corners,old.next_cursor!),signal,release),t,old);if(!active(token))return;
   const all=[...loaded,...next.features];if(new Set(all.map(f=>f.id)).size!==all.length||all.length>next.total_count||(!next.next_cursor&&all.length!==next.total_count)||next.next_cursor===old.next_cursor)throw Error(LABEL.postalPagesAreInconsistent);
   setPage(next);setFeatures(all);setMessage(COPY.postal.moreNeighbours);
  }catch(error){if(active(token)){setPage(null);setFeatures([]);setMessage(error instanceof Error?error.message:COPY.postal.neighboursFailed);}}finally{if(active(token))setBusy(false);}
 }
 actions.current={select:code=>{void select(code);}};
 useEffect(()=>{if(restore)void select(restore.code,!!restore.corners,restore.release);},[]);
 useEffect(()=>{if(requestedPIN)void select(requestedPIN.code);},[requestedPIN]);
 useEffect(()=>()=>{epoch.current.next();controller.current?.abort();},[]);
 useEffect(()=>{if(!map)return;
  const install=()=>{if(!map.getSource('postal-explorer')){
    const token=(name:string)=>getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    const corner=token('--color-warning'),relation:ExpressionSpecification=['match',['get','relation'],'SELECTED',token('--color-info'),'POINT_CONTACT',corner,token('--color-success')];
    map.addSource('postal-explorer',{type:'geojson',data:{type:'FeatureCollection',features:[]}});
    map.addLayer({id:'postal-fill',type:'fill',source:'postal-explorer',paint:{'fill-color':relation,'fill-opacity':.22}});
    map.addLayer({id:'postal-outline',type:'line',source:'postal-explorer',filter:['!=',['get','relation'],'POINT_CONTACT'],paint:{'line-color':relation,'line-width':3}});
    map.addLayer({id:'postal-corners',type:'line',source:'postal-explorer',filter:['==',['get','relation'],'POINT_CONTACT'],paint:{'line-color':corner,'line-width':4,'line-dasharray':[2,2]}});
   }
   update();};
  const update=()=>{const {geometry:g,features:f,quiet:hidden}=current.current;const data=g&&!hidden?[{...g,properties:{...g.properties,relation:'SELECTED'}},...f]:[];(map.getSource('postal-explorer') as GeoJSONSource|undefined)?.setData({type:'FeatureCollection',features:data});if(g&&fit.current){fit.current=false;map.fitBounds(bounds([g,...f]),{padding:35,maxZoom:14,duration:0});}};
  const ensure=()=>{if(map.isStyleLoaded()&&!map.getSource('postal-explorer'))install();};
  if(map.isStyleLoaded())install();map.on('style.load',install);map.on('load',install);map.on('idle',ensure);
  return ()=>{map.off('style.load',install);map.off('load',install);map.off('idle',ensure);};
 },[map]);
 useEffect(()=>{if(!map?.getSource('postal-explorer'))return;const data=geometry&&!quiet?[{...geometry,properties:{...geometry.properties,relation:'SELECTED'}},...features]:[];(map.getSource('postal-explorer') as GeoJSONSource).setData({type:'FeatureCollection',features:data});
  if(geometry&&fit.current){fit.current=false;map.fitBounds(bounds([geometry,...features]),{padding:35,maxZoom:14,duration:0});}
 },[map,geometry,features,quiet]);
 useEffect(()=>{if(!map)return;const click=(event:{point:{x:number;y:number}})=>{if(!map.getLayer('postal-fill')||otherRouteAt(map,event.point)!==null)return;const hit=map.queryRenderedFeatures([event.point.x,event.point.y],{layers:['postal-fill']})[0];if(hit&&validPIN(hit.properties.postal_code))actions.current.select(hit.properties.postal_code);};map.on('click',click);return ()=>{map.off('click',click);};},[map]);
 const offices=target&&splitOffices(target.offices);
 return <section className="pin-level" aria-label={LABEL.postalExplorer}>
  {target&&<><h3>PIN {target.postal_code}</h3><p>{target.status} · {target.offices.length} offices</p></>}
  <p role="status" aria-label={LABEL.postalStatus} aria-live="polite">{message}</p>
  {busy&&<SkeletonRows/>}
  {!target&&!busy&&<button onClick={onSearch}>{LABEL.searchPinCodes}</button>}
  {offices&&offices.first.length>0&&<ul aria-label={LABEL.pinOffices}>{offices.first.map((o,i)=><li key={i}>{officeName(o)}</li>)}</ul>}
  {offices&&offices.rest.length>0&&<details key={target!.postal_code}><summary>{LABEL.allOffices}</summary><ul>{offices.rest.map((o,i)=><li key={i}>{officeName(o)}</li>)}</ul></details>}
  {(target||busy)&&<label><input type="checkbox" checked={corners} onChange={e=>{setCorners(e.target.checked);void select(target?.postal_code??asked.current,e.target.checked);}}/>Include corner contacts</label>}
  {page&&<><p aria-label={LABEL.postalPageCount}>Showing {features.length} of {page.total_count} {corners?'edge and corner contacts':'edge neighbours'}.</p><ul aria-label={LABEL.postalNeighbours}>{features.map(f=><li key={f.id} className={f.properties.relation==='POINT_CONTACT'?'corner':'edge'}><button onClick={()=>void select(f.properties.postal_code)}>Select PIN {f.properties.postal_code}</button><span>{f.properties.relation==='POINT_CONTACT'?LABEL.cornerContact000:'Shared edge · '+borderLength(f.properties.shared_border_m!)}</span></li>)}</ul>{page.next_cursor&&<button disabled={busy} onClick={()=>void more()}>{LABEL.loadMoreNeighbours}</button>}</>}
  {geometry&&<div className="postal-legend" aria-label={LABEL.postalHighlightLegend}><span className="selected">{LABEL.selectedPin}</span><span className="edge">{LABEL.edgeNeighbour}</span><span className="corner">{LABEL.cornerContactDashed}</span></div>}
  {target&&<details><summary>{LABEL.postalSourcesAndRelease}</summary><p>{target.release.source_kind==='synthetic'?LABEL.syntheticEngineeringDataThese:'Selected source geometry and office records; source review and coverage validation remain pending.'}</p><p className="postal-release">Release {target.release.release_id}<br/>Boundary {target.release.boundary_release_id}</p>{target.release.sources.map(s=><p key={s.role}>{s.role}: {s.source_id}<br/>Source date: {s.effective_at??LABEL.unknown}</p>)}</details>}
 </section>;
}
