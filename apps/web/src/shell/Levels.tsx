import {useEffect,useRef,useState,type RefObject} from 'react';
import {ArrowLeft,X} from 'lucide-react';
import {IconButton,Sheet} from '@labouffe/ui';
import type {Map as MapGL} from 'maplibre-gl';
import {Account} from '../Account';
import {useSession} from '../Session';
import {AreaStudio} from '../areas/LazyAreaStudio';
import {AnalysisPanel,RelationsPanel,SavedRoutes} from '../map/LazyPanels';
import type {RouteSelection} from '../map/analyses';
import type {CountryMap} from '../map/country';
import type {RouteCapabilities} from '../map/directions';
import {DirectionsLevel} from '../directions/DirectionsLevel';
import type {Pin} from '../map/gestures';
import type {MapScope,PublicSelection} from '../map/model';
import type {ReleaseClient} from '../map/release';
import type {useCamera} from '../map/useCamera';
import type {useLocation} from '../map/useLocation';
import type {useMapStyle} from '../map/useMapStyle';
import type {useSelection} from '../map/useSelection';
import {SavePlace,type Target} from '../places/SavePlace';
import {usePlacePins} from '../places/usePlacePins';
import {Settings,YourPlaces} from '../places/YourPlaces';
import {RoadPanel} from '../roads/LazyRoadPanel';
import {readPrivateReference} from '../map/view-state';
import {useOnceNeeded} from '../lazy-panel';
import {NO_STUDIO_FOCUS,watchStudioFocus} from '../studio/focus';
import {ServicesLevel} from '../services/LazyServices';
import type {Services} from '../services/useServices';
import {StudioLevel} from '../studio/StudioLevel';
import {StudioRail} from '../studio/StudioRail';
import {studioAccess,studioTools,type ToolID} from '../studio/tools';
import {foundTitle} from '../search/found';
import {FoundPlaceCard} from '../search/FoundPlaceCard';
import {PinLevel} from '../search/PinLevel';
import {LayersSheet} from './LayersSheet';
import {Panel} from './Panel';
import {featureName} from './feature-name';
import {PlaceCard} from './PlaceCard';
import {ShareView} from './ShareView';
import {WhatsHere} from './WhatsHere';
import {onSheet,type Level} from './navigation';
import {BELOW_PILL} from './space';
import type {useNavigation} from './useNavigation';
import type {Tasks} from './useTasks';
import type {useTrip} from '../navigate/useTrip';
import {COPY,LABEL} from './copy';

/** What a deployment served by a pinned release says about its connection to it. */
export type Connection={message:string;failed:boolean};
const TITLES:Record<Level,string>={home:LABEL.openMap,search:LABEL.search,place:LABEL.aPlace,pin:LABEL.whatsHere,'pin-code':LABEL.pinCodes,directions:LABEL.directions,layers:LABEL.layers,account:LABEL.yourAccount,studio:LABEL.studio,services:LABEL.services,provider:LABEL.provider,booking:LABEL.booking};
type Props={releaseURL:string;release?:ReleaseClient;countryURL?:string;countryRouting:boolean;countrySearch:boolean;terrainURL?:string;searchAvailable:boolean;suggest:boolean;notices:string[];
 start:{selection?:PublicSelection};scope:MapScope;changeScope:(next:MapScope)=>void;tasks:Tasks;
 /** Missing where this Maps has no services. */services?:Services;onGone:(provider:string)=>void;
 pin:Pin|null;instance:MapGL|null;country:CountryMap|null;ready:boolean;
 place:ReturnType<typeof useLocation>;selected:ReturnType<typeof useSelection>;style:ReturnType<typeof useMapStyle>;camera:ReturnType<typeof useCamera>;
 /** A panel wants a point from the map: a sheet that covers the whole map makes way. */
 showMap:()=>void;coverMap:()=>void;trip:ReturnType<typeof useTrip>;routes?:RouteCapabilities;
 heading:RefObject<HTMLHeadingElement|null>;navigation:ReturnType<typeof useNavigation>;wide:boolean;setSheetHeight:(height:number)=>void;hasPostal:boolean;openHelp:()=>void;search:()=>void;unavailable:boolean};

/** The sheet and every level in it. Its own chunk, which arrives after the map has been asked for: the map must not wait
 * for the panels. Every panel stays mounted and only the current level is shown, so moving between levels loses no
 * half-finished route or edit. With only the map or the search bar open there is no sheet to see. */
export function Levels({releaseURL,release,countryURL,countryRouting,countrySearch,terrainURL,searchAvailable,suggest,notices,start,scope,changeScope,tasks,services,onGone,pin,
 instance,country,ready,place,selected,style,camera,showMap,coverMap,trip,routes,heading,navigation,wide,setSheetHeight,hasPostal,openHelp,search,unavailable}:Props){
 const {session}=useSession();
 const {level,depth,detent,open,back,home,setDetent}=navigation;
 const national=!!release&&!!releaseURL,publicOnly=!!release&&!releaseURL,isCountry=scope==='india';
 const {locating}=place,{selection}=selected,{privateFocus}=camera;
 const {places,found,from,directions,openPIN}=tasks;
 const sharing={camera,ready,locating,sensitiveLocation:place.sensitive.current};
 const [routeCalculation,setRouteCalculation]=useState<RouteSelection|null>(null);
 const [savedSelection,setSavedSelection]=useState<{id:string;sequence:number}|null>(null);
 const panel=(name:Level)=>({shown:level===name,name});
 usePlacePins(instance,places.store,places.signedIn&&places.shown);
 const save=publicOnly||session&&!session.available?undefined:(target:Target)=><SavePlace key={'save:'+(target.ref??target.point.join())} places={places} target={target} onSignIn={tasks.signIn}/>;
 // Studio. Its private focus of the camera ends when it is left, and only its own.
 const wasSignedIn=useRef(false);if(session)wasSignedIn.current=session.authenticated;
 const access=studioAccess(session,wasSignedIn.current),tools=studioTools({signedIn:access==='in',release:!!release});
 const [tool,setTool]=useState<ToolID>('areas'),inStudio=level==='studio';
 const studioKept=useOnceNeeded(()=>access==='in'||!!readPrivateReference('area')||!!readPrivateReference('road'));
 const studioFocus=useRef(NO_STUDIO_FOCUS);
 useEffect(()=>{const {next,restore}=watchStudioFocus(studioFocus.current,{inStudio,focused:privateFocus});studioFocus.current=next;if(restore)camera.returnToPublicView();},[inStudio,privateFocus]);
 // A card is named by its place and closes to the map; Back is there only where something else lies under it.
 const card=level==='place'||level==='pin'||level==='provider',asked=services?.visit?.enquiry?services.visit.name||services.provider?.name||LABEL.yourQuestion:'',title=level==='provider'?services?.provider?.name||TITLES.provider:level==='booking'&&asked?asked:level!=='place'?TITLES[level]:found?foundTitle(found):selection?featureName(selection):TITLES.place;
 const inServices=level==='services'||level==='provider'||level==='booking',servicesKept=useOnceNeeded(()=>inServices);
 return <>
  {inStudio&&tools.length>0&&<StudioRail tools={tools} chosen={tool} choose={setTool} close={back} wide={wide}/>}
  <Sheet className={onSheet(level)?undefined:'sheet-away'} label={LABEL.mapPanel} detent={detent} onDetentChange={next=>{if(next!==detent)navigator.vibrate?.(10);setDetent(next);}} placement={wide?'floating-start':'bottom'} offsetTop={BELOW_PILL} onHeightChange={setSheetHeight} onDismiss={depth>1?back:undefined}
   header={<div className="sheet-header">{depth>(card?2:1)&&<IconButton surface="none" label={LABEL.back} onClick={back}><ArrowLeft size={20}/></IconButton>}<h1 id="map-panel" ref={heading} tabIndex={-1}>{title}</h1>{card&&<IconButton surface="none" className="card-close" label={LABEL.close} onClick={home}><X size={20}/></IconButton>}</div>}>
   {/* Beside the other panels and not among them: their rules for plain buttons and fields would reach into the shared screens. */}
   {services&&servicesKept&&<div className="services" hidden={!inServices}><ServicesLevel work={services} covered={!wide&&detent==='full'} onDirections={directions} origin={tasks.origin} {...{level,map:instance,release,places,showMap,coverMap,onGone}}/></div>}
   <div className="workspace" hidden={inServices}>
   <Panel {...panel('place')}>{!found&&<PlaceCard map={instance} styled={style.styled} shown={level==='place'} onDirections={directions} {...{selection,from,release,releaseURL,isCountry,sharing}}/>}
    <FoundPlaceCard map={instance} found={found} shown={level==='place'} postalAvailable={hasPostal} onDirections={choice=>directions({...choice,endpoint:{...choice.endpoint,saved:found?.saved}})} onPIN={openPIN} onCancel={tasks.cancel} save={save} onSearch={search} {...{from,release,countrySearch,sharing}}/></Panel>
   <Panel {...panel('pin')}>{pin&&<WhatsHere key={pin.sequence} save={save} pin={pin} from={from} release={release} countrySearch={countrySearch} addressAvailable={searchAvailable||!!release} postalAvailable={hasPostal} privateAreas={!publicOnly} onPIN={openPIN} onPlace={({id,release,index})=>tasks.showPlace({id,ref:{release,index}},'pointed')}
    onDirections={()=>directions({endpoint:{label:LABEL.droppedPin,id:'coordinate',point:pin.point,saved:pin.saved},destination:true,sequence:pin.sequence})}/>}</Panel>
   {hasPostal&&<Panel {...panel('pin-code')}><PinLevel quiet={level==='directions'} onSearch={search} release={release} restore={start.selection?.pin} requestedPIN={tasks.requestedPIN} onSelection={selected.setPin} map={instance}/></Panel>}
   <Panel {...panel('directions')}><DirectionsLevel shown={level==='directions'} routes={routes} suggest={suggest} locate={place.once} navigation={trip} release={release} onSelection={setRouteCalculation} onSaved={id=>setSavedSelection(old=>({id,sequence:(old?.sequence??0)+1}))} map={instance} endpointChoice={tasks.endpointChoice}/></Panel>
   <Panel {...panel('layers')}><LayersSheet map={instance} pitch={camera.view.pitch} location={place} openHelp={openHelp} share={publicOnly&&level==='layers'?<ShareView {...sharing}/>:undefined} yourPlaces={places.signedIn?places:undefined} {...{ready,style,countryURL,scope,changeScope,country,countrySearch,countryRouting,terrainURL,publicOnly,release,notices}}
    about={(national||release?.pin?.synthetic===false)&&<details><summary>{LABEL.aboutSearchAndCoverage}</summary>
    {national?<p aria-label={LABEL.nationalServicesScope}>India address and place search, places in view, PIN lookup with neighbours and road directions come from the national release. Results identify their source; source and address review remain pending.</p>:<p aria-label={LABEL.regionalMapScope}>{countrySearch?(countryRouting?'India development directions and place search. Results identify their source; PIN boundary availability follows the selected source. Complete addresses and source quality review remain pending.':'India development place search. Results identify their source; PIN boundary availability follows the selected source. Complete addresses and source quality review remain pending.'):countryRouting?'India development directions · source access checked. Coverage and road-law review pending. Search and postal data remain Bengaluru-only.':'Bengaluru local development region · source admission pending. Search and directions use this region; postal data is incomplete.'}</p>}
   </details>}/></Panel>
   {!publicOnly&&<Panel {...panel('account')}><Account ask={tasks.signInAsked} apps={!wide}/>{!session?.available&&<p>{session?'Sign-in is not available here. The map, search and directions work without an account.':LABEL.checkingYourAccount}</p>}<YourPlaces places={places} onSet={search} onOpen={to=>tasks.openSaved(to)} onDirections={tasks.directionsToPlace}/>{level==='account'&&<section aria-label={LABEL.shareThisView}><h2>{LABEL.shareThisView}</h2><ShareView {...sharing}/></section>}{!release&&<SavedRoutes calculation={routeCalculation} map={instance} requested={savedSelection} onPrivateFocus={camera.beginPrivateFocus}/>}{session?.authenticated&&!unavailable&&<button onClick={()=>open('studio')}>{LABEL.openStudio}</button>}<Settings openStyle={()=>open('layers')}/></Panel>}
   {!publicOnly&&<Panel {...panel('studio')}><StudioLevel access={access} shown={inStudio} tools={tools} chosen={tool} kept={studioKept} onAccount={()=>open('account')} panels={{
    areas:<AreaStudio shown={inStudio&&access==='in'&&tool==='areas'} releaseURL={releaseURL} workspaceMap={instance}/>,
    roads:<RoadPanel map={instance} onPrivateFocus={camera.beginPrivateFocus} onPointPick={showMap}/>,
    compare:<RelationsPanel/>,
    analyses:release?undefined:<AnalysisPanel selection={routeCalculation} map={instance}/>,
   }}/></Panel>}
   {privateFocus&&<div className="private-view"><p role="status">{COPY.map.privateView}</p><button disabled={!ready||locating||place.sensitive.current} onClick={camera.returnToPublicView}>{LABEL.returnToPublicMap}</button></div>}
   </div>
  </Sheet>
 </>;
}
