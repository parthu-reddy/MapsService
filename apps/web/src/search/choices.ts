import type {BusinessPlace} from '../map/business-places';
import type {Suggestion} from '../map/discovery';
import {linkedTo} from '../map/business-places';
import {readings,type Reading} from './readings';
import type {Recent} from './recents';
import {metres} from '../earth';
import {COPY,LABEL} from '../shell/copy';

export const NO_MATCHES=COPY.search.none;
export type Choice={type:'recent';recent:Recent}|{type:'coordinate';reading:Reading}|{type:'pin';code:string}|{type:'ours';id:string}|{type:'place';id:string;kind?:{category:string;group:string}};
/** `mark` is the group whose icon the row carries, for a place; `metres` is how far it is from where the visitor looks. */
export type Option={id:string;group:string;label:string;secondary:string;mark:string|null;metres?:number;choice:Choice};
/** An empty field offers what was searched before; text offers its coordinate readings, then the server's suggestions.
 * Coordinates are answered here, so the server's own are dropped. Where no name is spelled as typed, the list says so.
 * `ours` can be booked and stand first under words that say why; the same business is then not offered a second time. */
export function searchOptions(query:string,recent:readonly Recent[],suggestions:readonly Suggestion[],from?:[number,number]|null,ours:readonly BusinessPlace[]=[]):Option[]{
 if(!query.trim())return recent.map((entry,i):Option=>({id:'recent:'+i,group:LABEL.recent,label:entry.place?.label??entry.text,secondary:entry.place?.secondary??LABEL.searchAgain,mark:null,choice:{type:'recent',recent:entry}}));
 const linked=linkedTo(ours);
 const group=(kind:Suggestion['kind'],name:string,choice:(s:Suggestion)=>Choice)=>suggestions.filter(s=>s.kind===kind&&!linked.has(s.id))
  .map((s):Option=>({id:s.kind+':'+s.id,group:name,label:s.label,secondary:s.secondary,mark:kind==='place'?s.group:null,...(kind==='place'&&from?{metres:metres(from,s.point)}:{}),choice:choice(s)}));
 const places=suggestions.filter(s=>s.kind==='place'&&!linked.has(s.id)),near=places.length>0&&places.every(s=>s.match==='near');
 return [
  ...ours.map((place):Option=>({id:'ours:'+place.id,group:LABEL.bookHere,label:place.name,secondary:'',mark:null,...(from?{metres:metres(from,place.point)}:{}),choice:{type:'ours',id:place.id}})),
  ...readings(query).map((reading):Option=>({id:'coordinate:'+reading.order,group:LABEL.coordinates,label:reading.label,secondary:LABEL.coordinate,mark:null,choice:{type:'coordinate',reading}})),
  ...group('pin_code',LABEL.pinCodes,s=>({type:'pin',code:s.id.slice(4)})),
  ...group('place',near?LABEL.nearNames:LABEL.places,s=>({type:'place',id:s.id,kind:{category:s.category,group:s.group}})),
 ];
}
const letters=(text:string)=>text.normalize('NFC').toLowerCase().replace(/[^\p{L}\p{M}\p{N}]+/gu,'');
/** The one place Enter opens at once: the first offered, when it is called exactly what was typed and no other is. */
export function meant(query:string,options:readonly Option[]):Option|null{
 const typed=letters(query),called=options.filter(o=>(o.choice.type==='place'||o.choice.type==='ours')&&letters(o.label)===typed);
 return typed&&called.length===1&&called[0]===options[0]?called[0]:null;
}
/** What Enter does with typed text: search for it, or first ask which of two coordinates it means. A prefix is the
 * visitor's own answer, so prefixed text goes as typed. */
export function entered(text:string):{query:string}|{ask:Reading[]}{
 const found=/^\s*(lonlat|latlon):/i.test(text)?[]:readings(text);
 return found.length>1?{ask:found}:{query:found[0]?.query??text};
}
