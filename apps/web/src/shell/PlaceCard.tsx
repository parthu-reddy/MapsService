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

/** The selected map feature: what it is, what can be done with it, and then where the details came from. It also marks the
 * feature on the map, and so stays mounted while another level is shown. */
export function PlaceCard({map,styled,selection,shown,release,releaseURL,isCountry,onDirections,sharing}:{map:MapGL|null;styled:RefObject<MapGL|null>;selection:Selection|null;shown:boolean;
 release?:ReleaseClient;releaseURL:string;isCountry:boolean;onDirections:(choice:EndpointChoice)=>void;sharing:ComponentProps<typeof ShareView>}){
 useHighlight(map,styled,selection);useUncover(map,selection,shown);
 // Only the card on screen offers a link, so that the level under it never holds a second one.
 const share=shown&&<ShareView {...sharing}/>;
 const choice=useRef(0),publicOnly=!!release&&!releaseURL,national=!!release&&!!releaseURL;
 const note=<p className="inspector-note">Details describe the selected display feature. Missing attributes stay unknown. Features outside loaded tiles may be unavailable; tile selection does not establish a deletion.</p>;
 if(!selection)return <section aria-label="Feature inspector"><h3>Discover this place</h3>{note}{share}</section>;
 const name=String(selection.properties.name??'Unknown name'),at=selection.at;
 // No search release stands behind a map feature, and the route panel's line for the stop has to say so.
 const directions=(destination:boolean)=>at&&onDirections({endpoint:{label:name,id:selection.ref,release:'none · map tile release '+selection.release,point:at},destination,sequence:++choice.current});
 return <section aria-label="Feature inspector" className="place-card">
  <h3>{name}</h3>
  <dl><dt>Class</dt><dd>{String(selection.properties.class??'Unknown')}</dd><dt>Address</dt><dd>{String(selection.properties.address??'Unknown')}</dd></dl>
  {at&&<div className="place-actions"><Button variant="secondary" onClick={()=>directions(true)}>Directions to here</Button><Button variant="secondary" onClick={()=>directions(false)}>Directions from here</Button></div>}
  {share}
  <details key={selection.ref}><summary>About this data</summary>
   <dl><dt>Reference</dt><dd>{selection.ref}</dd><dt>Source</dt><dd>{isCountry||national?'OpenStreetMap · India basemap extract':release?.pin?.synthetic===false?'OpenStreetMap · regional development source':'OpenStreetMap-shaped synthetic fixture'}</dd><dt>Type</dt><dd>{String(selection.properties.osm_type)}</dd><dt>Layer</dt><dd>{selection.layer}</dd><dt>Release</dt><dd>{selection.release}</dd></dl>
   {isCountry&&<p>Canonical source detail is not yet indexed for the India basemap. Display attributes above come from its separate archive.</p>}
   {note}
  </details>
  {publicOnly&&!isCountry&&<CanonicalFeature release={release} id={selection.ref}/>}
 </section>;
}
