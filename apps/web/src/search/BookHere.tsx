import {CalendarCheck} from 'lucide-react';
import {metres} from '../earth';
import type {BusinessPlace} from '../map/business-places';
import {LABEL} from '../shell/copy';
import {RowMark} from './OptionRow';
import {distanceText} from './results';

/** The found places that can be booked, above the other results and under words that say why they come first. */
export function BookHere({places,from,onOpen}:{places:readonly BusinessPlace[];from:{point:[number,number];said:string}|null;onOpen:(place:BusinessPlace)=>void}){
 if(!places.length)return null;
 return <><h3 className="book-here">{LABEL.bookHere}</h3><ul className="result-list" aria-label={LABEL.bookHere}>{places.map(place=><li key={place.id}><button type="button" onClick={()=>onOpen(place)}>
  <RowMark icon={CalendarCheck}/><span className="search-line"><span>{place.name}</span></span>{from&&<span className="row-away">{distanceText(metres(from.point,place.point))}<span className="visually-hidden"> {from.said}</span></span>}</button></li>)}</ul></>;
}
