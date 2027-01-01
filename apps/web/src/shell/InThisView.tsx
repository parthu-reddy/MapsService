import {Button} from '@labouffe/ui';
import type {BusinessPlace} from '../map/business-places';
import type {PlaceInView} from '../map/discovery';
import type {Selection} from '../map/selection';
import {kindWords} from '../search/groups';
import {LABEL} from './copy';

/** What the map shows now, as buttons: the keyboard's way to everything a tap can reach. The places that
 * can be booked come first and say so, then the other places, by name. */
export function InThisView({ready,browse,items,inspect,places,onPlace,ours=[],onOurs}:{ready:boolean;browse:()=>void;items:Selection[];inspect:(feature:Selection)=>void;places:readonly PlaceInView[];onPlace:(place:PlaceInView)=>void;ours?:readonly BusinessPlace[];onOurs?:(place:BusinessPlace)=>void}){
 return <div className="in-this-view">
  <Button variant="secondary" fullWidth disabled={!ready} onClick={browse}>{LABEL.inThisView}</Button>
  {onOurs&&ours.length>0&&<ul aria-label={LABEL.bookHere}>{ours.map(place=><li key={place.id}><button type="button" onClick={()=>onOurs(place)}>{place.name}<small>{LABEL.bookHere}</small></button></li>)}</ul>}
  {places.length>0&&<ul aria-label={LABEL.placesHere}>{places.map(place=><li key={place.id}><button type="button" onClick={()=>onPlace(place)}>{place.label}<small>{kindWords(place.category,place.group)}</small></button></li>)}</ul>}
  <ul aria-label={LABEL.visiblePublicFeatures}>{items.map(f=><li key={f.ref}><button type="button" onClick={()=>inspect(f)} aria-label={'Inspect '+f.ref}>{String(f.properties.name??LABEL.unknownName)}<small>{f.ref}</small></button></li>)}</ul>
 </div>;
}
