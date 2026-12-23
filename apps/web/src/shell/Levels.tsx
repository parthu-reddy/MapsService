import {useEffect,useRef,useState,type RefObject} from 'react';
import {ArrowLeft} from 'lucide-react';
import {IconButton,Sheet} from '@labouffe/ui';
import type {Map as MapGL} from 'maplibre-gl';
import {Account} from '../Account';
import {useSession} from '../Session';
import {AreaStudio} from '../areas/LazyAreaStudio';
import {AnalysisPanel,RelationsPanel,SavedRoutePanel} from '../map/LazyPanels';
import {PostalExplorer} from '../map/PostalExplorer';
import {RoutePanel} from '../map/RoutePanel';
import type {RouteSelection} from '../map/analyses';
import type {CountryMap} from '../map/country';
import type {EndpointChoice} from '../map/discovery';
import type {Picker,Pin} from '../map/gestures';
import type {MapScope,PublicSelection} from '../map/model';
import type {ReleaseClient} from '../map/release';
import type {useCamera} from '../map/useCamera';
import type {useLocation} from '../map/useLocation';
import type {useMapStyle} from '../map/useMapStyle';
import type {useSelection} from '../map/useSelection';
import {RoadPanel} from '../roads/LazyRoadPanel';
import {FoundPlaceCard} from '../search/FoundPlaceCard';
import {SearchLevel,type NearbyRequest} from '../search/SearchLevel';
import {useFoundPlace,type How,type Wanted} from '../search/useFoundPlace';
import {InThisView} from './InThisView';
import {LayersSheet} from './LayersSheet';
import {Panel} from './Panel';
import {PlaceCard} from './PlaceCard';
import {ShareView} from './ShareView';
import {WhatsHere} from './WhatsHere';
import type {Level} from './navigation';
import {BELOW_PILL} from './space';
import type {useNavigation} from './useNavigation';

/** What a deployment served by a pinned release says about its connection to it. */
export type Connection={message:string;failed:boolean};
const TITLES:Record<Level,string>={home:'Explore',results:'Search',place:'Place details',pin:"What's here",'pin-code':'PIN codes',directions:'Directions',layers:'Layers',account:'Your account',studio:'Studio'};
type Props={releaseURL:string;release?:ReleaseClient;countryURL?:string;countryRouting:boolean;countrySearch:boolean;terrainURL?:string;searchAvailable:boolean;suggest:boolean;notices:string[];connection?:Connection;
 start:{selection?:PublicSelection;error:string};scope:MapScope;changeScope:(next:MapScope)=>void;browseFeatures:()=>void;
 pin:Pin|null;dropAtCentre:()=>void;
 instance:MapGL|null;country:CountryMap|null;ready:boolean;
 place:ReturnType<typeof useLocation>;selected:ReturnType<typeof useSelection>;style:ReturnType<typeof useMapStyle>;camera:ReturnType<typeof useCamera>;
 /** `pick` asks for the next tap on the map, or stops asking; `letGo` leaves the map to a panel that listens to it itself. */
 picker:Picker;pick:(next:Picker)=>void;letGo:()=>void;
 heading:RefObject<HTMLHeadingElement|null>;navigation:ReturnType<typeof useNavigation>;wide:boolean;setSheetHeight:(height:number)=>void;hasPostal:boolean;openHelp:()=>void;unavailable:boolean};

/** The sheet and every level in it. Its own chunk, which arrives after the map has been asked for: the map must not wait
 * for the panels. Every panel stays mounted and only the current level is shown, so moving between levels loses no
 * half-finished search, route or edit. */
export function Levels({releaseURL,release,countryURL,countryRouting,countrySearch,terrainURL,searchAvailable,suggest,notices,connection,start,scope,changeScope,browseFeatures,pin,dropAtCentre,
 instance,country,ready,place,selected,style,camera,picker,pick,letGo,heading,navigation,wide,setSheetHeight,hasPostal,openHelp,unavailable}:Props){
 const {session}=useSession();
 const {level,depth,detent,open,back,setDetent}=navigation;
 const national=!!release&&!!releaseURL,publicOnly=!!release&&!releaseURL,isCountry=scope==='india';
 const {locating}=place,{selection}=selected,{coords,setCoords,privateFocus}=camera;
 const sharing={camera,ready,locating,sensitiveLocation:place.sensitive.current};
 const [routeCalculation,setRouteCalculation]=useState<RouteSelection|null>(null);
 const [savedSelection,setSavedSelection]=useState<{id:string;sequence:number}|null>(null);
 const [endpointChoice,setEndpointChoice]=useState<EndpointChoice|null>(null);
 const [requestedPIN,setRequestedPIN]=useState<{code:string;sequence:number}|null>(null);
 const [nearby,setNearby]=useState<NearbyRequest|null>(null);
 const openPIN=!release||release.pin?.services.postal?(code:string)=>{setRequestedPIN({code,sequence:(requestedPIN?.sequence??0)+1});open('pin-code');}:undefined;
 const panel=(name:Level)=>({shown:level===name,name});
 // The place level shows the last thing chosen: a search result, held here, or else the selected map feature.
 const {found,open:openPlace,drop,cancel}=useFoundPlace(release,selected.setSearch);
 function showPlace(wanted:Wanted,how:How){selected.unchoose();void openPlace(wanted,how);open('place');}
 useEffect(()=>{if(selection)drop();},[selection]);
 const builtScope=useRef(scope);
 useEffect(()=>{if(builtScope.current!==scope){builtScope.current=scope;drop();}},[scope]);
 // A link that also names a map feature shows that feature.
 useEffect(()=>{const wanted=start.selection?.search;if(wanted&&!start.selection?.tile)void openPlace({id:wanted.id,ref:wanted},'restored');},[]);
 const directions=(choice:EndpointChoice)=>{setEndpointChoice(choice);open('directions');};
 return <Sheet label="Map panel" detent={detent} onDetentChange={setDetent} placement={wide?'floating-start':'bottom'} offsetTop={BELOW_PILL} onHeightChange={setSheetHeight} onDismiss={depth>1?back:undefined}
   header={<div className="sheet-header">{depth>1&&<IconButton surface="none" label="Back" onClick={back}><ArrowLeft size={20}/></IconButton>}<h1 id="map-panel" ref={heading} tabIndex={-1}>{TITLES[level]}</h1></div>}>
   <div className="workspace">
   {start.error&&<p className="view-error" role="alert">{start.error}</p>}
   {connection&&(level==='home'||connection.failed)&&<div className="release-notice"><p role="status" aria-label="Map version status">{connection.message}</p><button onClick={()=>location.reload()}>Reload current map</button></div>}
   {privateFocus&&<><p role="status">Public links are paused while the map is focused on a private selection.</p><button disabled={!ready||locating||place.sensitive.current} onClick={camera.returnToPublicView}>Return to public map view</button></>}
   <p role="status" aria-label="Selection status" hidden={level!=='home'&&!(level==='place'&&!found)}>{selected.message}</p>
   <Panel {...panel('home')}>
    <div className="level-links">{hasPostal&&<button onClick={()=>open('pin-code')}>PIN codes</button>}{!publicOnly&&!unavailable&&<button onClick={()=>open('studio')}>Studio</button>}</div>
    <InThisView ready={ready} browse={browseFeatures} items={selected.visible} inspect={f=>{selected.choose(f);open('place');}}/>
   <button disabled={!locating&&!place.sensitive.current&&!place.marker.current} onClick={()=>place.clear()}>Clear location</button>
   <fieldset><legend>Go to coordinates</legend><form onSubmit={e=>{e.preventDefault();camera.goToCoordinate();}}><div className="coordinate-fields"><label>Longitude<input aria-label="Longitude" inputMode="decimal" value={coords[0]} onChange={e=>setCoords([e.target.value,coords[1]])}/></label><label>Latitude<input aria-label="Latitude" inputMode="decimal" value={coords[1]} onChange={e=>setCoords([coords[0],e.target.value])}/></label></div><button disabled={!ready}>Show coordinate</button></form><button disabled={!ready||picker!==null} onClick={dropAtCentre}>Drop pin at map centre</button><p role="status" aria-label="Coordinate status">{camera.coordMessage}</p></fieldset>
   {level==='home'&&<ShareView {...sharing}/>}
   {(national||release?.pin?.synthetic===false)&&<details><summary>About search and coverage</summary>
    {national?<p aria-label="National services scope">India address, place and nearby-place search, PIN lookup with neighbours and road directions come from the national release. Results identify their OpenStreetMap source; source and address review remain pending.</p>:release?.pin?.synthetic===false&&<p aria-label="Regional map scope">{countrySearch?(countryRouting?'India development directions and place search. Results identify their source; PIN boundary availability follows the selected source; nearby POIs remain regional. Complete addresses and source quality review remain pending.':'India development place search. Results identify their source; PIN boundary availability follows the selected source; nearby POIs remain regional. Complete addresses and source quality review remain pending.'):countryRouting?'India development directions · source access checked. Coverage and road-law review pending. Search and postal data remain Bengaluru-only.':'Bengaluru local development region · source admission pending. Search and directions use this region; postal data is incomplete.'}</p>}
   </details>}
    <button onClick={event=>{event.currentTarget.focus();openHelp();}}>Keyboard shortcuts</button>
   </Panel>
   <Panel {...panel('results')}><SearchLevel available={searchAvailable||!!release} privateBoundaries={!publicOnly} postalBoundaries={!release||!!release.pin?.services.postal} shown={level==='results'} request={nearby} onPlace={wanted=>showPlace(wanted,'chosen')} onDrop={drop} onPIN={openPIN} map={instance} onEndpoint={directions} {...{suggest,countrySearch,release}}/></Panel>
   <Panel {...panel('place')}>{!found&&<PlaceCard map={instance} styled={style.styled} shown={level==='place'} onDirections={directions} {...{selection,release,releaseURL,isCountry,sharing}}/>}
    <FoundPlaceCard map={instance} found={found} shown={level==='place'} postalAvailable={hasPostal} onDirections={directions} onPIN={openPIN} onCancel={cancel} onSearch={()=>open('results')} onNearby={(category,point)=>{setNearby({category,point,sequence:(nearby?.sequence??0)+1});open('results');}} {...{release,countrySearch,sharing}}/></Panel>
   <Panel {...panel('pin')}>{pin&&<WhatsHere key={pin.sequence} pin={pin} release={release} countrySearch={countrySearch} addressAvailable={searchAvailable||!!release} postalAvailable={hasPostal} privateAreas={!publicOnly} onPIN={openPIN} onPlace={({id,release,index})=>showPlace({id,ref:{release,index}},'pointed')}
    onDirections={destination=>{setEndpointChoice({endpoint:{label:'Dropped pin',id:'coordinate',point:pin.point},destination,sequence:pin.sequence});open('directions');}}/>}</Panel>
   {hasPostal&&<Panel {...panel('pin-code')}><PostalExplorer release={release} restore={start.selection?.pin} requestedPIN={requestedPIN} onSelection={selected.setPin} map={instance} coordinatePicking={picker!==null}/></Panel>}
   <Panel {...panel('directions')}><RoutePanel release={release} onSelection={setRouteCalculation} onSaved={id=>setSavedSelection(old=>({id,sequence:(old?.sequence??0)+1}))} map={instance} endpointChoice={endpointChoice} pickIndex={typeof picker==='number'?picker:null} onPick={pick}/>{!release&&<><SavedRoutePanel calculation={routeCalculation} map={instance} requested={savedSelection} onPrivateFocus={camera.beginPrivateFocus}/><AnalysisPanel selection={routeCalculation} map={instance}/></>}</Panel>
   <Panel {...panel('layers')}><LayersSheet map={instance} {...{ready,style,countryURL,scope,changeScope,country,countrySearch,countryRouting,terrainURL,publicOnly,release,notices}}/></Panel>
   {!publicOnly&&<Panel {...panel('account')}><Account/>{!session?.available&&<p>{session?'Sign-in is not available here. The map, search and directions work without an account.':'Checking your account…'}</p>}{!release&&<RelationsPanel/>}</Panel>}
   {!publicOnly&&<Panel {...panel('studio')}><RoadPanel map={instance} onPrivateFocus={camera.beginPrivateFocus} onPointPick={letGo}/><AreaStudio releaseURL={releaseURL} workspaceMap={instance}/></Panel>}
   </div>
  </Sheet>;
}
