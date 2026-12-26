import {useEffect,useRef,useState,type RefObject} from 'react';
import {ArrowLeft,Briefcase,House} from 'lucide-react';
import {Chip,ChipRow,IconButton,Sheet} from '@labouffe/ui';
import type {Map as MapGL} from 'maplibre-gl';
import {Account} from '../Account';
import {usePrivateScope,useSession} from '../Session';
import {AreaStudio} from '../areas/LazyAreaStudio';
import {AnalysisPanel,RelationsPanel,SavedRoutes} from '../map/LazyPanels';
import type {RouteSelection} from '../map/analyses';
import type {CountryMap} from '../map/country';
import type {RouteCapabilities} from '../map/directions';
import {DirectionsLevel} from '../directions/DirectionsLevel';
import type {EndpointChoice} from '../map/discovery';
import type {Pin} from '../map/gestures';
import type {MapScope,PublicSelection} from '../map/model';
import type {ReleaseClient} from '../map/release';
import type {useCamera} from '../map/useCamera';
import type {useLocation} from '../map/useLocation';
import type {useMapStyle} from '../map/useMapStyle';
import type {useSelection} from '../map/useSelection';
import type {Place} from '../places/api';
import {SavePlace,type Target} from '../places/SavePlace';
import {kept} from '../places/forget';
import {usePlacePins} from '../places/usePlacePins';
import {usePlaces} from '../places/usePlaces';
import {Settings,YourPlaces} from '../places/YourPlaces';
import {RoadPanel} from '../roads/LazyRoadPanel';
import {readPrivateReference} from '../map/view-state';
import {useOnceNeeded} from '../lazy-panel';
import {NO_STUDIO_FOCUS,watchStudioFocus} from '../studio/focus';
import {StudioLevel} from '../studio/StudioLevel';
import {StudioRail} from '../studio/StudioRail';
import {studioAccess,studioTools,type ToolID} from '../studio/tools';
import {FoundPlaceCard} from '../search/FoundPlaceCard';
import {PinLevel} from '../search/PinLevel';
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
import type {useTrip} from '../navigate/useTrip';
import {COPY,LABEL} from './copy';

/** What a deployment served by a pinned release says about its connection to it. */
export type Connection={message:string;failed:boolean};
const TITLES:Record<Level,string>={home:LABEL.explore,results:LABEL.search,place:LABEL.placeDetails,pin:LABEL.whatsHere,'pin-code':LABEL.pinCodes,directions:LABEL.directions,layers:LABEL.layers,account:LABEL.yourAccount,studio:LABEL.studio};
type Props={releaseURL:string;release?:ReleaseClient;countryURL?:string;countryRouting:boolean;countrySearch:boolean;terrainURL?:string;searchAvailable:boolean;suggest:boolean;notices:string[];connection?:Connection;
 start:{selection?:PublicSelection;error:string};scope:MapScope;changeScope:(next:MapScope)=>void;browseFeatures:()=>void;
 pin:Pin|null;dropAtCentre:()=>void;dropPinAt:(point:[number,number],saved?:boolean)=>void;removePin:()=>void;
 instance:MapGL|null;country:CountryMap|null;ready:boolean;
 place:ReturnType<typeof useLocation>;selected:ReturnType<typeof useSelection>;style:ReturnType<typeof useMapStyle>;camera:ReturnType<typeof useCamera>;
 /** A panel wants a point from the map: a sheet that covers the whole map makes way. */
 showMap:()=>void;trip:ReturnType<typeof useTrip>;routes?:RouteCapabilities;
 heading:RefObject<HTMLHeadingElement|null>;navigation:ReturnType<typeof useNavigation>;wide:boolean;setSheetHeight:(height:number)=>void;hasPostal:boolean;openHelp:()=>void;search:()=>void;unavailable:boolean};

/** The sheet and every level in it. Its own chunk, which arrives after the map has been asked for: the map must not wait
 * for the panels. Every panel stays mounted and only the current level is shown, so moving between levels loses no
 * half-finished search, route or edit. */
export function Levels({releaseURL,release,countryURL,countryRouting,countrySearch,terrainURL,searchAvailable,suggest,notices,connection,start,scope,changeScope,browseFeatures,pin,dropAtCentre,dropPinAt,removePin,
 instance,country,ready,place,selected,style,camera,showMap,trip,routes,heading,navigation,wide,setSheetHeight,hasPostal,openHelp,search,unavailable}:Props){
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
 const places=usePlaces();usePlacePins(instance,places.store,places.signedIn&&places.shown);
 const [signInAsked,setSignInAsked]=useState(0),placeTrips=useRef(0);
 // The directions clear their own stops.
 usePrivateScope({validate:async()=>{},clear:reason=>{
  if(endpointChoice&&!kept(reason,endpointChoice.endpoint))setEndpointChoice(null);
  if(found&&!kept(reason,found))drop();
  if(pin&&!kept(reason,pin))removePin();
 }},'saved_places');
 const save=publicOnly||session&&!session.available?undefined:(target:Target)=><SavePlace key={'save:'+(target.ref??target.point.join())} places={places} target={target} onSignIn={()=>{setSignInAsked(n=>n+1);open('account');}}/>;
 // A saved place is private: the public view is kept first, so no link or remembered view takes its position.
 function directionsToPlace(to:Place){camera.beginPrivateFocus();directions({endpoint:{label:to.label,id:'coordinate',point:[...to.point],saved:true},destination:true,sequence:++placeTrips.current});}
 function openSaved(to:Place){
  camera.beginPrivateFocus();
  if(to.feature_ref)showPlace({id:to.feature_ref},'saved');else dropPinAt(to.point,true);
  // Three frames: the level has opened, the map knows what the sheet leaves free, and a new pin has made its own move,
  // which this one replaces.
  requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>instance?.easeTo({center:to.point,zoom:Math.max(instance.getZoom(),15),duration:800}))));
 }
 // Studio. Its private focus of the camera ends when it is left, and only its own.
 const wasSignedIn=useRef(false);if(session)wasSignedIn.current=session.authenticated;
 const access=studioAccess(session,wasSignedIn.current),tools=studioTools({signedIn:access==='in',release:!!release});
 const [tool,setTool]=useState<ToolID>('areas'),inStudio=level==='studio';
 const studioKept=useOnceNeeded(()=>access==='in'||!!readPrivateReference('area')||!!readPrivateReference('road'));
 const studioFocus=useRef(NO_STUDIO_FOCUS);
 useEffect(()=>{const {next,restore}=watchStudioFocus(studioFocus.current,{inStudio,focused:privateFocus});studioFocus.current=next;if(restore)camera.returnToPublicView();},[inStudio,privateFocus]);
 const shortcuts=level==='home'&&(wide||detent!=='full')?[{place:places.home,text:LABEL.directionsHome,Icon:House},{place:places.work,text:LABEL.directionsToWork,Icon:Briefcase}].filter(s=>s.place):[];
 return <>
  {shortcuts.length>0&&<section className="place-shortcuts"><ChipRow label={LABEL.yourShortcuts}>{shortcuts.map(({place:to,text,Icon})=><Chip key={text} icon={<Icon size={16}/>} onClick={()=>directionsToPlace(to!)}>{text}</Chip>)}</ChipRow></section>}
  {inStudio&&tools.length>0&&<StudioRail tools={tools} chosen={tool} choose={setTool} close={back} wide={wide}/>}
  <Sheet label={LABEL.mapPanel} detent={detent} onDetentChange={next=>{if(next!==detent)navigator.vibrate?.(10);setDetent(next);}} placement={wide?'floating-start':'bottom'} offsetTop={BELOW_PILL} onHeightChange={setSheetHeight} onDismiss={depth>1?back:undefined}
   header={<div className="sheet-header">{depth>1&&<IconButton surface="none" label={LABEL.back} onClick={back}><ArrowLeft size={20}/></IconButton>}<h1 id="map-panel" ref={heading} tabIndex={-1}>{TITLES[level]}</h1></div>}>
   <div className="workspace">
   {start.error&&<p className="view-error" role="alert">{start.error}</p>}
   {connection&&(level==='home'||connection.failed)&&<div className="release-notice"><p role="status" aria-label={LABEL.mapVersionStatus}>{connection.message}</p><button onClick={()=>location.reload()}>{LABEL.reloadCurrentMap}</button></div>}
   {privateFocus&&<><p role="status">{COPY.map.privateView}</p><button disabled={!ready||locating||place.sensitive.current} onClick={camera.returnToPublicView}>{LABEL.returnToPublicMap}</button></>}
   <p role="status" aria-label={LABEL.selectionStatus} hidden={level!=='home'&&!(level==='place'&&!found)}>{selected.message}</p>
   <Panel {...panel('home')}>
    <InThisView ready={ready} browse={browseFeatures} items={selected.visible} inspect={f=>{selected.choose(f);open('place');}}/>
   <button disabled={!locating&&!place.sensitive.current&&!place.marker.current} onClick={()=>place.clear()}>{LABEL.clearLocation}</button>
   <fieldset><legend>{LABEL.goToCoordinates}</legend><form onSubmit={e=>{e.preventDefault();camera.goToCoordinate();}}><div className="coordinate-fields"><label>Longitude<input aria-label={LABEL.longitude} inputMode="decimal" value={coords[0]} onChange={e=>setCoords([e.target.value,coords[1]])}/></label><label>Latitude<input aria-label={LABEL.latitude} inputMode="decimal" value={coords[1]} onChange={e=>setCoords([coords[0],e.target.value])}/></label></div><button disabled={!ready}>{LABEL.showCoordinate}</button></form><button disabled={!ready} onClick={dropAtCentre}>{LABEL.dropPinAtMap}</button><p role="status" aria-label={LABEL.coordinateStatus}>{camera.coordMessage}</p></fieldset>
   {level==='home'&&<ShareView {...sharing}/>}
   {(national||release?.pin?.synthetic===false)&&<details><summary>{LABEL.aboutSearchAndCoverage}</summary>
    {national?<p aria-label={LABEL.nationalServicesScope}>India address, place and nearby-place search, PIN lookup with neighbours and road directions come from the national release. Results identify their OpenStreetMap source; source and address review remain pending.</p>:release?.pin?.synthetic===false&&<p aria-label={LABEL.regionalMapScope}>{countrySearch?(countryRouting?'India development directions and place search. Results identify their source; PIN boundary availability follows the selected source; nearby POIs remain regional. Complete addresses and source quality review remain pending.':'India development place search. Results identify their source; PIN boundary availability follows the selected source; nearby POIs remain regional. Complete addresses and source quality review remain pending.'):countryRouting?'India development directions · source access checked. Coverage and road-law review pending. Search and postal data remain Bengaluru-only.':'Bengaluru local development region · source admission pending. Search and directions use this region; postal data is incomplete.'}</p>}
   </details>}
    <button onClick={event=>{event.currentTarget.focus();openHelp();}}>{LABEL.keyboardShortcuts}</button>
   </Panel>
   <Panel {...panel('results')}><SearchLevel available={searchAvailable||!!release} privateContent={!publicOnly} onPrivateFocus={camera.beginPrivateFocus} onShowMap={showMap} onWhatsHere={at=>dropPinAt(at)} postalBoundaries={!release||!!release.pin?.services.postal} shown={level==='results'} request={nearby} onPlace={wanted=>showPlace(wanted,'chosen')} onDrop={drop} onPIN={openPIN} map={instance} onEndpoint={directions} {...{suggest,countrySearch,release}}/></Panel>
   <Panel {...panel('place')}>{!found&&<PlaceCard map={instance} styled={style.styled} shown={level==='place'} onDirections={directions} {...{selection,release,releaseURL,isCountry,sharing}}/>}
    <FoundPlaceCard map={instance} found={found} shown={level==='place'} postalAvailable={hasPostal} onDirections={choice=>directions({...choice,endpoint:{...choice.endpoint,saved:found?.saved}})} onPIN={openPIN} onCancel={cancel} save={save} onSearch={()=>open('results')} onNearby={(category,point)=>{setNearby({category,point,sequence:(nearby?.sequence??0)+1});open('results');}} {...{release,countrySearch,sharing}}/></Panel>
   <Panel {...panel('pin')}>{pin&&<WhatsHere key={pin.sequence} save={save} pin={pin} release={release} countrySearch={countrySearch} addressAvailable={searchAvailable||!!release} postalAvailable={hasPostal} privateAreas={!publicOnly} onPIN={openPIN} onPlace={({id,release,index})=>showPlace({id,ref:{release,index}},'pointed')}
    onDirections={destination=>{setEndpointChoice({endpoint:{label:LABEL.droppedPin,id:'coordinate',point:pin.point,saved:pin.saved},destination,sequence:pin.sequence});open('directions');}}/>}</Panel>
   {hasPostal&&<Panel {...panel('pin-code')}><PinLevel quiet={level==='directions'} onSearch={search} release={release} restore={start.selection?.pin} requestedPIN={requestedPIN} onSelection={selected.setPin} map={instance}/></Panel>}
   <Panel {...panel('directions')}><DirectionsLevel shown={level==='directions'} routes={routes} suggest={suggest} locate={place.once} navigation={trip} release={release} onSelection={setRouteCalculation} onSaved={id=>setSavedSelection(old=>({id,sequence:(old?.sequence??0)+1}))} map={instance} endpointChoice={endpointChoice}/></Panel>
   <Panel {...panel('layers')}><LayersSheet map={instance} yourPlaces={places.signedIn?places:undefined} {...{ready,style,countryURL,scope,changeScope,country,countrySearch,countryRouting,terrainURL,publicOnly,release,notices}}/></Panel>
   {!publicOnly&&<Panel {...panel('account')}><Account ask={signInAsked}/>{!session?.available&&<p>{session?'Sign-in is not available here. The map, search and directions work without an account.':LABEL.checkingYourAccount}</p>}<YourPlaces places={places} onSet={search} onOpen={openSaved} onDirections={directionsToPlace}/>{!release&&<SavedRoutes calculation={routeCalculation} map={instance} requested={savedSelection} onPrivateFocus={camera.beginPrivateFocus}/>}{session?.authenticated&&!unavailable&&<button onClick={()=>open('studio')}>{LABEL.openStudio}</button>}<Settings openStyle={()=>open('layers')}/></Panel>}
   {!publicOnly&&<Panel {...panel('studio')}><StudioLevel access={access} shown={inStudio} tools={tools} chosen={tool} kept={studioKept} onAccount={()=>open('account')} panels={{
    areas:<AreaStudio shown={inStudio&&access==='in'&&tool==='areas'} releaseURL={releaseURL} workspaceMap={instance}/>,
    roads:<RoadPanel map={instance} onPrivateFocus={camera.beginPrivateFocus} onPointPick={showMap}/>,
    compare:<RelationsPanel/>,
    analyses:release?undefined:<AnalysisPanel selection={routeCalculation} map={instance}/>,
   }}/></Panel>}
   </div>
  </Sheet>
 </>;
}
