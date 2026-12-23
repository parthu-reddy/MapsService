import {SegmentedControl,Switch} from '@labouffe/ui';
import type {Map as MapGL} from 'maplibre-gl';
import {PrivateAreas} from '../map/PrivateAreas';
import {TerrainControl} from '../map/TerrainControl';
import type {CountryMap} from '../map/country';
import {HIGHWAYS,type MapScope} from '../map/model';
import type {ReleaseClient} from '../map/release';
import type {StyleChoice} from '../map/theme';
import type {useMapStyle} from '../map/useMapStyle';

const STYLES:{value:StyleChoice;label:string}[]=[{value:'auto',label:'Auto'},{value:'streets',label:'Light'},{value:'dark',label:'Dark'}];
const NO_AREAS='Private overlays await the identity connection';

/** How the map looks and what it shows: the everyday choices first, then coverage, elevation and the fine print. */
export function LayersSheet({map,ready,style,countryURL,scope,changeScope,country,countrySearch,countryRouting,terrainURL,publicOnly,release,notices,yourPlaces}:{
 /** The stars of the account's places, for a signed-in visitor only. */
 yourPlaces?:{shown:boolean;show:(on:boolean)=>void};
 map:MapGL|null;ready:boolean;style:ReturnType<typeof useMapStyle>;countryURL?:string;scope:MapScope;changeScope:(next:MapScope)=>void;
 country:CountryMap|null;countrySearch:boolean;countryRouting:boolean;terrainURL?:string;publicOnly:boolean;release?:ReleaseClient;notices:string[]}){
 const {choice,chooseStyle,filters,setFilters,stateFilter}=style,isCountry=scope==='india';
 return <>
  <fieldset><legend>Map style</legend><SegmentedControl label="Map style" value={choice} onChange={chooseStyle} options={STYLES}/></fieldset>
  <fieldset><legend>Layers</legend>
   <Switch label="Roads" checked={filters.roads} onChange={roads=>setFilters({...filters,roads})}>Roads</Switch>
   <Switch label="Places of interest" checked={filters.pois} onChange={pois=>setFilters({...filters,pois})}>Places of interest</Switch>
   {!publicOnly?<PrivateAreas map={map}/>:<Switch label={'My areas '+NO_AREAS} checked={false} disabled onChange={()=>{}}><span>My areas <small>{NO_AREAS}</small></span></Switch>}
   {yourPlaces&&<Switch label="Your places" checked={yourPlaces.shown} onChange={yourPlaces.show}>Your places</Switch>}
   <label>State<select aria-label="State" value={stateFilter} disabled={!ready} onChange={e=>style.setStateFilter(e.target.value)}><option value="">All state boundaries</option><option value="hidden">Hide state boundaries</option>{style.states.map(state=><option key={state.id} value={state.id}>{state.name}</option>)}</select></label>
  </fieldset>
  {countryURL&&<fieldset><legend>Map coverage</legend><label>Basemap<select aria-label="Map coverage" value={scope} onChange={e=>changeScope(e.target.value as MapScope)}><option value="india">India basemap</option><option value="regional">Bengaluru detail</option></select></label>{isCountry&&<p aria-label="India basemap scope">India OSM basemap · {country?.omissions.toLocaleString('en-IN')??'Checking'} polygon shapes omitted and recorded. {countrySearch?'Place search includes country development data. Directions use the India development graph when available. PIN boundary availability follows the selected source; nearby POIs remain regional.':countryRouting?'Directions use the India development graph. Search and postal data remain limited to Bengaluru.':'Search, directions and postal data remain limited to Bengaluru.'}</p>}</fieldset>}
  <TerrainControl map={map} url={isCountry?undefined:terrainURL}/>
  <details><summary>Highway classes</summary><div className="highways">{HIGHWAYS.map(h=><label key={h}><input type="checkbox" checked={filters.highways.includes(h)} onChange={e=>setFilters({...filters,highways:e.target.checked?[...filters.highways,h]:filters.highways.filter(x=>x!==h)})}/>{h}</label>)}</div></details>
  <details className="capability"><summary>Map availability</summary>{!isCountry&&release?.pin?.source_times?.tiles&&<p aria-label="Basemap source date">Basemap source date {release.pin.source_times.tiles}</p>}<p>Native detail ends at z14; z15–22 enlarges existing detail.</p><p>{terrainURL&&!isCountry?'Terrain and hillshade require an activated elevation source. Satellite and hybrid remain unavailable without admitted imagery data.':'Terrain, hillshade, satellite and hybrid are unavailable without admitted elevation or imagery data.'}</p><p>Submit search to choose source-backed places. Advanced autocomplete is unavailable.</p>{notices.map(text=><p key={text} aria-label="Data notice">{text}</p>)}</details>
 </>;
}
