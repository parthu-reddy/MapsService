import type {ReleaseClient} from '../map/release';
import type {RouteCapabilities} from '../map/directions';
import {useEffect,useLayoutEffect,useRef,useState,type CSSProperties} from 'react';
import {Button,surfaceStyle} from '@labouffe/ui';
import type {Map as MapGL} from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import type {AssetRelease} from '../map-assets/load';
import {DEFAULT_FILTERS,DEFAULT_VIEW,parseView,type MapScope} from '../map/model';
import {paintPage,startChoice,type StyleChoice} from '../map/theme';
import {recalledView} from '../map/view-state';
import {useCamera} from '../map/useCamera';
import {useLocation} from '../map/useLocation';
import {droppedPin,type Pin} from '../map/gestures';
import {pinMarker} from '../map/pin-marker';
import {useDropGestures,useMapGestures} from '../map/useMapGestures';
import {useMapInstance} from '../map/useMapInstance';
import {useMapStyle} from '../map/useMapStyle';
import type {BusinessPlace} from '../map/business-places';
import {businessAt,openGroup,useBusinessPlaces} from '../map/useBusinessPlaces';
import {useLinkedPlace} from '../map/useLinkedPlace';
import {placeAt,usePlacesInView} from '../map/usePlacesInView';
import {useSelection} from '../map/useSelection';
import {useSession} from '../Session';
import {useOnceNeeded} from '../lazy-panel';
import {foundGroup,foundTitle} from '../search/found';
import {PlaceChips,PlacesCount} from '../search/PlaceChips';
import {SearchBar} from '../search/LazySearchBar';
import type {PlaceInView} from '../map/discovery';
import {useServices} from '../services/useServices';
import {useTrip} from '../navigate/useTrip';
import {ControlCluster} from './ControlCluster';
import {KeyboardHelp} from './LazyKeyboardHelp';
import type {Connection} from './Levels';
import {featureName} from './feature-name';
import {Levels} from './LazyLevels';
import {levelFor,onSheet} from './navigation';
import {BELOW_PILL,CARD_WIDTH,EDGE,freeSpace,PILL_HEIGHT,WIDE} from './space';
import {useKeepInSight} from './useKeepInSight';
import {useMediaQuery} from './useMediaQuery';
import {useNavigation} from './useNavigation';
import {useTasks} from './useTasks';
import {keepSingleKeys,singleKeys,useShortcuts} from './shortcuts';
import {COPY,LABEL} from './copy';
import {hintDone,hintWanted} from './hints';
import {useOnline} from './useOnline';
// The typeface the shared tokens name, served from Maps itself.
import '@fontsource/plus-jakarta-sans/400.css';
import '@fontsource/plus-jakarta-sans/500.css';
import '@fontsource/plus-jakarta-sans/700.css';
import '@labouffe/ui/labouffe-ui.css';
import './shell.css';

function initial():ReturnType<typeof parseView>&{choice:StyleChoice;error:string}{
 try{const opened=parseView(location.search||recalledView());return {...opened,choice:startChoice(location.search,opened.view.theme),error:''};}
 catch{return {view:DEFAULT_VIEW,filters:DEFAULT_FILTERS,choice:startChoice('',DEFAULT_VIEW.theme),error:COPY.map.badLink};}
}
/** The whole application: the map fills the page and one sheet over it holds one task at a time. Every panel stays
 * mounted and only the current level is shown, so moving between levels loses no half-finished search, route or edit.
 *
 * With a static releaseURL the basemap comes from the public map services; an attached national release then serves
 * search, postal and directions only, beside it. Without a releaseURL the release serves the whole map, and with
 * `unavailable` there is nothing to build a map from: the shell says so. */
export function Shell({releaseURL,release,countryURL,countryRouting=false,countrySearch=false,terrainURL,searchAvailable=true,suggest=false,routes,notices=[],assets:startupAssets,connection,unavailable}:{releaseURL:string;unavailable?:{checking:boolean;retry:()=>void};release?:ReleaseClient;countryURL?:string;countryRouting?:boolean;countrySearch?:boolean;terrainURL?:string;searchAvailable?:boolean;suggest?:boolean;routes?:RouteCapabilities;notices?:string[];assets?:AssetRelease|null;connection?:Connection}){
 const publicOnly=!!release&&!releaseURL;
 // A link to a provider means nothing where there are no services.
 const [start]=useState(()=>{const opened=initial();return publicOnly&&opened.selection?.provider?{...opened,selection:{...opened.selection,provider:undefined}}:opened;});
 const [scope,setScope]=useState<MapScope>(start.mapScope??(countryURL?'india':'regional'));
 const isCountry=scope==='india',fitCountry=useRef(!!countryURL&&!start.mapScope&&!location.search);
 const container=useRef<HTMLDivElement>(null),mapStage=useRef<HTMLElement>(null),map=useRef<MapGL|null>(null);
 // The hooks run their effects in this order, and the map's own comes last: it is built from what the others hold.
 const place=useLocation({map,isCountry,onAsked:()=>camera.setShare(''),onShown:()=>mapStage.current?.focus()}),{locating}=place;
 const selected=useSelection(start.selection,isCountry),{references}=selected;
 const style=useMapStyle({map,start:{choice:start.choice,filters:start.filters},onFilters:selected.filtersChanged}),{theme,filters}=style;
 const camera=useCamera({map,start:{...start.view,theme},theme,filters,selection:references,scope:countryURL?scope:undefined,sensitiveLocation:place.sensitive,locating}),{view}=camera;
 // Set while a trip runs: nothing else on the page then answers a press or a key.
 const held=useRef<(()=>void)|null>(null);
 // The map keeps the first functions it is given, so what a tap opens is read through a ref.
 const tapped=useRef((_map:MapGL,_at:{x:number;y:number})=>{});
 const gestures=useMapGestures({wait:()=>{if(!held.current)selected.notReady();},select:(at,point)=>{if(!held.current)tapped.current(at,point);}});
 const built=useMapInstance({map,container,source:{releaseURL,release,countryURL,terrainURL,isCountry,assets:startupAssets},scope,fitCountry,style,camera,selection:selected,place,gestures});
 const {instance,country,ready}=built;
 // Without a release the same toast carries the news and the way to ask again, in the middle of the empty map. It gives no
 // reason: nothing published, a fault and a lost connection all end here.
 const status=unavailable?unavailable.checking?COPY.map.checking:COPY.map.down:built.status;
 const failed=!!unavailable||built.failed,holes=!failed&&built.holes,retry=unavailable?.retry??(holes?built.refill:built.retry);
 useLayoutEffect(()=>paintPage(theme),[theme]);
 function changeScope(next:MapScope){if(next===scope)return;place.clear();selected.forgetReferences();camera.setShare('');style.forgetStates();setPin(null);fitCountry.current=next==='india';camera.reset({...DEFAULT_VIEW,theme});setScope(next);}
 function browseFeatures(){const current=map.current;if(current&&style.styled.current===current)selected.browse(current);}
 const heading=useRef<HTMLHeadingElement>(null),navigation=useNavigation(levelFor(start.selection),heading,mapStage,()=>{if(place.locating||place.marker.current)place.clear();else place.dismiss();},held),{level,stack,detent,open,back,home,setDetent}=navigation,sheetUp=onSheet(level);
 const trip=useTrip({place,load:()=>import('../navigate/DrivingView').then(m=>m.DrivingView)}),driving=!!trip.trip;held.current=driving?trip.askToLeave:null;
 // The dropped pin lives here and nowhere else: history holds only the level's name, and nothing of it is stored.
 const [pin,setPin]=useState<Pin|null>(null),pins=useRef(0),pinned=stack.includes('pin');
 // No pin where the studio draws on the map.
 const canDrop=()=>level!=='studio'&&!driving;
 function dropPin(at:{wrap():{lng:number;lat:number}},saved=false){const {lng,lat}=at.wrap();navigator.vibrate?.(10);endHint();tasks.look();setPin(droppedPin(lng,lat,++pins.current,saved));open('pin');}
 const [hinting,setHinting]=useState(()=>hintWanted('press-hold'));
 function endHint(){if(!hinting)return;hintDone('press-hold');setHinting(false);}
 const tasks=useTasks({release,start:start.selection,scope,instance,location:place,selected,camera,navigation,pin,dropPinAt:(at,saved)=>dropPinAt(at,saved),removePin:()=>setPin(null)}),{found}=tasks;
 const dropAtCentre=()=>{if(map.current&&canDrop())dropPin(map.current.getCenter());};
 useDropGestures(instance,canDrop,dropPin);
 const dropPinAt=([lng,lat]:[number,number],saved?:boolean)=>dropPin({wrap:()=>({lng,lat})},saved);
 useEffect(()=>{if(!pinned)setPin(null);},[pinned]);
 // A reload or the browser's Forward can name the level when there is no pin to show.
 useEffect(()=>{if(level==='pin'&&!pin)back();},[level,pin,back]);
 useEffect(()=>{if(!instance||!pin)return;const marker=pinMarker(instance,pin.point);return()=>{marker.remove();};},[instance,pin]);
 useKeepInSight(instance,pin?.point,pin?.sequence);
 const work=useServices({map:instance,start:start.selection,onSelection:selected.setProvider,navigation,signIn:tasks.signIn});
 useKeepInSight(instance,work.provider?.point,work.provider?.point&&work.provider.id);
 const [help,setHelp]=useState(false),[single,setSingle]=useState(singleKeys),helpNeeded=useOnceNeeded(()=>help);
 /** The dialog gives its focus back as it closes, so what it opens comes after. */
 const leaveHelp=(then:()=>void)=>{setHelp(false);requestAnimationFrame(()=>requestAnimationFrame(then));};
 const chooseSingle=(on:boolean)=>{keepSingleKeys(on);setSingle(on);};
 // The field opens the search itself when it takes the focus.
 const search=()=>document.querySelector<HTMLInputElement>('.search-bar input')?.focus();
 useShortcuts({search,layers:()=>open('layers'),locate:()=>{if(!place.locating&&(ready||place.shown))void place.locate();},pin:dropAtCentre,help:()=>setHelp(true)},single&&!driving);
 const shows=filters.show,ours=useBusinessPlaces({map:instance,styled:style.styled,available:!unavailable&&!publicOnly,groups:shows,chosen:work.provider?.id??null,live:work.live,theme});
 const listed=usePlacesInView({map:instance,styled:style.styled,release,available:suggest&&!unavailable,groups:shows,chosen:found?.id??null,linked:ours.linked,faded:work.on&&!!work.live,theme});
 const openMark=(mark:PlaceInView)=>tasks.showPlace({id:mark.id,name:mark.label,kind:{category:mark.category,group:mark.group}},'tapped');
 const openOurs=({id,name,point}:BusinessPlace,instead=false)=>{tasks.look();selected.unchoose();work.show({id,name,point},instead);};
 const linked=start.selection?.tile?.id??start.selection?.search?.id;
 useLinkedPlace(publicOnly||unavailable||start.selection?.provider?undefined:linked,place=>{if(level==='place'&&(found?.id??references.tile?.id??references.search?.id)===linked)openOurs(place,true);});
 tapped.current=(at,point)=>{
  const cards=['home','search','place','pin','layers','services','provider'].includes(level);
  if(cards&&openGroup(at,point))return;
  const mine=cards?businessAt(at,point):null,provider=ours.places.find(place=>place.id===mine);
  if(provider){openOurs(provider);return;}
  const id=cards?placeAt(at,point):null,mark=listed.places.find(place=>place.id===id);
  if(mark)openMark(mark);
  else if(selected.press(at,point)){if(cards)tasks.showFeature();}
  else if(level==='place')home();else if(level==='search'||level==='provider')back();
 };
 /** What is not among the chosen groups leaves the map, and its card with it. */
 function showOnly(groups:string[]){
  // A group shows alone, so the services make way.
  if(work.on&&groups.length)home();
  style.setFilters({...filters,show:groups});
  if(level==='place'&&found&&groups.length&&!groups.includes(foundGroup(found)))home();
 }
 function pressServices(){if(work.on){home();return;}if(shows.length)style.setFilters({...filters,show:[]});open('services');}
 /** A panel wants a point from the map: a sheet that covers the whole map makes way. */
 const showMap=()=>{if(detent==='full')setDetent('half');},coverMap=()=>setDetent('full');
 const wide=useMediaQuery(WIDE),[sheetHeight,setSheetHeight]=useState(0),{keepClear}=camera;
 const covering=sheetUp?sheetHeight:0,listOpen=level==='search';
 // A card that is up but not measured yet is not an empty map: a map built anew, as at sign-in, would slide by its width.
 useEffect(()=>{if(instance&&!driving&&(!sheetUp||sheetHeight))keepClear(instance,freeSpace(wide,{sheet:covering,list:listOpen},window.innerHeight));},[instance,wide,covering,sheetUp,sheetHeight,listOpen,keepClear,driving]);
 const {message:accountMessage,session,controller}=useSession(),hasPostal=!unavailable&&(!release||!!release.pin?.services.postal);
 useEffect(()=>{if(ready||failed)controller.mapDrawn();},[controller,ready,failed]);
 // Said on the map only to a tab that was signed in: a visitor who never was has no private content to miss. An
 // unanswered check leaves that as it was.
 const wasSignedIn=useRef(false);if(session)wasSignedIn.current=session.authenticated;
 const hidden=wasSignedIn.current&&/^Private content is hidden (because|while)/.test(accountMessage)?accountMessage:'',offline=!useOnline();
 // The hint waits until a first place was opened, for a map that is ready and for a toast with nothing else to say.
 const [opened,setOpened]=useState(false);useEffect(()=>{if(level==='place')setOpened(true);},[level]);
 const [badLink,setBadLink]=useState(start.error),stale=!!connection?.failed;
 const urgent=failed||holes||!!place.problem||!!hidden||offline||!!badLink||stale,hint=hinting&&opened&&ready&&level==='home'&&!urgent,toast=urgent||hint;
 const shown=level!=='place'?null:found?{text:foundTitle(found),own:found.saved}:selected.selection?{text:featureName(selected.selection),own:false}:null;
 const chips=suggest&&!unavailable&&!driving&&(wide?level!=='studio':['home','place','pin','pin-code','services'].includes(level)&&detent!=='full'),cardUp=!wide&&(sheetUp||listOpen);
 return <main className="shell" data-shape={wide?'card':'bottom'} data-unavailable={!!unavailable||undefined} data-driving={driving||undefined} style={{'--edge':EDGE+'px','--pill-height':PILL_HEIGHT+'px','--below-pill':BELOW_PILL+'px','--card-width':CARD_WIDTH+'px','--sheet-clear':wide?'0px':covering+'px'} as CSSProperties}>
  <nav className="skip-links" aria-label={LABEL.skipLinks}><a href="#map-viewport">{LABEL.skipToMap}</a><a href="#search-field" onClick={event=>{event.preventDefault();search();}}>{LABEL.skipToSearch}</a>{sheetUp&&<a href="#map-panel">{LABEL.skipToPanel}</a>}</nav>
  <section id="map-viewport" ref={mapStage} tabIndex={-1} className="map-stage" aria-label={LABEL.publicMap}><div ref={container} className="map-canvas"/><output className="visually-hidden" aria-label={LABEL.mapView}>{view.lon.toFixed(6)}, {view.lat.toFixed(6)} · z{view.zoom.toFixed(2)} · bearing {view.bearing.toFixed(1)}°</output></section>
  <SearchBar map={instance} release={release} countrySearch={countrySearch} available={searchAvailable||!!release} suggest={suggest} privateContent={!publicOnly} postalBoundaries={!release||!!release.pin?.services.postal} wide={wide}
   open={listOpen} covered={!wide&&sheetUp&&detent==='full'} onOpen={()=>open('search')} onClose={back} shown={shown} origin={tasks.origin} onPlace={(wanted,instead)=>tasks.showPlace(wanted,'chosen',instead)} onDrop={tasks.drop} onCloseCard={level==='place'||level==='pin'?home:undefined} onEndpoint={tasks.directions} onPIN={tasks.openPIN} onWhatsHere={at=>dropPinAt(at)}
   onPrivateFocus={camera.beginPrivateFocus} onShowMap={showMap} places={publicOnly?undefined:tasks.places} onSaved={to=>tasks.openSaved(to,true)} onSignIn={tasks.signIn} onOurs={ours.on?place=>openOurs(place,true):undefined}
   directions={{disabled:!!unavailable,open:()=>open('directions')}} account={publicOnly?undefined:{attention:!!accountMessage,open:()=>open('account'),apps:wide}}/>
  {chips&&<PlaceChips shown={shows} onChange={showOnly} services={ours.on?{on:work.on,press:pressServices}:undefined}/>}
  {!driving&&!cardUp&&<PlacesCount map={instance} groups={shows} places={listed} onChange={showOnly}/>}
  <ControlCluster map={instance} ready={ready} bearing={view.bearing} wide={wide} place={place} openLayers={()=>open('layers')}/>
  {level==='home'&&<h1 className="visually-hidden">{LABEL.pageHeading}</h1>}
  <p id="map-keyboard-help" className="visually-hidden">On the map, use arrow keys to pan, +/− to zoom, and Shift + arrows to rotate or tilt. Press ? for the other keys and for a list of what the map shows. Coordinates can be typed in the search field.</p>
  <p role="status" aria-label={LABEL.selectionStatus} className="visually-hidden">{selected.message}</p>
  {/* One toast for the map, the location, hidden private content, the connection and the first hint: each is read out while all is well, and seen as well once it needs the
    visitor. A dialog over it is glass already, so it is then solid. */}
  <div className={toast?'map-toast':'visually-hidden'} data-failed={failed||undefined} data-surface={toast&&!help?'glass-float':undefined} style={toast?surfaceStyle({variant:help?'solid':'glass-float',radius:'lg',elevation:3}):undefined}>
   <div className={failed||holes?undefined:'visually-hidden'}><span role="status" aria-label={LABEL.mapStatus}>{status}</span>{(failed||holes)&&<Button variant="secondary" disabled={unavailable?.checking} onClick={()=>{retry();if(holes)mapStage.current?.focus();}}>{LABEL.retryMap}</Button>}</div>
   <div className={place.problem?undefined:'visually-hidden'}><span role="status" aria-label={LABEL.locationStatus}>{place.message}</span>{place.problem&&place.retryable&&<Button variant="secondary" onClick={()=>{void place.locate();mapStage.current?.focus();}}>{LABEL.tryAgain}</Button>}{place.problem&&<Button variant="secondary" onClick={()=>{place.dismiss();mapStage.current?.focus();}}>{LABEL.dismiss}</Button>}</div>
   <div className={hidden?undefined:'visually-hidden'}><span role="status" aria-label={LABEL.privateContentStatus}>{hidden}</span>{hidden&&<Button variant="secondary" onClick={()=>{void controller.refresh();mapStage.current?.focus();}}>{LABEL.checkAccess}</Button>}</div>
   <div className={offline?undefined:'visually-hidden'}><span role="status" aria-label={LABEL.connectionStatus}>{offline?COPY.map.offline:''}</span></div>
   {badLink&&<div className="view-error"><span role="alert">{badLink}</span><Button variant="secondary" onClick={()=>{setBadLink('');mapStage.current?.focus();}}>{LABEL.dismiss}</Button></div>}
   {connection&&<div className={stale?'release-notice':'visually-hidden'}><span role="status" aria-label={LABEL.mapVersionStatus}>{connection.message}</span>{stale&&<Button variant="secondary" onClick={()=>location.reload()}>{LABEL.reloadCurrentMap}</Button>}</div>}
   {hint&&<div><span>{COPY.map.pressHold}</span><Button variant="secondary" onClick={()=>{endHint();mapStage.current?.focus();}}>{LABEL.gotIt}</Button></div>}
  </div>
  {helpNeeded&&<div className="help-slot"><KeyboardHelp open={help} onClose={()=>setHelp(false)} single={single} setSingle={chooseSingle} dropAtCentre={()=>leaveHelp(dropAtCentre)}
   view={{ready,browse:browseFeatures,items:selected.visible,inspect:f=>leaveHelp(()=>{selected.choose(f);tasks.showFeature();}),places:listed.visible,onPlace:mark=>leaveHelp(()=>openMark(mark)),ours:ours.visible,onOurs:place=>leaveHelp(()=>openOurs(place))}}/></div>}
  <div className="levels"><Levels unavailable={!!unavailable} {...{releaseURL,release,countryURL,countryRouting,countrySearch,terrainURL,searchAvailable,suggest,notices,start,scope,changeScope,tasks,services:publicOnly?undefined:work,onGone:ours.gone,pin,
   instance,country,ready,place,selected,style,camera,showMap,coverMap,trip,routes,heading,navigation,wide,setSheetHeight,hasPostal,search,openHelp:()=>setHelp(true)}}/></div>
  {trip.trip&&trip.View&&<trip.View map={instance} running={{...trip,trip:trip.trip}}/>}
 </main>;
}
