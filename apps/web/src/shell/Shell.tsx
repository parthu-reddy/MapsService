import type {ReleaseClient} from '../map/release';
import {useEffect,useRef,useState,type CSSProperties} from 'react';
import {CircleUser,CornerUpRight,Layers,Search} from 'lucide-react';
import {Button,IconButton,Surface,surfaceStyle} from '@labouffe/ui';
import type {Map as MapGL} from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import type {AssetRelease} from '../map-assets/load';
import {DEFAULT_FILTERS,DEFAULT_VIEW,parseView,type MapScope,type Theme} from '../map/model';
import {recalledView} from '../map/view-state';
import {useCamera} from '../map/useCamera';
import {useLocation} from '../map/useLocation';
import {useMapGestures} from '../map/useMapGestures';
import {useMapInstance} from '../map/useMapInstance';
import {useMapStyle} from '../map/useMapStyle';
import {useSelection} from '../map/useSelection';
import {useSession} from '../Session';
import type {Connection} from './Levels';
import {Levels} from './LazyLevels';
import type {Level} from './navigation';
import {BELOW_PILL,CARD_WIDTH,EDGE,freeSpace,PILL_HEIGHT,WIDE} from './space';
import {useMediaQuery} from './useMediaQuery';
import {useNavigation} from './useNavigation';
// The typeface the shared tokens name, served from Maps itself.
import '@fontsource/plus-jakarta-sans/400.css';
import '@fontsource/plus-jakarta-sans/500.css';
import '@fontsource/plus-jakarta-sans/700.css';
import '@labouffe/ui/labouffe-ui.css';
import './shell.css';

function initial():ReturnType<typeof parseView>&{error:string}{try{return {...parseView(location.search||recalledView()),error:''};}catch{return {view:DEFAULT_VIEW,filters:DEFAULT_FILTERS,error:'This view link is invalid. The default public view is shown.'};}}
/** The level that shows what a shared link or this tab's last view selected. */
const levelFor=(selection?:{pin?:unknown;search?:unknown;tile?:unknown}):Level=>selection?.tile?'place':selection?.pin?'pin-code':selection?.search?'results':'home';

/** The whole application: the map fills the page and one sheet over it holds one task at a time. Every panel stays
 * mounted and only the current level is shown, so moving between levels loses no half-finished search, route or edit.
 *
 * With a static releaseURL the basemap comes from the public map services; an attached national release then serves
 * search, postal and directions only, beside it. Without a releaseURL the release serves the whole map. */
export function Shell({releaseURL,release,countryURL,countryRouting=false,countrySearch=false,terrainURL,searchAvailable=true,notices=[],assets:startupAssets,connection}:{releaseURL:string;release?:ReleaseClient;countryURL?:string;countryRouting?:boolean;countrySearch?:boolean;terrainURL?:string;searchAvailable?:boolean;notices?:string[];assets?:AssetRelease|null;connection?:Connection}){
 const publicOnly=!!release&&!releaseURL;
 const [start]=useState(initial);
 const [scope,setScope]=useState<MapScope>(start.mapScope??(countryURL?'india':'regional'));
 const isCountry=scope==='india',fitCountry=useRef(!!countryURL&&!start.mapScope&&!location.search);
 const container=useRef<HTMLDivElement>(null),mapStage=useRef<HTMLElement>(null),map=useRef<MapGL|null>(null);
 // The hooks run their effects in this order, and the map's own comes last: it is built from what the others hold.
 const place=useLocation({map,isCountry,onAsked:()=>camera.setShare(''),onShown:()=>mapStage.current?.focus()}),{locating}=place;
 const selected=useSelection(start.selection,isCountry),{references}=selected;
 const style=useMapStyle({map,start:{theme:start.view.theme,filters:start.filters},onFilters:selected.filtersChanged}),{theme,filters}=style;
 const camera=useCamera({map,start:start.view,theme,filters,selection:references,scope:countryURL?scope:undefined,isCountry,sensitiveLocation:place.sensitive,locating}),{view}=camera;
 // The map keeps the first functions it is given, so what a tap opens is read through a ref.
 const tapped=useRef((_hit:boolean)=>{});
 const gestures=useMapGestures({wait:selected.notReady,coordinate:camera.pickCoordinate,select:(at,point)=>tapped.current(selected.press(at,point))}),{picker,setPicker}=gestures;
 const {instance,country,status,failed,ready,retry}=useMapInstance({map,container,source:{releaseURL,release,countryURL,terrainURL,isCountry,assets:startupAssets},scope,fitCountry,style,camera,selection:selected,place,gestures});
 function changeScope(next:MapScope){if(next===scope)return;place.clear();selected.forgetReferences();camera.setShare('');style.forgetStates();fitCountry.current=next==='india';camera.reset({...DEFAULT_VIEW,theme});setScope(next);}
 function changeTheme(next:Theme){if(next!==theme){place.interrupt();camera.setView({...camera.viewRef.current,theme:next});style.setTheme(next);}}
 function browseFeatures(){const current=map.current;if(current&&style.styled.current===current)selected.browse(current);}
 const heading=useRef<HTMLHeadingElement>(null),navigation=useNavigation(levelFor(start.selection),heading),{level,detent,open,back,setDetent}=navigation;
 // A panel that is waiting for a point owns the next tap, so a tap opens the place only where no panel can be waiting.
 tapped.current=hit=>{if(picker!==null)return;if(hit){if(['home','results','place','layers'].includes(level))open('place');}else if(level==='place')back();};
 /** A panel wants a point from the map: a sheet that covers the whole map makes way. */
 const showMap=()=>{if(detent==='full')setDetent('half');};
 const pick=(next:Parameters<typeof setPicker>[0])=>{setPicker(next);if(next!==null)showMap();};
 const letGo=()=>{setPicker(null);showMap();};
 const wide=useMediaQuery(WIDE),[sheetHeight,setSheetHeight]=useState(0),{keepClear}=camera;
 useEffect(()=>{if(instance&&sheetHeight)keepClear(instance,freeSpace(wide,sheetHeight,window.innerHeight));},[instance,wide,sheetHeight,keepClear]);
 const {message:accountMessage}=useSession(),hasPostal=!release||!!release.pin?.services.postal;
 return <div className="shell" data-shape={wide?'card':'bottom'} style={{'--edge':EDGE+'px','--pill-height':PILL_HEIGHT+'px','--below-pill':BELOW_PILL+'px','--card-width':CARD_WIDTH+'px','--sheet-clear':wide?'0px':sheetHeight+'px'} as CSSProperties}>
  <nav className="skip-links" aria-label="Skip links"><a href="#map-viewport">Skip to map</a><a href="#map-search">Skip to search</a><a href="#map-panel">Skip to panel</a></nav>
  <section id="map-viewport" ref={mapStage} tabIndex={-1} className="map-stage" aria-label="Public map"><div ref={container} className="map-canvas"/><output className="sr-only" aria-label="Map view">{view.lon.toFixed(6)}, {view.lat.toFixed(6)} · z{view.zoom.toFixed(2)} · bearing {view.bearing.toFixed(1)}°</output></section>
  <Surface as="nav" variant="glass-float" radius="full" elevation={3} className="search-pill" data-covered={!wide&&detent==='full'||undefined} aria-label="Search and account">
   <button id="map-search" type="button" onClick={()=>open('results')}><Search size={20} aria-hidden="true"/><span>Search places or PIN codes</span></button>
   <IconButton surface="none" label="Directions" onClick={()=>open('directions')}><CornerUpRight size={20}/></IconButton>
   {!publicOnly&&<IconButton surface="none" label={accountMessage?'Account, needs attention':'Account'} data-attention={!!accountMessage||undefined} onClick={()=>open('account')}><CircleUser size={22}/></IconButton>}
  </Surface>
  <div className="map-controls"><IconButton size={48} label="Layers" onClick={()=>open('layers')}><Layers size={22}/></IconButton></div>
  {/* One live region for both: read out while all is well, and seen as well once the map needs the visitor. */}
  <div className={failed?'map-toast':'sr-only'} data-surface={failed?'glass-float':undefined} style={failed?surfaceStyle({variant:'glass-float',radius:'lg',elevation:3}):undefined}><span role="status" aria-label="Map status">{status}</span>{failed&&<Button size="sm" variant="secondary" onClick={retry}>Retry map</Button>}</div>
  <div className="levels"><Levels {...{releaseURL,release,countryURL,countryRouting,countrySearch,terrainURL,searchAvailable,notices,connection,start,scope,changeScope,changeTheme,browseFeatures,
   instance,country,ready,map,place,selected,style,camera,picker,pick,letGo,heading,navigation,wide,setSheetHeight,hasPostal}}/></div>
 </div>;
}
