import type {Place} from '../places/api';
import {LABEL} from '../shell/copy';

export type SavedRow={id:string;group:string;label:string;secondary:string;mark:null;kind:'home'|'work'|'starred';place?:Place};
type Kept={signedIn:boolean;state:{status:string;places:readonly Place[]};home?:Place;work?:Place};
const letters=(text:string)=>text.normalize('NFC').toLowerCase().trim();
const NAME={home:LABEL.home,work:LABEL.work,starred:LABEL.starred};
/** The account's own places in the search field: Home and Work before anything is typed, or the offer to add them, and by
 * their kind or their own name after. They are compared here and never sent; a chosen one joins no recent search. */
export function savedRows(query:string,places:Kept|undefined):SavedRow[]{
 if(!places)return [];
 const row=(kind:SavedRow['kind'],place:Place):SavedRow=>({id:'saved:'+place.id,group:LABEL.yourPlaces,label:kind==='starred'?place.label:NAME[kind],secondary:kind==='starred'?LABEL.starred:place.label,mark:null,kind,place});
 const text=letters(query);
 if(!text){
  if(places.signedIn&&places.state.status!=='ready')return [];
  const add=(kind:'home'|'work',secondary:string):SavedRow=>({id:'add:'+kind,group:LABEL.yourPlaces,label:NAME[kind],secondary,mark:null,kind});
  return [places.home?row('home',places.home):add('home',LABEL.addYourHome),...(places.work?[row('work',places.work)]:[])];
 }
 return places.state.places.filter(place=>[NAME[place.kind],place.label].some(name=>letters(name).split(/\s+/).some((_,i,words)=>words.slice(i).join(' ').startsWith(text)))).slice(0,3).map(place=>row(place.kind,place));
}
