import {AnalysisPanel,RelationsPanel,SavedRoutePanel} from './LazyPanels';
import type {RouteSelection} from './analyses';
import {PrivateAreas} from './PrivateAreas';
import {observeMapResources} from './resource-observer';
import {publicJSON} from './release';
import type {ReleaseClient} from './release';
import {useEffect,useRef,useState} from 'react';
import {Map as MapGL,LngLat,addProtocol,NavigationControl,ScaleControl,AttributionControl,Marker,type MapGeoJSONFeature,type RequestParameters} from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import {VerifiedAssets,checkRelease,loadVerified,readRelease,type AssetRelease} from '../map-assets/load';
import {coordinate,DEFAULT_FILTERS,DEFAULT_VIEW,HIGHWAYS,parseView,publicReference,RequestEpoch,validateFilters,viewLink,type Filters,type Theme,type View} from './model';
import './workspace.css';
import {PostalExplorer} from './PostalExplorer';
import {RoutePanel} from './RoutePanel';
import {BoundarySearch} from './PrivateBoundaryLookup';
import type {EndpointChoice} from './discovery';
import {recalledView,rememberView,forgetView} from './view-state';
import {type PublicSelection} from './model';
import {AreaStudio} from '../areas/LazyAreaStudio';
import {RoadPanel} from '../roads/LazyRoadPanel';
import {CanonicalFeature} from './CanonicalFeature';
import {locationFix} from './location';
import {countryMap,type CountryMap} from './country';
import {countryStyle} from '../countryStyle';
import type {MapScope} from './model';
import type {ExpressionSpecification,FilterSpecification,StyleSpecification} from 'maplibre-gl';
import {TerrainControl} from './TerrainControl';
import {terrainPrefix} from './terrain';

addProtocol('verified',loadVerified);
type Selection={ref:string;layer:string;properties:Record<string,unknown>;release:string};
type StateBoundary={id:string;name:string};
const stateBoundary:ExpressionSpecification=['all',['==',['get','class'],'administrative'],['==',['get','admin_level'],'4']];
function initial():ReturnType<typeof parseView>&{error:string}{try{return {...parseView(location.search||recalledView()),error:''};}catch{return {view:DEFAULT_VIEW,filters:DEFAULT_FILTERS,error:'This view link is invalid. The default public view is shown.'};}}
/** With a static releaseURL the basemap comes from the public map services; an attached national release then serves
 * search, postal and directions only, beside it. Without a releaseURL the release serves the whole map. */
export function Workspace({releaseURL,release,countryURL,countryRouting=false,countrySearch=false,terrainURL,searchAvailable=true,notices=[],assets:startupAssets}:{releaseURL:string;release?:ReleaseClient;countryURL?:string;countryRouting?:boolean;countrySearch?:boolean;terrainURL?:string;searchAvailable?:boolean;notices?:string[];assets?:AssetRelease|null}){
 const national=!!release&&!!releaseURL,publicOnly=!!release&&!releaseURL;
 const [routeCalculation,setRouteCalculation]=useState<RouteSelection|null>(null);
 const [savedSelection,setSavedSelection]=useState<{id:string;sequence:number}|null>(null);
 const [searchPicking,setSearchPicking]=useState(false),[endpointChoice,setEndpointChoice]=useState<EndpointChoice|null>(null);
 const [postalMap,setPostalMap]=useState<MapGL|null>(null),[routePick,setRoutePick]=useState<number|null>(null);
 const [start]=useState(initial);
 const [scope,setScope]=useState<MapScope>(start.mapScope??(countryURL?'india':'regional'));
 const isCountry=scope==='india';
 const [country,setCountry]=useState<CountryMap|null>(null);
 const fitCountry=useRef(!!countryURL&&!start.mapScope&&!location.search);
 const styledMap=useRef<MapGL|null>(null);
 const baseLayerFilters=useRef(new globalThis.Map<string,FilterSpecification|undefined>());
 const [states,setStates]=useState<StateBoundary[]>([]);
 const [stateFilter,setStateFilter]=useState('');
 const stateFilterRef=useRef(stateFilter);
 stateFilterRef.current=stateFilter;
 const [pinRef,setPinRef]=useState<PublicSelection['pin']>(start.selection?.pin),[searchRef,setSearchRef]=useState<PublicSelection['search']>(start.selection?.search),[tileRef,setTileRef]=useState<PublicSelection['tile']>(start.selection?.tile),[requestedPIN,setRequestedPIN]=useState<{code:string;sequence:number}|null>(null);
 const publicSelection={pin:pinRef,search:searchRef,tile:tileRef};const tileSelection=useRef(tileRef);tileSelection.current=tileRef;
 const [theme,setTheme]=useState<Theme>(start.view.theme),[filters,setFilters]=useState<Filters>(start.filters);
 const [status,setStatus]=useState('Checking public map resources…'),[ready,setReady]=useState(false),[retry,setRetry]=useState(0);
 const [selection,setSelection]=useState<Selection|null>(null),[selectionState,setSelectionState]=useState('Select a road or place on the map.');
 const restoredTile=useRef(false),firstFilters=useRef(true);
 const [visible,setVisible]=useState<Selection[]>([]),tileRelease=useRef('');
 const [coords,setCoords]=useState<[string,string]>([String(start.view.lon),String(start.view.lat)]),[coordMessage,setCoordMessage]=useState('Longitude first, then latitude.'),[picking,setPicking]=useState(false);
 const [locationState,setLocationState]=useState('Your location is used only when you choose Locate me.'),[locating,setLocating]=useState(false),[share,setShare]=useState(''),[view,setView]=useState<View>(start.view);
 const container=useRef<HTMLDivElement>(null),mapStage=useRef<HTMLElement>(null),map=useRef<MapGL|null>(null),filterRef=useRef(filters),pickingRef=useRef(picking),viewRef=useRef(view),locationTimer=useRef<ReturnType<typeof setTimeout>|undefined>(undefined);
 const epoch=useRef(new RequestEpoch()),locationEpoch=useRef(new RequestEpoch()),marker=useRef<Marker|null>(null),sensitiveLocation=useRef(false);
 // Save the public camera before an authorized private projection moves it.
 // Keep the pause synchronous so a fit or style event cannot persist it.
 const publicCamera=useRef<View|null>(null);
 const [privateFocus,setPrivateFocus]=useState(false);
 function beginPrivateFocus(){
  if(publicCamera.current)return;
  publicCamera.current={...viewRef.current};
  setPrivateFocus(true);
  setShare('');
 }
 function returnToPublicView(){
  const saved=publicCamera.current,m=map.current;
  if(!saved||!m||sensitiveLocation.current||locating)return;
  m.stop();
  m.jumpTo({center:[saved.lon,saved.lat],zoom:saved.zoom,bearing:saved.bearing,pitch:saved.pitch});
  const centre=m.getCenter();
  const restored={lon:centre.wrap().lng,lat:centre.lat,zoom:m.getZoom(),bearing:m.getBearing(),pitch:m.getPitch(),theme};
  publicCamera.current=null;
  viewRef.current=restored;
  setView(restored);
  setPrivateFocus(false);
 }
 function clearLocation(message='Location cleared. You can browse and pick coordinates; sharing stays paused after a location fix.'){
  locationEpoch.current.next();clearTimeout(locationTimer.current);marker.current?.remove();marker.current=null;setLocating(false);setLocationState(message);
 }
 useEffect(()=>{
  let disposed=false,permission:PermissionStatus|undefined;
  const changed=()=>{if(permission?.state==='denied')clearLocation('Location permission denied or revoked. Location cleared; pick coordinates to continue.');};
  void navigator.permissions?.query({name:'geolocation'}).then(value=>{if(!disposed){permission=value;permission.addEventListener('change',changed);}}).catch(()=>{});
  return ()=>{disposed=true;permission?.removeEventListener('change',changed);};
 },[]);
 filterRef.current=filters;pickingRef.current=picking;viewRef.current=view;
 function applyFilters(m:MapGL){
  const f=validateFilters(filterRef.current);
  for(const layer of m.getStyle().layers){
   if(!('source-layer' in layer)||!['roads','boundaries'].includes(String(layer['source-layer'])))continue;
   const id=layer.id;
   if(!baseLayerFilters.current.has(id))baseLayerFilters.current.set(id,m.getFilter(id) as FilterSpecification|undefined);
   const original=baseLayerFilters.current.get(id);
   if(layer['source-layer']==='roads'){
    const filter:FilterSpecification=['in',['get','class'],['literal',f.highways]];
    m.setLayoutProperty(id,'visibility',f.roads?'visible':'none');
    m.setFilter(id,(original?['all',original,filter]:filter) as FilterSpecification);
    continue;
   }
   const selected=stateFilterRef.current;
   if(!selected){m.setFilter(id,original);continue;}
   const otherBoundaries:ExpressionSpecification=['!',stateBoundary];
   const filter:FilterSpecification=selected==='hidden'?otherBoundaries:
    ['any',otherBoundaries,['==',['get','feature_ref'],selected]];
   m.setFilter(id,(original?['all',original,filter]:filter) as FilterSpecification);
  }
  if(m.getLayer('pois'))m.setLayoutProperty('pois','visibility',f.pois?'visible':'none');
 }
 // MapLibre can emit idle repeatedly with an identical camera. Invalidate a
 // created link only when its public view operands actually change.
 useEffect(()=>{if(!publicCamera.current&&!sensitiveLocation.current&&!locating)rememberView(view,filters,publicSelection,countryURL?scope:undefined);setShare('');},[view.lon,view.lat,view.zoom,view.bearing,view.pitch,view.theme,filters,pinRef,searchRef,tileRef,scope,countryURL]);
 // isStyleLoaded() stays false until every tile has arrived, so it would drop a filter changed while the map loads.
 useEffect(()=>{const m=map.current;if(m&&styledMap.current===m)applyFilters(m);
  if(firstFilters.current)firstFilters.current=false;else{tileSelection.current=undefined;setTileRef(undefined);}
  setVisible([]);setSelection(null);setSelectionState('Filters changed. Select a visible feature.');
 },[filters,stateFilter]);
 useEffect(()=>{
  const token=epoch.current.next(),abort=new AbortController();let m:MapGL|undefined,verified:VerifiedAssets|undefined,failed=false;
  restoredTile.current=false;setReady(false);setStatus('Checking public map resources…');setShare('');setSelection(null);setVisible([]);
  void(async()=>{
   try{
    let mapURL=releaseURL,expectedTileJSON:string|undefined,regionalBounds:[[number,number],[number,number]]|undefined;
    let selectedCountry:CountryMap|undefined;
    if(isCountry){if(!countryURL)throw Error('India basemap is not configured for this workspace.');selectedCountry=await countryMap(countryURL,abort.signal);mapURL=selectedCountry.assetRelease;setCountry(selectedCountry);}
    if(release&&!releaseURL&&!isCountry){
     const entry=await publicJSON(await release.request('tiles','map.json',abort.signal),4096);
     if(entry.version!==1||typeof entry.assets!=='string'||typeof entry.tilejson!=='string')throw Error('Invalid public map resources.');
     mapURL=release.resource(entry.assets);expectedTileJSON=release.resource(entry.tilejson);
     if(entry.bounds!==undefined){const b=entry.bounds;if(!Array.isArray(b)||b.length!==4||!b.every(Number.isFinite)||b[0]>=b[2]||b[1]>=b[3]||b[0]<-180||b[2]>180||b[1]<-85||b[3]>85)throw Error('Invalid regional map bounds.');regionalBounds=[[b[0],b[1]],[b[2],b[3]]];}
    }
    const configured=new URL(mapURL,location.href);
    if(configured.username||configured.password||configured.search||configured.hash||!(configured.protocol==='https:'||configured.protocol==='http:'&&['localhost','127.0.0.1'].includes(configured.hostname)))throw Error('Configure a trusted public map release URL.');
    const inSet=release&&!releaseURL&&!isCountry?async(raw:string,signal:AbortSignal)=>release.request('tiles',release.resource(raw).slice(release.pin!.services.tiles.length),signal):undefined;
    // The startup document already carries the release this build names; read release.json only when it does not.
    const known=!inSet&&startupAssets&&startupAssets.asset_url+'/release.json'===configured.href?checkRelease(startupAssets,configured.href):undefined;
    const assetRelease=known??await readRelease(configured.href,abort.signal,inSet);if(!epoch.current.current(token))return;
    const tiles=new URL(assetRelease.tilejson),assets=new URL(assetRelease.asset_url);
    if(tiles.origin!==assets.origin||tiles.search||tiles.hash||tiles.username||!/^\/.*public\/[a-f0-9]{64}\/basemap.json$/.test(tiles.pathname))throw Error('Invalid public tile release.');
    if(release&&!releaseURL&&!isCountry){release.resource(tiles.href);release.resource(assets.href);if(tiles.href!==expectedTileJSON)throw Error('Invalid public map resources.');}
    const tilePrefix=tiles.href.slice(0,tiles.href.lastIndexOf('/')+1),assetPrefix=assets.href+'/';
    let elevationPrefix:string|undefined;try{if(terrainURL&&!isCountry)elevationPrefix=terrainPrefix(terrainURL,location.origin);}catch{/* Invalid optional elevation cannot take down public browsing. */}
    tileRelease.current=tiles.pathname.split('/').at(-2)!;
    if(selectedCountry&&tiles.pathname!=='/public/'+selectedCountry.archive+'/basemap.json')throw Error('India map archive identity changed.');
    const v=viewRef.current;
    const unavailable=()=>{if(epoch.current.current(token)){failed=true;verified?.mapLoad('resources_unavailable');setReady(false);setStatus('Map resources could not be loaded. Check the release and retry.');}};
    const checked=verified=new VerifiedAssets(assetRelease,unavailable,inSet);
    let style:string|StyleSpecification=assetPrefix+'styles/'+theme+'.json';
    if(isCountry)style=countryStyle(JSON.parse(new TextDecoder().decode(await checked.bytes('styles/'+theme+'.json',abort.signal))));
    if(!epoch.current.current(token))return;
    baseLayerFilters.current.clear();
    // A regional source limits supported centre coordinates. Requiring the
    // entire viewport to fit its footprint shifts valid edge selections away
    // from their own source geometry, even when fitBounds requests its centre.
    const centerBounds=!isCountry&&release?.pin?.synthetic===false?regionalBounds:undefined;
    try{m=new MapGL({container:container.current!,trackResize:true,style,center:[v.lon,v.lat],zoom:v.zoom,bearing:v.bearing,pitch:v.pitch,minZoom:regionalBounds?8:0,maxZoom:22,maxBounds:regionalBounds,maxPitch:60,attributionControl:false,localIdeographFontFamily:false,
     transformConstrain:centerBounds?(p,z)=>({center:new LngLat(Math.max(centerBounds[0][0],Math.min(centerBounds[1][0],p.lng)),Math.max(centerBounds[0][1],Math.min(centerBounds[1][1],p.lat))),zoom:Math.max(8,Math.min(22,z))}):undefined,
     // MapLibre 6.15's declaration omits Fetch's valid "omit" value. Keep it
     // at runtime so same-origin public maps also send no account cookies.
     transformRequest:raw=>{const elevation=elevationPrefix&&new URL(raw,location.href).href.startsWith(elevationPrefix);const url=new URL(release&&!releaseURL&&!isCountry&&!elevation?release.resource(raw):raw,location.href);if(url.username||url.password||url.search||url.hash||![tilePrefix,assetPrefix,...(elevationPrefix?[elevationPrefix]:[])].some(prefix=>url.href.startsWith(prefix)))throw Error('Unapproved public map resource.');return {url:checked.owns(url.href)?checked.url(url.href):url.href,credentials:'omit'} as unknown as RequestParameters;}});}catch{checked.mapLoad('graphics_unavailable');throw Error('Map graphics are unavailable. Search, directions and coordinate forms remain available. Retry map after graphics support returns.');}
    m.once('load',()=>{if(epoch.current.current(token)&&!failed)checked.mapLoad(null);});
    observeMapResources(m,'workspace');map.current=m;setPostalMap(m);m.addControl(new NavigationControl({visualizePitch:true}));m.addControl(new ScaleControl({unit:'metric'}));m.addControl(new AttributionControl({compact:false}));
    m.getCanvas().setAttribute('aria-label','Interactive public map');m.getCanvas().setAttribute('aria-describedby','map-keyboard-help');
    const current=m;
    if(isCountry&&fitCountry.current){fitCountry.current=false;current.once('load',()=>{if(epoch.current.current(token))current.fitBounds([[67,5],[99,38]],{padding:35,duration:0});});}
    let interactive=false,graphicsLost=false,refreshStates=true;
    current.on('style.load',()=>{if(epoch.current.current(token)){styledMap.current=current;applyFilters(current);}});
    current.on('error',event=>{if('sourceId' in event&&typeof event.sourceId==='string'&&event.sourceId.startsWith('maps-elevation'))return;unavailable();});
    current.on('webglcontextlost',()=>{if(epoch.current.current(token)){graphicsLost=true;interactive=false;setReady(false);setStatus('Map graphics were interrupted. Forms and results are retained. Restore graphics or Retry map.');}});
    current.on('webglcontextrestored',()=>{if(epoch.current.current(token)){graphicsLost=false;setStatus('Restoring map graphics…');}});
    current.on('idle',()=>{
     if(!epoch.current.current(token)||failed||graphicsLost)return;
     interactive=true;const c=current.getCenter();setView({lon:c.wrap().lng,lat:c.lat,zoom:current.getZoom(),bearing:current.getBearing(),pitch:current.getPitch(),theme});setReady(true);setStatus((theme==='dark'?'Dark':'Streets')+' map ready.');
     if(refreshStates&&current.getSource('basemap')){
      refreshStates=false;
      const available=new globalThis.Map<string,StateBoundary>();
      for(const {properties} of current.querySourceFeatures('basemap',{sourceLayer:'boundaries',filter:stateBoundary})){
       const id=publicReference(properties);
       if(id)available.set(id,{id,name:typeof properties.name==='string'&&properties.name?properties.name:id});
      }
      setStates(previous=>{
       const selected=previous.find(state=>state.id===stateFilterRef.current);
       if(selected&&!available.has(selected.id))available.set(selected.id,selected);
       return [...available.values()].sort((a,b)=>a.name.localeCompare(b.name)||a.id.localeCompare(b.id));
      });
     }
     // Rehydrate at most once for this map instance. Later idles must never
     // restore a selection cleared by user movement or presentation changes.
     if(restoredTile.current)return;restoredTile.current=true;
     const ref=tileSelection.current;if(!ref)return;
     const hit=tileRelease.current===ref.release?current.queryRenderedFeatures().find(f=>publicReference(f.properties)===ref.id):undefined;
     if(hit){setSelection({ref:ref.id,layer:hit.sourceLayer??'',properties:{...hit.properties},release:ref.release});setSelectionState('Public tile selection restored from the pinned release.');}
     else{setTileRef(undefined);setSelectionState('The selected tile feature is unavailable in this view or release. Select it again.');}
    });
    current.on('movestart',()=>{if(epoch.current.current(token)){interactive=false;restoredTile.current=true;tileSelection.current=undefined;setTileRef(undefined);setReady(false);setStatus('Updating map view…');setVisible([]);setSelection(null);setSelectionState('View changed. Select a feature in the current view.');}});
    current.on('moveend',()=>{if(!epoch.current.current(token))return;refreshStates=true;const c=current.getCenter();setView({lon:c.wrap().lng,lat:c.lat,zoom:current.getZoom(),bearing:current.getBearing(),pitch:current.getPitch(),theme});setShare('');});
    current.on('click',event=>{
     if(!epoch.current.current(token))return;
     if(!interactive){setSelectionState('The view is updating. Select a feature when it is ready.');return;}
     if(pickingRef.current){setCoords([String(event.lngLat.lng),String(event.lngLat.lat)]);setCoordMessage('Picked longitude and latitude.');setPicking(false);return;}
     const features=current.queryRenderedFeatures([[event.point.x-4,event.point.y-4],[event.point.x+4,event.point.y+4]],{layers:current.getStyle().layers.filter(layer=>'source-layer' in layer&&['roads','pois','buildings','water','land','boundaries','labels'].includes(String(layer['source-layer']))).map(layer=>layer.id)});
     const hit=features.find((f:MapGeoJSONFeature)=>publicReference(f.properties));
     if(!hit){setTileRef(undefined);setSelection(null);setSelectionState('No public feature at this point in this release.');return;}
     setSelection({ref:publicReference(hit.properties)!,layer:hit.sourceLayer??'',properties:{...hit.properties},release:tiles.pathname.split('/').at(-2)!});setTileRef({id:publicReference(hit.properties)!,release:tiles.pathname.split('/').at(-2)!});setSelectionState('Display attributes from the pinned public tile release.');
    });
    // Permission is requested only by the Locate button, below. No watchPosition.
   }catch(error){if(epoch.current.current(token)&&!abort.signal.aborted){setReady(false);setStatus(error instanceof Error?error.message:'Map unavailable. Retry map.');}}
  })();
  return ()=>{epoch.current.next();locationEpoch.current.next();clearTimeout(locationTimer.current);abort.abort();marker.current?.remove();marker.current=null;m?.remove();verified?.close();map.current=null;styledMap.current=null;setPostalMap(null);setLocating(false);};
 },[releaseURL,release,countryURL,scope,theme,retry,terrainURL,startupAssets]);
 function goToCoordinate(){try{const p=coordinate(...coords);map.current?.jumpTo({center:p,...(isCountry?{zoom:Math.max(14,map.current.getZoom())}:{})});setCoordMessage(Math.abs(p[1])>85.051129?'Coordinate retained; the map view stops at the Mercator latitude limit.':'Coordinate shown without rounding your input.');}catch(error){setCoordMessage(error instanceof Error?error.message:'Invalid coordinate.');}}
 function locate(){forgetView();marker.current?.remove();marker.current=null;
  if(!window.isSecureContext){setLocationState('Location requires a secure connection. You can still browse and pick coordinates.');return;}
  if(!navigator.geolocation){setLocationState('Location is unsupported. You can still browse and pick coordinates.');return;}
  setShare('');setLocating(true);setLocationState('Waiting for location permission…');const token=locationEpoch.current.next();
  const finish=(message:string)=>{if(!locationEpoch.current.current(token))return false;locationEpoch.current.next();clearTimeout(timer);setLocating(false);setLocationState(message);return true;};
  const timer=setTimeout(()=>finish('Location timed out. Try again or pick coordinates.'),10000);
  locationTimer.current=timer;
  navigator.geolocation.getCurrentPosition(position=>{
   if(!locationEpoch.current.current(token))return;
   let fix:ReturnType<typeof locationFix>;try{fix=locationFix(position);}catch(error){finish((error as Error).message);return;}
   const current=map.current,outside=isCountry?(fix.point[0]<67||fix.point[0]>99||fix.point[1]<5||fix.point[1]>38):current?.getMaxBounds()?.contains(fix.point)===false;
   if(finish(outside?(isCountry?'Your location is outside this India basemap extract and cannot be shown here. View sharing remains paused.':'Your location is outside this preview’s Bengaluru map coverage and cannot be shown here. You can still browse and pick coordinates. View sharing remains paused.'):fix.message)){sensitiveLocation.current=true;marker.current?.remove();if(current&&!outside){marker.current=new Marker({color:'#156a69'}).setLngLat(fix.point).addTo(current);current.jumpTo({center:fix.point,zoom:14});mapStage.current?.focus();}}
  },error=>{finish(error.code===1?'Location permission denied. You can still browse and pick coordinates.':error.code===3?'Location timed out. Try again or pick coordinates.':'Location unavailable. You can still browse and pick coordinates.');},{enableHighAccuracy:false,timeout:8000,maximumAge:0});
 }
 function changeScope(next:MapScope){if(next===scope)return;clearLocation();setPinRef(undefined);setSearchRef(undefined);setTileRef(undefined);setShare('');setStateFilter('');setStates([]);fitCountry.current=next==='india';const v={...DEFAULT_VIEW,theme};viewRef.current=v;publicCamera.current=null;setPrivateFocus(false);setView(v);setCoords([String(v.lon),String(v.lat)]);setScope(next);}
 function changeTheme(next:Theme){if(next!==theme){locationEpoch.current.next();setLocating(false);setView({...viewRef.current,theme:next});setTheme(next);}}
 function browseFeatures(){const current=map.current;if(!current||styledMap.current!==current)return;
  const items=new globalThis.Map<string,Selection>();
  for(const feature of current.queryRenderedFeatures()){const ref=publicReference(feature.properties);if(ref&&!items.has(ref))items.set(ref,{ref,layer:feature.sourceLayer??'',properties:{...feature.properties},release:tileRelease.current});}
  const ordered=[...items.values()].sort((a,b)=>a.ref.localeCompare(b.ref));setVisible(isCountry?ordered.slice(0,200):ordered);setSelectionState(isCountry&&items.size>200?'Showing the first 200 of '+items.size+' visible features. Zoom in to narrow the list.':items.size?'Choose a visible feature below.':'No public features in this view.');
 }
 return <><nav className="workspace-shortcuts" aria-label="Workspace shortcuts"><a href="#map-viewport">Skip to map</a><a href="#map-tools">Skip to map tools</a><a href="#feature-details">Skip to feature details</a></nav><div className="workspace">
  <aside id="map-tools" tabIndex={-1} className="map-sidebar" aria-label="Map tools"><div className="eyebrow">EXPLORE THE MAP</div><h1>A closer look.</h1><p className="map-intro">Choose what you see. Select a place to discover its details.</p>{national?<p aria-label="National services scope">India address, place and nearby-place search, PIN lookup with neighbours and road directions come from the national release. Results identify their OpenStreetMap source; source and address review remain pending.</p>:release?.pin?.synthetic===false&&<p aria-label="Regional map scope">{countrySearch?(countryRouting?'India development directions and place search. Results identify their source; PIN boundary availability follows the selected source; nearby POIs remain regional. Complete addresses and source quality review remain pending.':'India development place search. Results identify their source; PIN boundary availability follows the selected source; nearby POIs remain regional. Complete addresses and source quality review remain pending.'):countryRouting?'India development directions · source access checked. Coverage and road-law review pending. Search and postal data remain Bengaluru-only.':'Bengaluru local development region · source admission pending. Search and directions use this region; postal data is incomplete.'}</p>}<p id="map-keyboard-help" className="map-intro">On the map, use arrow keys to pan, +/− to zoom, and Shift + arrows to rotate or tilt. Use coordinate fields and Browse visible features for a keyboard alternative.</p>
   {countryURL&&<fieldset><legend>Map coverage</legend><label>Basemap<select aria-label="Map coverage" value={scope} onChange={e=>changeScope(e.target.value as MapScope)}><option value="india">India basemap</option><option value="regional">Bengaluru detail</option></select></label>{isCountry&&<><button onClick={()=>map.current?.fitBounds([[67,5],[99,38]],{padding:35,duration:0})}>Show India</button><p aria-label="India basemap scope">India OSM basemap · {country?.omissions.toLocaleString('en-IN')??'Checking'} polygon shapes omitted and recorded. {countrySearch?'Place search includes country development data. Directions use the India development graph when available. PIN boundary availability follows the selected source; nearby POIs remain regional.':countryRouting?'Directions use the India development graph. Search and postal data remain limited to Bengaluru.':'Search, directions and postal data remain limited to Bengaluru.'}</p></>}</fieldset>}
   <fieldset><legend>Map style</legend><div className="style-options">{(['streets','dark'] as const).map(t=><button key={t} aria-pressed={theme===t} onClick={()=>changeTheme(t)}>{t==='streets'?'Streets':'Dark'}</button>)}</div></fieldset>
   <TerrainControl map={postalMap} url={isCountry?undefined:terrainURL}/>
   <fieldset><legend>Layers</legend><label><input type="checkbox" checked={filters.roads} onChange={e=>setFilters({...filters,roads:e.target.checked})}/>Roads</label><label><input type="checkbox" checked={filters.pois} onChange={e=>setFilters({...filters,pois:e.target.checked})}/>Places of interest</label>{!publicOnly?<PrivateAreas map={postalMap}/>:<label><input type="checkbox" disabled/>My areas <small>Private overlays await the identity connection</small></label>}<label>State<select aria-label="State" value={stateFilter} disabled={!ready} onChange={e=>setStateFilter(e.target.value)}><option value="">All state boundaries</option><option value="hidden">Hide state boundaries</option>{states.map(state=><option key={state.id} value={state.id}>{state.name}</option>)}</select></label></fieldset>
   <details><summary>Highway classes</summary><div className="highways">{HIGHWAYS.map(h=><label key={h}><input type="checkbox" checked={filters.highways.includes(h)} onChange={e=>setFilters({...filters,highways:e.target.checked?[...filters.highways,h]:filters.highways.filter(x=>x!==h)})}/>{h}</label>)}</div></details>
   <fieldset><legend>Go to coordinates</legend><form onSubmit={e=>{e.preventDefault();goToCoordinate();}}><div className="coordinate-fields"><label>Longitude<input aria-label="Longitude" inputMode="decimal" value={coords[0]} onChange={e=>setCoords([e.target.value,coords[1]])}/></label><label>Latitude<input aria-label="Latitude" inputMode="decimal" value={coords[1]} onChange={e=>setCoords([coords[0],e.target.value])}/></label></div><button disabled={!ready}>Show coordinate</button></form><button aria-pressed={picking} disabled={!ready} onClick={()=>{setSearchPicking(false);setRoutePick(null);setPicking(!picking);}}>Pick on map</button><p role="status" aria-label="Coordinate status">{coordMessage}</p></fieldset>
   <button disabled={!ready||locating} onClick={locate}>Locate me</button><button disabled={!locating&&!sensitiveLocation.current&&!marker.current} onClick={()=>clearLocation()}>Clear location</button><p role="status" aria-label="Location status">{locationState}</p>
   <button disabled={!ready||privateFocus||sensitiveLocation.current||locating} onClick={()=>{if(!publicCamera.current&&!sensitiveLocation.current&&!locating)setShare(viewLink(location.origin+location.pathname,view,filters,publicSelection,countryURL?scope:undefined));}}>Create public view link</button>
   {privateFocus&&<><p role="status">Public links are paused while the map is focused on a private selection.</p><button disabled={!ready||locating||sensitiveLocation.current} onClick={returnToPublicView}>Return to public map view</button></>}{share&&<label>Public view link<input aria-label="Public view link" readOnly value={share} onFocus={e=>e.target.select()}/></label>}
   {!publicOnly&&<><RoadPanel map={postalMap} onPrivateFocus={beginPrivateFocus} onPointPick={()=>{setSearchPicking(false);setPicking(false);setRoutePick(null);}}/><AreaStudio releaseURL={releaseURL} workspaceMap={postalMap}/></>}<BoundarySearch available={searchAvailable||!!release} privateBoundaries={!publicOnly} postalBoundaries={!release||!!release.pin?.services.postal} countrySearch={countrySearch} release={release} restore={start.selection?.search} onSelection={setSearchRef} onPIN={!release||release.pin?.services.postal?code=>setRequestedPIN({code,sequence:(requestedPIN?.sequence??0)+1}):undefined} map={postalMap} picking={searchPicking} onPick={active=>{setPicking(false);setRoutePick(null);setSearchPicking(active);}} onEndpoint={setEndpointChoice}/><RoutePanel release={release} onSelection={setRouteCalculation} onSaved={id=>setSavedSelection(old=>({id,sequence:(old?.sequence??0)+1}))} map={postalMap} endpointChoice={endpointChoice} pickIndex={routePick} onPick={i=>{setSearchPicking(false);setPicking(false);setRoutePick(i);}}/>{!release&&<><SavedRoutePanel calculation={routeCalculation} map={postalMap} requested={savedSelection} onPrivateFocus={beginPrivateFocus}/></>}{(!release||release.pin?.services.postal)&&<PostalExplorer release={release} restore={start.selection?.pin} requestedPIN={requestedPIN} onSelection={setPinRef} map={postalMap} coordinatePicking={picking||searchPicking||routePick!==null} onStartPointPick={()=>{setSearchPicking(false);setPicking(false);setRoutePick(null);}}/>}{!release&&<><RelationsPanel/><AnalysisPanel selection={routeCalculation} map={postalMap}/></>}<details className="capability"><summary>Map availability</summary>{!isCountry&&release?.pin?.source_times?.tiles&&<p aria-label="Basemap source date">Basemap source date {release.pin.source_times.tiles}</p>}<p>Native detail ends at z14; z15–22 enlarges existing detail.</p><p>{terrainURL&&!isCountry?'Terrain and hillshade require an activated elevation source. Satellite and hybrid remain unavailable without admitted imagery data.':'Terrain, hillshade, satellite and hybrid are unavailable without admitted elevation or imagery data.'}</p><p>Submit search to choose source-backed places. Advanced autocomplete is unavailable.</p>{notices.map(text=><p key={text} aria-label="Data notice">{text}</p>)}</details>
  </aside>
  <section id="map-viewport" ref={mapStage} tabIndex={-1} className="map-stage" aria-label="Public map"><div ref={container} className="map-canvas"/><div className="map-notice"><span role="status" aria-label="Map status">{status}</span><button onClick={()=>setRetry(n=>n+1)}>Retry map</button></div>{start.error&&<p className="view-error" role="alert">{start.error}</p>}<output className="view-readout" aria-label="Map view">{view.lon.toFixed(6)}, {view.lat.toFixed(6)} · z{view.zoom.toFixed(2)} · bearing {view.bearing.toFixed(1)}°</output></section>
  <section id="feature-details" tabIndex={-1} className="feature-inspector" aria-label="Feature inspector"><div className="eyebrow">FEATURE DETAILS</div><h2>{selection?String(selection.properties.name??'Unknown name'):'Discover this place'}</h2><p>{selectionState}</p><button disabled={!ready} onClick={browseFeatures}>Browse visible features</button><ul aria-label="Visible public features">{visible.map(f=><li key={f.ref}><button onClick={()=>{setSelection(f);setTileRef({id:f.ref,release:f.release});setSelectionState('Display attributes from the pinned public tile release.');}} aria-label={'Inspect '+f.ref}>{String(f.properties.name??'Unknown name')}<small>{f.ref}</small></button></li>)}</ul>{selection&&<dl><dt>Reference</dt><dd>{selection.ref}</dd><dt>Source</dt><dd>{isCountry||national?'OpenStreetMap · India basemap extract':release?.pin?.synthetic===false?'OpenStreetMap · regional development source':'OpenStreetMap-shaped synthetic fixture'}</dd><dt>Type</dt><dd>{String(selection.properties.osm_type)}</dd><dt>Layer</dt><dd>{selection.layer}</dd><dt>Release</dt><dd>{selection.release}</dd><dt>Address</dt><dd>{String(selection.properties.address??'Unknown')}</dd><dt>Class</dt><dd>{String(selection.properties.class??'Unknown')}</dd></dl>}{(publicOnly&&selection||searchRef)&&!(isCountry&&selection)&&<CanonicalFeature release={release} id={publicOnly&&selection?selection.ref:searchRef!.id} expected={publicOnly&&selection?undefined:searchRef}/>}{isCountry&&selection&&<p>Canonical source detail is not yet indexed for the India basemap. Display attributes above come from its separate archive.</p>}<p className="inspector-note">Details describe the selected display feature. Missing attributes stay unknown. Features outside loaded tiles may be unavailable; tile selection does not establish a deletion.</p></section>
 </div></>;
}
