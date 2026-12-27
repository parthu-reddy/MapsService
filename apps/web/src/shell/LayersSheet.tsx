import type {ReactNode} from 'react';
import {SegmentedControl,Switch} from '@labouffe/ui';
import type {Map as MapGL} from 'maplibre-gl';
import {PrivateAreas} from '../map/PrivateAreas';
import {TerrainControl} from '../map/TerrainControl';
import type {CountryMap} from '../map/country';
import {HIGHWAYS,INDIA,type MapScope} from '../map/model';
import type {ReleaseClient} from '../map/release';
import type {StyleChoice} from '../map/theme';
import type {useLocation} from '../map/useLocation';
import type {useMapStyle} from '../map/useMapStyle';
import {LABEL} from './copy';

const STYLES:{value:StyleChoice;label:string}[]=[{value:'auto',label:LABEL.auto},{value:'streets',label:LABEL.light},{value:'dark',label:LABEL.dark}];
const NO_AREAS=LABEL.privateOverlaysAwaitThe;

/** How the map looks and what it shows: the everyday choices first, then coverage, elevation, what is seldom
 * needed and the fine print. */
export function LayersSheet({map,ready,style,countryURL,scope,changeScope,country,countrySearch,countryRouting,terrainURL,publicOnly,release,notices,yourPlaces,pitch,location,openHelp,share,about}:{
 /** The view's tilt, which changes when a move ends. */
 pitch:number;location:ReturnType<typeof useLocation>;openHelp:()=>void;
 /** Given where no account panel holds it. */
 share?:ReactNode;about?:ReactNode;
 /** The stars of the account's places, for a signed-in visitor only. */
 yourPlaces?:{shown:boolean;show:(on:boolean)=>void};
 map:MapGL|null;ready:boolean;style:ReturnType<typeof useMapStyle>;countryURL?:string;scope:MapScope;changeScope:(next:MapScope)=>void;
 country:CountryMap|null;countrySearch:boolean;countryRouting:boolean;terrainURL?:string;publicOnly:boolean;release?:ReleaseClient;notices:string[]}){
 const {choice,chooseStyle,filters,setFilters,stateFilter}=style,isCountry=scope==='india';
 return <>
  <fieldset><legend>{LABEL.mapStyle}</legend><SegmentedControl label={LABEL.mapStyle} value={choice} onChange={chooseStyle} options={STYLES}/></fieldset>
  <fieldset><legend>{LABEL.layers}</legend>
   <Switch label={LABEL.roads} checked={filters.roads} onChange={roads=>setFilters({...filters,roads})}>{LABEL.roads}</Switch>
   {!publicOnly?<PrivateAreas map={map}/>:<Switch label={'My areas '+NO_AREAS} checked={false} disabled onChange={()=>{}}><span>My areas <small>{NO_AREAS}</small></span></Switch>}
   {yourPlaces&&<Switch label={LABEL.yourPlaces} checked={yourPlaces.shown} onChange={yourPlaces.show}>{LABEL.yourPlaces}</Switch>}
   <label>State<select aria-label={LABEL.state} value={stateFilter} disabled={!ready} onChange={e=>style.setStateFilter(e.target.value)}><option value="">{LABEL.allStateBoundaries}</option><option value="hidden">{LABEL.hideStateBoundaries}</option>{style.states.map(state=><option key={state.id} value={state.id}>{state.name}</option>)}</select></label>
  </fieldset>
  {countryURL&&<fieldset><legend>{LABEL.mapCoverage}</legend><label>Basemap<select aria-label={LABEL.mapCoverage} value={scope} onChange={e=>changeScope(e.target.value as MapScope)}><option value="india">{LABEL.indiaBasemap}</option><option value="regional">{LABEL.bengaluruDetail}</option></select></label>{isCountry&&<p aria-label={LABEL.indiaBasemapScope}>India OSM basemap · {country?.omissions.toLocaleString('en-IN')??LABEL.checking} polygon shapes omitted and recorded. {countrySearch?'Place search includes country development data. Directions use the India development graph when available. PIN boundary availability follows the selected source; nearby POIs remain regional.':countryRouting?'Directions use the India development graph. Search and postal data remain limited to Bengaluru.':LABEL.searchDirectionsAndPostal}</p>}</fieldset>}
  <fieldset><legend>{LABEL.openMap}</legend>
   <Switch label={LABEL.tiltedView} checked={pitch>0.01} disabled={!map} onChange={on=>map?.easeTo({pitch:on?60:0,duration:900})}>{LABEL.tiltedView}</Switch>
   <div className="level-links">{isCountry&&<button type="button" disabled={!map} onClick={()=>map?.fitBounds(INDIA,{padding:35,duration:0})}>{LABEL.fitIndia}</button>}
    {(location.locating||location.shown)&&<button type="button" onClick={()=>location.clear()}>{LABEL.clearLocation}</button>}
    <button type="button" onClick={event=>{event.currentTarget.focus();openHelp();}}>{LABEL.keyboardShortcuts}</button></div>
   {share}
  </fieldset>
  <TerrainControl map={map} url={isCountry?undefined:terrainURL}/>
  <details><summary>{LABEL.highwayClasses}</summary><div className="highways">{HIGHWAYS.map(h=><label key={h}><input type="checkbox" checked={filters.highways.includes(h)} onChange={e=>setFilters({...filters,highways:e.target.checked?[...filters.highways,h]:filters.highways.filter(x=>x!==h)})}/>{h}</label>)}</div></details>
  <details className="capability"><summary>{LABEL.mapAvailability}</summary>{!isCountry&&release?.pin?.source_times?.tiles&&<p aria-label={LABEL.basemapSourceDate}>Basemap source date {release.pin.source_times.tiles}</p>}<p>{LABEL.nativeDetailEndsAt}</p><p>{terrainURL&&!isCountry?'Terrain and hillshade require an activated elevation source. Satellite and hybrid remain unavailable without admitted imagery data.':'Terrain, hillshade, satellite and hybrid are unavailable without admitted elevation or imagery data.'}</p>{notices.map(text=><p key={text} aria-label={LABEL.dataNotice}>{text}</p>)}</details>
  {about}
 </>;
}
