import {useEffect,useRef,useState,type ComponentProps,type ReactNode} from 'react';
import {Button,Chip,ChipRow} from '@labouffe/ui';
import type {GeoJSONSource,Map as MapGL} from 'maplibre-gl';
import {CanonicalFeature} from '../map/CanonicalFeature';
import {overturePlace} from '../map/model';
import {featureEndpoint,type EndpointChoice} from '../map/discovery';
import {PostalAtPoint} from './PostalAtPoint';
import type {ReleaseClient} from '../map/release';
import {AddressList,SearchProvenance} from '../map/SearchResult';
import {SkeletonRows} from '../map/SkeletonRows';
import {boundsOf} from '../map/uncover';
import type {Target} from '../places/SavePlace';
import {ShareView} from '../shell/ShareView';
import {CATEGORIES,categoryWords} from './categories';
import {detailRows,featurePoint,placeHeading} from './results';
import type {Found} from './useFoundPlace';
import {COPY,LABEL} from '../shell/copy';

type Props={save?:(target:Target)=>ReactNode;map:MapGL|null;found:Found|null;shown:boolean;release?:ReleaseClient;countrySearch:boolean;postalAvailable:boolean;sharing:ComponentProps<typeof ShareView>;
 onDirections:(choice:EndpointChoice)=>void;onPIN?:(code:string)=>void;onNearby:(category:string,point:[number,number])=>void;onCancel:()=>void;onSearch:()=>void};

/** The found place drawn on the map in the colours of the current theme. Each new one that asks for it is brought into
 * view once; a change of style only draws it again. */
function useShape(map:MapGL|null,found:Found|null){
 const draw=useRef(found);draw.current=found;const fitted=useRef(0);
 function update(m:MapGL){
  const current=draw.current,geometry=current?.place?.feature.geometry;
  (m.getSource('search-selection') as GeoJSONSource|undefined)?.setData({type:'FeatureCollection',features:geometry?[{type:'Feature',properties:{},geometry:geometry as GeoJSON.Geometry}]:[]});
  if(current&&geometry&&current.fit&&fitted.current!==current.sequence){fitted.current=current.sequence;const box=boundsOf([geometry.coordinates]);if(box)m.fitBounds(box,{padding:40,maxZoom:15,duration:0});}
 }
 useEffect(()=>{if(!map)return;
  const install=()=>{if(!map.getSource('search-selection')){
    const token=(name:string)=>getComputedStyle(document.documentElement).getPropertyValue(name).trim(),mark=token('--color-maps-accent-ink'),rim=token('--color-white');
    map.addSource('search-selection',{type:'geojson',data:{type:'FeatureCollection',features:[]}});
    map.addLayer({id:'search-shape',type:'line',source:'search-selection',filter:['!=',['geometry-type'],'Point'],paint:{'line-color':mark,'line-width':4}});
    map.addLayer({id:'search-point',type:'circle',source:'search-selection',filter:['==',['geometry-type'],'Point'],paint:{'circle-color':mark,'circle-radius':9,'circle-stroke-color':rim,'circle-stroke-width':2}});
   }update(map);};
  if(map.isStyleLoaded())install();map.on('style.load',install);map.on('load',install);
  const ensure=()=>{if(map.isStyleLoaded()&&!map.getSource('search-selection'))install();};map.on('idle',ensure);
  return()=>{map.off('style.load',install);map.off('load',install);map.off('idle',ensure);};
 },[map]);
 useEffect(()=>{if(map?.getSource('search-selection'))update(map);},[map,found]);
}

/** A place found by a search: what it is, what can be done with it, what the source says about it, and where that came
 * from. It also draws the place, and so stays mounted while there is none. */
export function FoundPlaceCard({map,found,shown,release,countrySearch,postalAvailable,sharing,onDirections,onPIN,onNearby,onCancel,onSearch,save}:Props){
 useShape(map,found);
 const choice=useRef(0),[copied,setCopied]=useState({sequence:0,message:''});
 if(!found)return null;
 const {place,loading,sequence}=found;
 const status=<p role="status" aria-label={LABEL.searchStatus} aria-live="polite">{found.message}</p>;
 if(!place)return <section className="found-place" aria-label={LABEL.selectedSearchDetail}>{status}{loading?<><SkeletonRows/><button onClick={onCancel}>{LABEL.cancelSearch}</button></>:<button onClick={onSearch}>{LABEL.searchAgain}</button>}</section>;
 const {feature,page,ref}=place,endpoint=featureEndpoint(feature,page.release),centre=featurePoint(feature),rows=detailRows(feature.details),kind=categoryWords(feature.category),{title,where}=placeHeading(feature),overture=overturePlace(feature.id),from=overture?LABEL.fromOverture:LABEL.fromOpenstreetmap;
 const directions=(destination:boolean)=>endpoint&&onDirections({endpoint,destination,sequence:++choice.current});
 async function copy(){const [lon,lat]=endpoint!.point;
  try{await navigator.clipboard.writeText(lat+', '+lon);setCopied({sequence,message:COPY.search.copied});}
  catch{setCopied({sequence,message:COPY.search.copyFailed});}
 }
 return <section className="found-place" aria-label={LABEL.selectedSearchDetail}>
  <h3>{title}</h3>
  {kind&&<p className="found-kind">{kind}</p>}
  {where&&<p className="found-where">{where}</p>}
  {!endpoint&&<p>{COPY.search.noPoint}</p>}
  <div className="place-actions" role="group" aria-label={LABEL.searchRouteEndpoint}>
   {endpoint&&<><Button variant="secondary" onClick={()=>directions(true)}>{LABEL.directionsToHere}</Button><Button variant="secondary" onClick={()=>directions(false)}>{LABEL.directionsFromHere}</Button><Button variant="secondary" onClick={()=>void copy()}>{LABEL.copy}</Button></>}
   {shown&&<ShareView {...sharing}/>}
  </div>
  {endpoint&&save?.({point:endpoint.point,name:title,ref:feature.id})}
  <p role="status" aria-label={LABEL.copyStatus}>{copied.sequence===sequence?copied.message:''}</p>
  {status}
  {rows.length>0&&<section aria-label={from}><h4>{from}</h4><dl>{rows.map(row=><div key={row.key}><dt>{row.term}</dt><dd>{
   row.href?<a href={row.href} {...row.key==='website'?{target:'_blank',rel:'noopener noreferrer nofollow'}:{}}>{row.lines[0]}</a>:row.lines.map((line,i)=><span key={i}>{line}</span>)}</dd></div>)}</dl></section>}
  {postalAvailable&&endpoint&&<section aria-label={LABEL.pinCode}><PostalAtPoint key={sequence} point={endpoint.point} release={release} onPIN={onPIN}/></section>}
  {centre&&<section aria-label={LABEL.nearby}><h4>{LABEL.nearby}</h4><ChipRow label={LABEL.placeCategories}>{CATEGORIES.map(c=><Chip key={c.value} icon={<c.icon size={16}/>} onClick={()=>onNearby(c.value,centre)}>{c.label}</Chip>)}</ChipRow></section>}
  <details key={feature.id}><summary>{LABEL.aboutThisData}</summary>
   <AddressList address={feature.address}/>
   <p>{feature.id} · {feature.geometry_status}</p>
   {endpoint&&<p>Latitude, longitude: {endpoint.point[1]}, {endpoint.point[0]}</p>}
   <SearchProvenance overture={overture} page={page} release={release} countrySearch={countrySearch}/>
   <CanonicalFeature release={release} id={feature.id} expected={ref}/>
  </details>
 </section>;
}
