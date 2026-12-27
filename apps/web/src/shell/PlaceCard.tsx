import {useRef,type ComponentProps,type RefObject} from 'react';
import type {Map as MapGL} from 'maplibre-gl';
import {CanonicalFeature} from '../map/CanonicalFeature';
import type {EndpointChoice} from '../map/discovery';
import {useHighlight} from '../map/highlight';
import type {ReleaseClient} from '../map/release';
import type {Selection} from '../map/selection';
import {useUncover} from '../map/uncover';
import {featureName} from './feature-name';
import {PlaceFace,type Origin} from './PlaceFace';
import {ShareView} from './ShareView';
import {COPY,LABEL} from './copy';

/** What a feature of the map itself is, in plain words, or nothing where its class is only the map's own. */
const LAYERS:Record<string,string>={roads:LABEL.road,buildings:LABEL.building,water:LABEL.water,pois:LABEL.aPlace};
/** The selected map feature. It also marks the feature on the map, and so stays mounted while another level is shown. */
export function PlaceCard({map,styled,selection,shown,from,release,releaseURL,isCountry,onDirections,sharing}:{map:MapGL|null;styled:RefObject<MapGL|null>;selection:Selection|null;shown:boolean;from:Origin;
 release?:ReleaseClient;releaseURL:string;isCountry:boolean;onDirections:(choice:EndpointChoice)=>void;sharing:ComponentProps<typeof ShareView>}){
 useHighlight(map,styled,selection);useUncover(map,selection,shown);
 // Only the card on screen offers a link, so that the level under it never holds a second one.
 const share=shown&&<ShareView {...sharing}/>;
 const choice=useRef(0),publicOnly=!!release&&!releaseURL,national=!!release&&!!releaseURL;
 if(!selection)return <section aria-label={LABEL.featureInspector}><p>{COPY.map.select}</p>{share}</section>;
 const name=featureName(selection),at=selection.at,{address}=selection.properties;
 return <section aria-label={LABEL.featureInspector} className="place-card">
  <PlaceFace kind={LAYERS[selection.layer]??''} point={at} from={from} address={address?String(address):''} source={COPY.places.fromTheMap} actions={share}
   // No search release stands behind a map feature, and the route panel's line for the stop has to say so.
   onDirections={at?()=>onDirections({endpoint:{label:name,id:selection.ref,release:'none · map tile release '+selection.release,point:at},destination:true,sequence:++choice.current}):undefined}/>
  <details key={selection.ref}><summary>{LABEL.aboutThisData}</summary>
   <dl><dt>{LABEL.class}</dt><dd>{String(selection.properties.class??LABEL.unknown)}</dd><dt>{LABEL.reference}</dt><dd>{selection.ref}</dd><dt>{LABEL.source}</dt><dd>{isCountry||national?LABEL.openstreetmapIndiaBasemapExtract:release?.pin?.synthetic===false?LABEL.openstreetmapRegionalDevelopmentSource:LABEL.openstreetmapShapedSyntheticFixture}</dd><dt>{LABEL.type}</dt><dd>{String(selection.properties.osm_type)}</dd><dt>{LABEL.layer}</dt><dd>{selection.layer}</dd><dt>{LABEL.release}</dt><dd>{selection.release}</dd></dl>
   {isCountry&&<p>Canonical source detail is not yet indexed for the India basemap. Display attributes above come from its separate archive.</p>}
   <p className="inspector-note">Details describe the selected display feature. Missing attributes stay unknown. Features outside loaded tiles may be unavailable; tile selection does not establish a deletion.</p>
  </details>
  {publicOnly&&!isCountry&&<CanonicalFeature release={release} id={selection.ref}/>}
 </section>;
}
