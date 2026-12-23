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
import {PrivateAreas} from '../map/PrivateAreas';
import {BoundarySearch} from '../map/PrivateBoundaryLookup';
import {RoutePanel} from '../map/RoutePanel';
import {TerrainControl} from '../map/TerrainControl';
import type {RouteSelection} from '../map/analyses';
import type {CountryMap} from '../map/country';
import type {EndpointChoice} from '../map/discovery';
import type {Picker} from '../map/gestures';
import {HIGHWAYS,INDIA,type MapScope,type PublicSelection,type Theme} from '../map/model';
import type {ReleaseClient} from '../map/release';
import type {useCamera} from '../map/useCamera';
import type {useLocation} from '../map/useLocation';
import type {useMapStyle} from '../map/useMapStyle';
import type {useSelection} from '../map/useSelection';
import {RoadPanel} from '../roads/LazyRoadPanel';
import {Panel} from './Panel';
import type {Level} from './navigation';
import {BELOW_PILL} from './space';
import type {useNavigation} from './useNavigation';

/** What a deployment served by a pinned release says about its connection to it. */
export type Connection={message:string;failed:boolean};
const TITLES:Record<Level,string>={home:'Explore',results:'Search',place:'Place details','pin-code':'PIN codes',directions:'Directions',layers:'Layers',account:'Your account',studio:'Studio'};
type Props={releaseURL:string;release?:ReleaseClient;countryURL?:string;countryRouting:boolean;countrySearch:boolean;terrainURL?:string;searchAvailable:boolean;notices:string[];connection?:Connection;
 start:{selection?:PublicSelection;error:string};scope:MapScope;changeScope:(next:MapScope)=>void;changeTheme:(next:Theme)=>void;browseFeatures:()=>void;
 instance:MapGL|null;country:CountryMap|null;ready:boolean;map:RefObject<MapGL|null>;
 place:ReturnType<typeof useLocation>;selected:ReturnType<typeof useSelection>;style:ReturnType<typeof useMapStyle>;camera:ReturnType<typeof useCamera>;
 /** `pick` asks for the next tap on the map, or stops asking; `letGo` leaves the map to a panel that listens to it itself. */
 picker:Picker;pick:(next:Picker)=>void;letGo:()=>void;
 heading:RefObject<HTMLHeadingElement|null>;navigation:ReturnType<typeof useNavigation>;wide:boolean;setSheetHeight:(height:number)=>void;hasPostal:boolean};

/** The sheet and every level in it. Its own chunk, which arrives after the map has been asked for: the map must not wait
 * for the panels. Every panel stays mounted and only the current level is shown, so moving between levels loses no
 * half-finished search, route or edit. */
export function Levels({releaseURL,release,countryURL,countryRouting,countrySearch,terrainURL,searchAvailable,notices,connection,start,scope,changeScope,changeTheme,browseFeatures,
 instance,country,ready,map,place,selected,style,camera,picker,pick,letGo,heading,navigation,wide,setSheetHeight,hasPostal}:Props){
 const {session}=useSession();
 const {level,depth,detent,open,back,setDetent}=navigation;
 const national=!!release&&!!releaseURL,publicOnly=!!release&&!releaseURL,isCountry=scope==='india',picking=picker==='coordinates';
 const {locating}=place,{selection,references}=selected,{theme,filters,setFilters,stateFilter}=style,{share,coords,setCoords,privateFocus}=camera;
 const [routeCalculation,setRouteCalculation]=useState<RouteSelection|null>(null);
 const [savedSelection,setSavedSelection]=useState<{id:string;sequence:number}|null>(null);
 const [endpointChoice,setEndpointChoice]=useState<EndpointChoice|null>(null);
 const [requestedPIN,setRequestedPIN]=useState<{code:string;sequence:number}|null>(null);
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
   <button disabled={!ready||locating} onClick={place.locate}>Locate me</button><button disabled={!locating&&!place.sensitive.current&&!place.marker.current} onClick={()=>place.clear()}>Clear location</button><p role="status" aria-label="Location status">{place.message}</p>
   <fieldset><legend>Go to coordinates</legend><form onSubmit={e=>{e.preventDefault();camera.goToCoordinate();}}><div className="coordinate-fields"><label>Longitude<input aria-label="Longitude" inputMode="decimal" value={coords[0]} onChange={e=>setCoords([e.target.value,coords[1]])}/></label><label>Latitude<input aria-label="Latitude" inputMode="decimal" value={coords[1]} onChange={e=>setCoords([coords[0],e.target.value])}/></label></div><button disabled={!ready}>Show coordinate</button></form><button aria-pressed={picking} disabled={!ready} onClick={()=>{pick(picking?null:'coordinates');}}>Pick on map</button><p role="status" aria-label="Coordinate status">{camera.coordMessage}</p></fieldset>
   <button disabled={!ready||privateFocus||place.sensitive.current||locating} onClick={camera.createLink}>Create public view link</button>{share&&<label>Public view link<input aria-label="Public view link" readOnly value={share} onFocus={e=>e.target.select()}/></label>}
    {national?<p aria-label="National services scope">India address, place and nearby-place search, PIN lookup with neighbours and road directions come from the national release. Results identify their OpenStreetMap source; source and address review remain pending.</p>:release?.pin?.synthetic===false&&<p aria-label="Regional map scope">{countrySearch?(countryRouting?'India development directions and place search. Results identify their source; PIN boundary availability follows the selected source; nearby POIs remain regional. Complete addresses and source quality review remain pending.':'India development place search. Results identify their source; PIN boundary availability follows the selected source; nearby POIs remain regional. Complete addresses and source quality review remain pending.'):countryRouting?'India development directions · source access checked. Coverage and road-law review pending. Search and postal data remain Bengaluru-only.':'Bengaluru local development region · source admission pending. Search and directions use this region; postal data is incomplete.'}</p>}
    <p id="map-keyboard-help" className="map-intro">On the map, use arrow keys to pan, +/− to zoom, and Shift + arrows to rotate or tilt. Use coordinate fields and Browse visible features for a keyboard alternative.</p>
   </Panel>
   <Panel {...panel('results')}><BoundarySearch available={searchAvailable||!!release} privateBoundaries={!publicOnly} postalBoundaries={!release||!!release.pin?.services.postal} countrySearch={countrySearch} release={release} restore={start.selection?.search} onSelection={selected.setSearch} onPIN={!release||release.pin?.services.postal?code=>{setRequestedPIN({code,sequence:(requestedPIN?.sequence??0)+1});open('pin-code');}:undefined} map={instance} picking={picker==='search'} onPick={active=>pick(active?'search':null)} onEndpoint={choice=>{setEndpointChoice(choice);open('directions');}}/>{references.search&&<CanonicalFeature release={release} id={references.search.id} expected={references.search}/>}</Panel>
   <Panel {...panel('place')}><h3>{selection?String(selection.properties.name??'Unknown name'):'Discover this place'}</h3>{selection&&<dl><dt>Reference</dt><dd>{selection.ref}</dd><dt>Source</dt><dd>{isCountry||national?'OpenStreetMap · India basemap extract':release?.pin?.synthetic===false?'OpenStreetMap · regional development source':'OpenStreetMap-shaped synthetic fixture'}</dd><dt>Type</dt><dd>{String(selection.properties.osm_type)}</dd><dt>Layer</dt><dd>{selection.layer}</dd><dt>Release</dt><dd>{selection.release}</dd><dt>Address</dt><dd>{String(selection.properties.address??'Unknown')}</dd><dt>Class</dt><dd>{String(selection.properties.class??'Unknown')}</dd></dl>}{publicOnly&&selection&&!isCountry&&<CanonicalFeature release={release} id={selection.ref}/>}{isCountry&&selection&&<p>Canonical source detail is not yet indexed for the India basemap. Display attributes above come from its separate archive.</p>}<p className="inspector-note">Details describe the selected display feature. Missing attributes stay unknown. Features outside loaded tiles may be unavailable; tile selection does not establish a deletion.</p></Panel>
   {hasPostal&&<Panel {...panel('pin-code')}><PostalExplorer release={release} restore={start.selection?.pin} requestedPIN={requestedPIN} onSelection={selected.setPin} map={instance} coordinatePicking={picker!==null} onStartPointPick={letGo}/></Panel>}
   <Panel {...panel('directions')}><RoutePanel release={release} onSelection={setRouteCalculation} onSaved={id=>setSavedSelection(old=>({id,sequence:(old?.sequence??0)+1}))} map={instance} endpointChoice={endpointChoice} pickIndex={typeof picker==='number'?picker:null} onPick={pick}/>{!release&&<><SavedRoutePanel calculation={routeCalculation} map={instance} requested={savedSelection} onPrivateFocus={camera.beginPrivateFocus}/><AnalysisPanel selection={routeCalculation} map={instance}/></>}</Panel>
   <Panel {...panel('layers')}>
   {countryURL&&<fieldset><legend>Map coverage</legend><label>Basemap<select aria-label="Map coverage" value={scope} onChange={e=>changeScope(e.target.value as MapScope)}><option value="india">India basemap</option><option value="regional">Bengaluru detail</option></select></label>{isCountry&&<><button onClick={()=>map.current?.fitBounds(INDIA,{padding:35,duration:0})}>Show India</button><p aria-label="India basemap scope">India OSM basemap · {country?.omissions.toLocaleString('en-IN')??'Checking'} polygon shapes omitted and recorded. {countrySearch?'Place search includes country development data. Directions use the India development graph when available. PIN boundary availability follows the selected source; nearby POIs remain regional.':countryRouting?'Directions use the India development graph. Search and postal data remain limited to Bengaluru.':'Search, directions and postal data remain limited to Bengaluru.'}</p></>}</fieldset>}
   <fieldset><legend>Map style</legend><div className="style-options">{(['streets','dark'] as const).map(t=><button key={t} aria-pressed={theme===t} onClick={()=>changeTheme(t)}>{t==='streets'?'Streets':'Dark'}</button>)}</div></fieldset>
   <TerrainControl map={instance} url={isCountry?undefined:terrainURL}/>
   <fieldset><legend>Layers</legend><label><input type="checkbox" checked={filters.roads} onChange={e=>setFilters({...filters,roads:e.target.checked})}/>Roads</label><label><input type="checkbox" checked={filters.pois} onChange={e=>setFilters({...filters,pois:e.target.checked})}/>Places of interest</label>{!publicOnly?<PrivateAreas map={instance}/>:<label><input type="checkbox" disabled/>My areas <small>Private overlays await the identity connection</small></label>}<label>State<select aria-label="State" value={stateFilter} disabled={!ready} onChange={e=>style.setStateFilter(e.target.value)}><option value="">All state boundaries</option><option value="hidden">Hide state boundaries</option>{style.states.map(state=><option key={state.id} value={state.id}>{state.name}</option>)}</select></label></fieldset>
   <details><summary>Highway classes</summary><div className="highways">{HIGHWAYS.map(h=><label key={h}><input type="checkbox" checked={filters.highways.includes(h)} onChange={e=>setFilters({...filters,highways:e.target.checked?[...filters.highways,h]:filters.highways.filter(x=>x!==h)})}/>{h}</label>)}</div></details>
   <details className="capability"><summary>Map availability</summary>{!isCountry&&release?.pin?.source_times?.tiles&&<p aria-label="Basemap source date">Basemap source date {release.pin.source_times.tiles}</p>}<p>Native detail ends at z14; z15–22 enlarges existing detail.</p><p>{terrainURL&&!isCountry?'Terrain and hillshade require an activated elevation source. Satellite and hybrid remain unavailable without admitted imagery data.':'Terrain, hillshade, satellite and hybrid are unavailable without admitted elevation or imagery data.'}</p><p>Submit search to choose source-backed places. Advanced autocomplete is unavailable.</p>{notices.map(text=><p key={text} aria-label="Data notice">{text}</p>)}</details>
   </Panel>
   {!publicOnly&&<Panel {...panel('account')}><Account/>{!session?.available&&<p>{session?'Sign-in is not available here. The map, search and directions work without an account.':'Checking your account…'}</p>}{!release&&<RelationsPanel/>}</Panel>}
   {!publicOnly&&<Panel {...panel('studio')}><RoadPanel map={instance} onPrivateFocus={camera.beginPrivateFocus} onPointPick={letGo}/><AreaStudio releaseURL={releaseURL} workspaceMap={instance}/></Panel>}
   </div>
  </Sheet>;
}
