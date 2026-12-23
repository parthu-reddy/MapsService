import {useRef,type ComponentProps,type RefObject} from 'react';
import {Button} from '@labouffe/ui';
import type {Map as MapGL} from 'maplibre-gl';
import {CanonicalFeature} from '../map/CanonicalFeature';
import type {EndpointChoice} from '../map/discovery';
import {useHighlight} from '../map/highlight';
import type {ReleaseClient} from '../map/release';
import type {Selection} from '../map/selection';
import {useUncover} from '../map/uncover';
import {ShareView} from './ShareView';
import {LABEL} from './copy';

/** The selected map feature: what it is, what can be done with it, and then where the details came from. It also marks the
 * feature on the map, and so stays mounted while another level is shown. */
export function PlaceCard({map,styled,selection,shown,release,releaseURL,isCountry,onDirections,sharing}:{map:MapGL|null;styled:RefObject<MapGL|null>;selection:Selection|null;shown:boolean;
 release?:ReleaseClient;releaseURL:string;isCountry:boolean;onDirections:(choice:EndpointChoice)=>void;sharing:ComponentProps<typeof ShareView>}){
 useHighlight(map,styled,selection);useUncover(map,selection,shown);
 // Only the card on screen offers a link, so that the level under it never holds a second one.
 const share=shown&&<ShareView {...sharing}/>;
 const choice=useRef(0),publicOnly=!!release&&!releaseURL,national=!!release&&!!releaseURL;
 const note=<p className="inspector-note">Details describe the selected display feature. Missing attributes stay unknown. Features outside loaded tiles may be unavailable; tile selection does not establish a deletion.</p>;
 if(!selection)return <section aria-label={LABEL.featureInspector}><h3>{LABEL.discoverThisPlace}</h3>{note}{share}</section>;
 const name=String(selection.properties.name??LABEL.unknownName),at=selection.at;
 // No search release stands behind a map feature, and the route panel's line for the stop has to say so.
 const directions=(destination:boolean)=>at&&onDirections({endpoint:{label:name,id:selection.ref,release:'none · map tile release '+selection.release,point:at},destination,sequence:++choice.current});
 return <section aria-label={LABEL.featureInspector} className="place-card">
  <h3>{name}</h3>
  <dl><dt>{LABEL.class}</dt><dd>{String(selection.properties.class??LABEL.unknown)}</dd><dt>{LABEL.address}</dt><dd>{String(selection.properties.address??LABEL.unknown)}</dd></dl>
  {at&&<div className="place-actions"><Button variant="secondary" onClick={()=>directions(true)}>{LABEL.directionsToHere}</Button><Button variant="secondary" onClick={()=>directions(false)}>{LABEL.directionsFromHere}</Button></div>}
  {share}
  <details key={selection.ref}><summary>{LABEL.aboutThisData}</summary>
   <dl><dt>{LABEL.reference}</dt><dd>{selection.ref}</dd><dt>{LABEL.source}</dt><dd>{isCountry||national?LABEL.openstreetmapIndiaBasemapExtract:release?.pin?.synthetic===false?LABEL.openstreetmapRegionalDevelopmentSource:LABEL.openstreetmapShapedSyntheticFixture}</dd><dt>{LABEL.type}</dt><dd>{String(selection.properties.osm_type)}</dd><dt>{LABEL.layer}</dt><dd>{selection.layer}</dd><dt>{LABEL.release}</dt><dd>{selection.release}</dd></dl>
   {isCountry&&<p>Canonical source detail is not yet indexed for the India basemap. Display attributes above come from its separate archive.</p>}
   {note}
  </details>
  {publicOnly&&!isCountry&&<CanonicalFeature release={release} id={selection.ref}/>}
 </section>;
}
