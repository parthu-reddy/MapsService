import {useState,type RefObject} from 'react';
import {ArrowLeft} from 'lucide-react';
import {IconButton,Sheet} from '@labouffe/ui';
import type {Map as MapGL} from 'maplibre-gl';
import {Account} from '../Account';
import {useSession} from '../Session';
import {AreaStudio} from '../areas/LazyAreaStudio';
import {CanonicalFeature} from '../map/CanonicalFeature';
import {AnalysisPanel,RelationsPanel,SavedRoutePanel} from '../map/LazyPanels';
import {PostalExplorer} from '../map/PostalExplorer';
import {BoundarySearch} from '../map/PrivateBoundaryLookup';
import {RoutePanel} from '../map/RoutePanel';
import type {RouteSelection} from '../map/analyses';
import type {CountryMap} from '../map/country';
import type {EndpointChoice,PlaceRequest} from '../map/discovery';
import type {Picker,Pin} from '../map/gestures';
import type {MapScope,PublicSelection} from '../map/model';
import type {ReleaseClient} from '../map/release';
import type {useCamera} from '../map/useCamera';
import type {useLocation} from '../map/useLocation';
import type {useMapStyle} from '../map/useMapStyle';
import type {useSelection} from '../map/useSelection';
import {RoadPanel} from '../roads/LazyRoadPanel';
import {LayersSheet} from './LayersSheet';
import {Panel} from './Panel';
import {WhatsHere} from './WhatsHere';
import type {Level} from './navigation';
import {BELOW_PILL} from './space';
import type {useNavigation} from './useNavigation';

/** What a deployment served by a pinned release says about its connection to it. */
export type Connection={message:string;failed:boolean};
const TITLES:Record<Level,string>={home:'Explore',results:'Search',place:'Place details',pin:"What's here",'pin-code':'PIN codes',directions:'Directions',layers:'Layers',account:'Your account',studio:'Studio'};
type Props={releaseURL:string;release?:ReleaseClient;countryURL?:string;countryRouting:boolean;countrySearch:boolean;terrainURL?:string;searchAvailable:boolean;notices:string[];connection?:Connection;
 start:{selection?:PublicSelection;error:string};scope:MapScope;changeScope:(next:MapScope)=>void;browseFeatures:()=>void;
 pin:Pin|null;dropAtCentre:()=>void;
 instance:MapGL|null;country:CountryMap|null;ready:boolean;
 place:ReturnType<typeof useLocation>;selected:ReturnType<typeof useSelection>;style:ReturnType<typeof useMapStyle>;camera:ReturnType<typeof useCamera>;
 /** `pick` asks for the next tap on the map, or stops asking; `letGo` leaves the map to a panel that listens to it itself. */
 picker:Picker;pick:(next:Picker)=>void;letGo:()=>void;
 heading:RefObject<HTMLHeadingElement|null>;navigation:ReturnType<typeof useNavigation>;wide:boolean;setSheetHeight:(height:number)=>void;hasPostal:boolean;openHelp:()=>void};

/** The sheet and every level in it. Its own chunk, which arrives after the map has been asked for: the map must not wait
 * for the panels. Every panel stays mounted and only the current level is shown, so moving between levels loses no
 * half-finished search, route or edit. */
export function Levels({releaseURL,release,countryURL,countryRouting,countrySearch,terrainURL,searchAvailable,notices,connection,start,scope,changeScope,browseFeatures,pin,dropAtCentre,
 instance,country,ready,place,selected,style,camera,picker,pick,letGo,heading,navigation,wide,setSheetHeight,hasPostal,openHelp}:Props){
 const {session}=useSession();
 const {level,depth,detent,open,back,setDetent}=navigation;
 const national=!!release&&!!releaseURL,publicOnly=!!release&&!releaseURL,isCountry=scope==='india';
 const {locating}=place,{selection,references}=selected,{share,coords,setCoords,privateFocus}=camera;
 const [routeCalculation,setRouteCalculation]=useState<RouteSelection|null>(null);
 const [savedSelection,setSavedSelection]=useState<{id:string;sequence:number}|null>(null);
 const [endpointChoice,setEndpointChoice]=useState<EndpointChoice|null>(null);
 const [requestedPIN,setRequestedPIN]=useState<{code:string;sequence:number}|null>(null);
 const [requestedPlace,setRequestedPlace]=useState<PlaceRequest|null>(null);
 const openPIN=!release||release.pin?.services.postal?(code:string)=>{setRequestedPIN({code,sequence:(requestedPIN?.sequence??0)+1});open('pin-code');}:undefined;
 const panel=(name:Level)=>({shown:level===name,name});
 return <Sheet label="Map panel" detent={detent} onDetentChange={setDetent} placement={wide?'floating-start':'bottom'} offsetTop={BELOW_PILL} onHeightChange={setSheetHeight} onDismiss={depth>1?back:undefined}
   header={<div className="sheet-header">{depth>1&&<IconButton surface="none" label="Back" onClick={back}><ArrowLeft size={20}/></IconButton>}<h1 id="map-panel" ref={heading} tabIndex={-1}>{TITLES[level]}</h1></div>}>
   <div className="workspace">
   {start.error&&<p className="view-error" role="alert">{start.error}</p>}
   {connection&&(level==='home'||connection.failed)&&<div className="release-notice"><p role="status" aria-label="Map version status">{connection.message}</p><button onClick={()=>location.reload()}>Reload current map</button></div>}
   {privateFocus&&<><p role="status">Public links are paused while the map is focused on a private selection.</p><button disabled={!ready||locating||place.sensitive.current} onClick={camera.returnToPublicView}>Return to public map view</button></>}
   <p role="status" aria-label="Selection status" hidden={level!=='home'&&level!=='place'}>{selected.message}</p>
   <Panel {...panel('home')}>
    <div className="level-links">{hasPostal&&<button onClick={()=>open('pin-code')}>PIN codes</button>}{!publicOnly&&<button onClick={()=>open('studio')}>Studio</button>}</div>
    <button disabled={!ready} onClick={browseFeatures}>Browse visible features</button><ul aria-label="Visible public features">{selected.visible.map(f=><li key={f.ref}><button onClick={()=>{selected.choose(f);open('place');}} aria-label={'Inspect '+f.ref}>{String(f.properties.name??'Unknown name')}<small>{f.ref}</small></button></li>)}</ul>
   <button disabled={!locating&&!place.sensitive.current&&!place.marker.current} onClick={()=>place.clear()}>Clear location</button>
   <fieldset><legend>Go to coordinates</legend><form onSubmit={e=>{e.preventDefault();camera.goToCoordinate();}}><div className="coordinate-fields"><label>Longitude<input aria-label="Longitude" inputMode="decimal" value={coords[0]} onChange={e=>setCoords([e.target.value,coords[1]])}/></label><label>Latitude<input aria-label="Latitude" inputMode="decimal" value={coords[1]} onChange={e=>setCoords([coords[0],e.target.value])}/></label></div><button disabled={!ready}>Show coordinate</button></form><button disabled={!ready||picker!==null} onClick={dropAtCentre}>Drop pin at map centre</button><p role="status" aria-label="Coordinate status">{camera.coordMessage}</p></fieldset>
   <button disabled={!ready||privateFocus||place.sensitive.current||locating} onClick={camera.createLink}>Create public view link</button>{share&&<label>Public view link<input aria-label="Public view link" readOnly value={share} onFocus={e=>e.target.select()}/></label>}
    {national?<p aria-label="National services scope">India address, place and nearby-place search, PIN lookup with neighbours and road directions come from the national release. Results identify their OpenStreetMap source; source and address review remain pending.</p>:release?.pin?.synthetic===false&&<p aria-label="Regional map scope">{countrySearch?(countryRouting?'India development directions and place search. Results identify their source; PIN boundary availability follows the selected source; nearby POIs remain regional. Complete addresses and source quality review remain pending.':'India development place search. Results identify their source; PIN boundary availability follows the selected source; nearby POIs remain regional. Complete addresses and source quality review remain pending.'):countryRouting?'India development directions · source access checked. Coverage and road-law review pending. Search and postal data remain Bengaluru-only.':'Bengaluru local development region · source admission pending. Search and directions use this region; postal data is incomplete.'}</p>}
    <button onClick={event=>{event.currentTarget.focus();openHelp();}}>Keyboard shortcuts</button>
   </Panel>
   <Panel {...panel('results')}><BoundarySearch available={searchAvailable||!!release} privateBoundaries={!publicOnly} postalBoundaries={!release||!!release.pin?.services.postal} countrySearch={countrySearch} release={release} restore={start.selection?.search} requested={requestedPlace} onSelection={selected.setSearch} onPIN={openPIN} map={instance} onEndpoint={choice=>{setEndpointChoice(choice);open('directions');}}/>{references.search&&<CanonicalFeature release={release} id={references.search.id} expected={references.search}/>}</Panel>
   <Panel {...panel('place')}><h3>{selection?String(selection.properties.name??'Unknown name'):'Discover this place'}</h3>{selection&&<dl><dt>Reference</dt><dd>{selection.ref}</dd><dt>Source</dt><dd>{isCountry||national?'OpenStreetMap · India basemap extract':release?.pin?.synthetic===false?'OpenStreetMap · regional development source':'OpenStreetMap-shaped synthetic fixture'}</dd><dt>Type</dt><dd>{String(selection.properties.osm_type)}</dd><dt>Layer</dt><dd>{selection.layer}</dd><dt>Release</dt><dd>{selection.release}</dd><dt>Address</dt><dd>{String(selection.properties.address??'Unknown')}</dd><dt>Class</dt><dd>{String(selection.properties.class??'Unknown')}</dd></dl>}{publicOnly&&selection&&!isCountry&&<CanonicalFeature release={release} id={selection.ref}/>}{isCountry&&selection&&<p>Canonical source detail is not yet indexed for the India basemap. Display attributes above come from its separate archive.</p>}<p className="inspector-note">Details describe the selected display feature. Missing attributes stay unknown. Features outside loaded tiles may be unavailable; tile selection does not establish a deletion.</p></Panel>
   <Panel {...panel('pin')}>{pin&&<WhatsHere key={pin.sequence} pin={pin} release={release} countrySearch={countrySearch} addressAvailable={searchAvailable||!!release} postalAvailable={hasPostal} privateAreas={!publicOnly} onPIN={openPIN} onPlace={place=>{setRequestedPlace({...place,sequence:(requestedPlace?.sequence??0)+1});open('results');}}
    onDirections={destination=>{setEndpointChoice({endpoint:{label:'Dropped pin',id:'coordinate',point:pin.point},destination,sequence:pin.sequence});open('directions');}}/>}</Panel>
   {hasPostal&&<Panel {...panel('pin-code')}><PostalExplorer release={release} restore={start.selection?.pin} requestedPIN={requestedPIN} onSelection={selected.setPin} map={instance} coordinatePicking={picker!==null}/></Panel>}
   <Panel {...panel('directions')}><RoutePanel release={release} onSelection={setRouteCalculation} onSaved={id=>setSavedSelection(old=>({id,sequence:(old?.sequence??0)+1}))} map={instance} endpointChoice={endpointChoice} pickIndex={typeof picker==='number'?picker:null} onPick={pick}/>{!release&&<><SavedRoutePanel calculation={routeCalculation} map={instance} requested={savedSelection} onPrivateFocus={camera.beginPrivateFocus}/><AnalysisPanel selection={routeCalculation} map={instance}/></>}</Panel>
   <Panel {...panel('layers')}><LayersSheet map={instance} {...{ready,style,countryURL,scope,changeScope,country,countrySearch,countryRouting,terrainURL,publicOnly,release,notices}}/></Panel>
   {!publicOnly&&<Panel {...panel('account')}><Account/>{!session?.available&&<p>{session?'Sign-in is not available here. The map, search and directions work without an account.':'Checking your account…'}</p>}{!release&&<RelationsPanel/>}</Panel>}
   {!publicOnly&&<Panel {...panel('studio')}><RoadPanel map={instance} onPrivateFocus={camera.beginPrivateFocus} onPointPick={letGo}/><AreaStudio releaseURL={releaseURL} workspaceMap={instance}/></Panel>}
   </div>
  </Sheet>;
}
