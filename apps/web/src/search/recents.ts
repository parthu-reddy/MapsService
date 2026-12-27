import {publicPlaceID} from '../map/model';
import {readings} from './readings';
export type Recent={text:string;place?:{id:string;label:string;secondary:string;kind?:{category:string;group:string}}};
const STORED='maps.recent-searches.v1',LIMIT=20;
const collapse=(s:string)=>s.trim().replace(/\s+/g,' ');
// Without the second test a label cut inside a surrogate pair would leave half a character.
const cut=(s:string)=>s.slice(0,200).replace(/[\ud800-\udbff]$/,'');
/** The entry as it may be kept, or null. A coordinate can be someone's home, so none is ever kept. */
function kept(entry:unknown):Recent|null{
 const {text,place}=(entry??{}) as {text?:unknown;place?:unknown};
 if(typeof text!=='string')return null;
 const words=collapse(text);
 if(!words||new TextEncoder().encode(words).length>128||/^(lonlat|latlon):/i.test(words)||readings(words).length)return null;
 if(place===undefined)return {text:words};
 const {id,label,secondary,kind}=(place??{}) as {id?:unknown;label?:unknown;secondary?:unknown;kind?:unknown},{category,group}=(kind??{}) as {category?:unknown;group?:unknown};
 if(!publicPlaceID(id)||typeof label!=='string'||typeof secondary!=='string')return null;
 return {text:words,place:{id,label:cut(label),secondary:cut(secondary),...(typeof category==='string'&&typeof group==='string'?{kind:{category:cut(category),group:cut(group)}}:{})}};
}
const same=(a:Recent,b:Recent)=>a.text.toLowerCase()===b.text.toLowerCase()||!!a.place&&a.place.id===b.place?.id;

/** Recent searches, newest first. They stay on this device: never sent to the server, and no code in this file may call fetch. */
export function recents():Recent[]{
 const list:Recent[]=[];
 try{
  const stored:unknown=JSON.parse(localStorage.getItem(STORED)??'[]');
  if(!Array.isArray(stored))return list;
  for(const item of stored){
   const entry=kept(item);
   if(entry&&!list.some(r=>same(r,entry))&&list.push(entry)===LIMIT)break;
  }
 }catch{/* broken or disabled storage: no recent searches */}
 return list;
}
export function remember(entry:Recent):Recent[]{
 const next=kept(entry),before=recents();
 if(!next)return before;
 const list=[next,...before.filter(r=>!same(r,next))].slice(0,LIMIT);
 try{localStorage.setItem(STORED,JSON.stringify(list));}catch{/* storage disabled or full: nothing is kept */}
 return list;
}
export function forget():Recent[]{try{localStorage.removeItem(STORED);}catch{/* storage disabled: nothing was kept */}return [];}
