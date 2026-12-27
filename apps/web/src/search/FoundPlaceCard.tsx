import {useEffect,useRef,type ComponentProps,type ReactNode} from 'react';
import type {GeoJSONSource,Map as MapGL} from 'maplibre-gl';
import {CanonicalFeature} from '../map/CanonicalFeature';
import {overturePlace} from '../map/model';
import {featureEndpoint,type EndpointChoice} from '../map/discovery';
import {PostalAtPoint} from './PostalAtPoint';
import type {ReleaseClient} from '../map/release';
import {AddressList,SearchProvenance} from '../map/SearchResult';
import {SkeletonRows} from '../map/SkeletonRows';
import {placeImage,placeImages} from '../map/place-images';
import {mapFont} from '../map/usePlacesInView';
import {boundsOf,uncover} from '../map/uncover';
import type {Target} from '../places/SavePlace';
import {PlaceFace,type Origin} from '../shell/PlaceFace';
import {ShareView} from '../shell/ShareView';
import {foundGroup,foundTitle} from './found';
import {groupNamed,kindWords} from './groups';
import {addressLine,placeHeading} from './results';
import {detailRows,featurePoint} from './details';
import type {Found} from './useFoundPlace';
import {COPY,LABEL} from '../shell/copy';

type Props={save?:(target:Target)=>ReactNode;map:MapGL|null;found:Found|null;shown:boolean;from:Origin;release?:ReleaseClient;countrySearch:boolean;postalAvailable:boolean;sharing:ComponentProps<typeof ShareView>;
 onDirections:(choice:EndpointChoice)=>void;onPIN?:(code:string)=>void;onCancel:()=>void;onSearch:()=>void};

/** The shape itself, and a point for its mark: a building has no point of its own. */
function featuresOf(found:Found,geometry:GeoJSON.Geometry):GeoJSON.Feature[]{
 const at=featurePoint(found.place!.feature),group=foundGroup(found),shape:GeoJSON.Feature={type:'Feature',properties:{},geometry};
 return [...(geometry.type==='Point'?[]:[shape]),...(at?[{type:'Feature' as const,properties:{name:foundTitle(found),...(groupNamed(group)?{group}:{})},geometry:{type:'Point' as const,coordinates:at}}]:[])];
}
/** The found place drawn on the map: its shape, and its mark with its name, larger than the marks around it. Each new one
 * that asks for it is brought into view once, and any other only where the sheet would cover it; a change of style only
 * draws it again. */
function useShape(map:MapGL|null,found:Found|null,shown:boolean){
 const draw=useRef(found);draw.current=found;const fitted=useRef(0);
 function update(m:MapGL){
  const current=draw.current,geometry=current?.place?.feature.geometry;
  (m.getSource('search-selection') as GeoJSONSource|undefined)?.setData({type:'FeatureCollection',features:geometry?featuresOf(current!,geometry as GeoJSON.Geometry):[]});
  if(current&&geometry&&current.fit&&fitted.current!==current.sequence){fitted.current=current.sequence;const box=boundsOf([geometry.coordinates]);if(box)m.fitBounds(box,{padding:40,maxZoom:16,duration:0});}
 }
 useEffect(()=>{if(!map)return;
  const install=()=>{if(!map.getSource('search-selection')){
    const token=(name:string)=>getComputedStyle(document.documentElement).getPropertyValue(name).trim(),mark=token('--color-maps-accent-ink'),rim=token('--color-white');
    map.addSource('search-selection',{type:'geojson',data:{type:'FeatureCollection',features:[]}});
    map.addLayer({id:'search-shape',type:'line',source:'search-selection',filter:['!=',['geometry-type'],'Point'],paint:{'line-color':mark,'line-width':4}});
    map.addLayer({id:'search-point',type:'circle',source:'search-selection',filter:['==',['geometry-type'],'Point'],paint:{'circle-color':mark,'circle-radius':['case',['has','group'],19,9],'circle-stroke-color':rim,'circle-stroke-width':2}});
    placeImages(map,rim);const font=mapFont(map);
    map.addLayer({id:'search-name',type:'symbol',source:'search-selection',filter:['==',['geometry-type'],'Point'],layout:{'icon-image':['case',['has','group'],['concat',placeImage(''),['get','group']],''],'icon-size':1.15,'icon-allow-overlap':true,'icon-ignore-placement':true,
     'text-field':['get','name'],...(font?{'text-font':font}:{}),'text-size':14,'text-max-width':10,'text-anchor':'top','text-offset':[0,1.7],'text-allow-overlap':true},paint:{'text-color':token('--color-ink'),'text-halo-color':token('--color-paper'),'text-halo-width':2}});
   }update(map);};
  if(map.isStyleLoaded())install();map.on('style.load',install);map.on('load',install);
  const ensure=()=>{if(map.isStyleLoaded()&&!map.getSource('search-selection'))install();};map.on('idle',ensure);
  return()=>{map.off('style.load',install);map.off('load',install);map.off('idle',ensure);};
 },[map]);
 useEffect(()=>{if(map?.getSource('search-selection'))update(map);},[map,found]);
 const place=found?.place;
 useEffect(()=>{
  const box=map&&shown&&place?.feature.geometry&&boundsOf([place.feature.geometry.coordinates]);if(!box)return;
  // The sheet reports its height, and the camera takes its padding, just after the level opens.
  const timer=setTimeout(()=>uncover(map,box),300);return()=>clearTimeout(timer);
 },[map,place,shown]);
}

/** A place found by a search or tapped on the map: the face all cards share, what the source says about it, and where that
 * came from. It also draws the place, and so stays mounted while there is none. */
export function FoundPlaceCard({map,found,shown,from,release,countrySearch,postalAvailable,sharing,onDirections,onPIN,onCancel,onSearch,save}:Props){
 useShape(map,found,shown);
 const choice=useRef(0);
 if(!found)return null;
 const {place,loading,sequence}=found;
 const status=<p role="status" aria-label={LABEL.searchStatus} aria-live="polite" className={place?'visually-hidden':undefined}>{found.message}</p>;
 if(!place)return <section className="found-place" aria-label={LABEL.selectedSearchDetail}>{status}{loading?<><SkeletonRows/><button onClick={onCancel}>{LABEL.cancelSearch}</button></>:<button onClick={onSearch}>{LABEL.searchAgain}</button>}</section>;
 const {feature,page,ref}=place,endpoint=featureEndpoint(feature,page.release),rows=detailRows(feature.details),{title,where}=placeHeading(feature),overture=overturePlace(feature.id);
 const line=addressLine(feature.address),address=where||(line===LABEL.stateUnknown?'':line);
 return <section className="found-place" aria-label={LABEL.selectedSearchDetail}>
  {status}
  <PlaceFace kind={kindWords(found.kind?.category??feature.category,foundGroup(found))} point={featurePoint(feature)} from={from} address={address} source={overture?COPY.places.fromOverture:COPY.places.fromOpenstreetmap} note={endpoint?undefined:COPY.search.noPoint}
   onDirections={endpoint?()=>onDirections({endpoint,destination:true,sequence:++choice.current}):undefined}
   actions={<>{endpoint&&save?.({point:endpoint.point,name:title,ref:feature.id})}{shown&&<ShareView {...sharing}/>}</>}/>
  {rows.length>0&&<section aria-label={LABEL.details}><dl>{rows.map(row=><div key={row.key}><dt>{row.term}</dt><dd>{
   row.href?<a href={row.href} {...row.key==='website'?{target:'_blank',rel:'noopener noreferrer nofollow'}:{}}>{row.lines[0]}</a>:row.lines.map((line,i)=><span key={i}>{line}</span>)}</dd></div>)}</dl></section>}
  {postalAvailable&&endpoint&&<section aria-label={LABEL.pinCode}><PostalAtPoint key={sequence} point={endpoint.point} release={release} onPIN={onPIN}/></section>}
  <details key={feature.id}><summary>{LABEL.aboutThisData}</summary>
   <AddressList address={feature.address}/>
   <p>{feature.id} · {feature.geometry_status}</p>
   {endpoint&&<p>Latitude, longitude: {endpoint.point[1]}, {endpoint.point[0]}</p>}
   <SearchProvenance overture={overture} page={page} release={release} countrySearch={countrySearch}/>
   <CanonicalFeature release={release} id={feature.id} expected={ref}/>
  </details>
 </section>;
}
