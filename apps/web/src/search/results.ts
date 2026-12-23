import {telephone,type PlaceDetails,type SearchFeature,type Suggestion} from '../map/discovery';
import {boundsOf} from '../map/uncover';
import {readings,type Reading} from './readings';
import type {Recent} from './recents';
import {COPY,LABEL} from '../shell/copy';

export const NO_MATCHES=COPY.search.none;
export type Choice={type:'recent';recent:Recent}|{type:'coordinate';reading:Reading}|{type:'pin';code:string}|{type:'place';id:string};
export type Option={id:string;group:'Recent'|'Coordinates'|'PIN codes'|'Places';label:string;secondary:string;category:string|null;choice:Choice};
/** An empty field offers what was searched before; text offers its coordinate readings, then the server's suggestions.
 * Coordinates are answered here, so the server's own are dropped. */
export function searchOptions(query:string,recent:readonly Recent[],suggestions:readonly Suggestion[]):Option[]{
 if(!query.trim())return recent.map((entry,i):Option=>({id:'recent:'+i,group:'Recent',label:entry.place?.label??entry.text,secondary:entry.place?.secondary??LABEL.searchAgain,category:null,choice:{type:'recent',recent:entry}}));
 const group=(kind:Suggestion['kind'],name:'PIN codes'|'Places',choice:(s:Suggestion)=>Choice)=>suggestions.filter(s=>s.kind===kind)
  .map((s):Option=>({id:s.kind+':'+s.id,group:name,label:s.label,secondary:s.secondary,category:s.category||null,choice:choice(s)}));
 return [
  ...readings(query).map((reading):Option=>({id:'coordinate:'+reading.order,group:'Coordinates',label:reading.label,secondary:LABEL.coordinate,category:null,choice:{type:'coordinate',reading}})),
  ...group('pin_code','PIN codes',s=>({type:'pin',code:s.id.slice(4)})),
  ...group('place','Places',s=>({type:'place',id:s.id})),
 ];
}
/** What Enter does with typed text: search for it, or first ask which of two coordinates it means. A prefix is the
 * visitor's own answer, so prefixed text goes as typed. */
export function entered(text:string):{query:string}|{ask:Reading[]}{
 const found=/^\s*(lonlat|latlon):/i.test(text)?[]:readings(text);
 return found.length>1?{ask:found}:{query:found[0]?.query??text};
}
export function metres([lon1,lat1]:[number,number],[lon2,lat2]:[number,number]):number{
 const rad=Math.PI/180,half=(d:number)=>Math.sin(d*rad/2)**2;
 return 12742000*Math.asin(Math.min(1,Math.sqrt(half(lat2-lat1)+Math.cos(lat1*rad)*Math.cos(lat2*rad)*half(lon2-lon1))));
}
export function distanceText(m:number):string{
 if(m<995)return Math.max(10,Math.round(m/10)*10)+' m away';
 return (m<99950?(m/1000).toFixed(1):String(Math.round(m/1000)))+' km away';
}
/** The radius of a search of the visible map: to its nearest edge, and no further than the server allows. */
export function nearbyRadius(centre:[number,number],edges:[number,number][],max:number):{radius:number;clamped:boolean}{
 const visible=Math.min(...edges.map(edge=>metres(centre,edge)));
 return {radius:Math.max(1,Math.round(Math.min(visible,max))),clamped:visible>max};
}
/** Where a feature is drawn on the map: its point, or the middle of its shape. */
export function featurePoint(f:SearchFeature):[number,number]|null{
 const box=f.geometry&&boundsOf([f.geometry.coordinates]);
 return box?[(box[0][0]+box[1][0])/2,(box[0][1]+box[1][1])/2]:null;
}
/** What a card calls a place, and the rest of its full label: the source's label starts with the name. */
export function placeHeading({name,label}:Pick<SearchFeature,'name'|'label'>):{title:string;where:string}{
 const full=label.text;
 return name&&full.startsWith(name+', ')?{title:name,where:full.slice(name.length+2)}:{title:full,where:''};
}
export function addressLine(address:SearchFeature['address']):string{
 return ['addr:housenumber','addr:street','addr:city','addr:state'].map(k=>address[k]).filter(Boolean).join(', ')||LABEL.stateUnknown;
}
export type DetailRow={key:keyof PlaceDetails;term:string;lines:string[];href?:string};
const ACCESS:Record<string,string>={yes:LABEL.wheelchairAccessible,no:LABEL.notWheelchairAccessible,limited:LABEL.limitedWheelchairAccess,designated:LABEL.designatedForWheelchairUsers};
const list=(v:string)=>v.split(';').map(part=>part.trim()).filter(Boolean);
/** A link only for an https address without credentials; anything else stays text. */
function site(value:string):{text:string;href?:string}{
 try{const url=new URL(value);if(value.startsWith('https://')&&!url.username&&!url.password)return {text:url.host,href:url.href};}catch{/* not an address */}
 return {text:value};
}
/** The source's extra details as text, in a fixed order. Opening hours are shown as written, not interpreted. */
export function detailRows(details:PlaceDetails={}):DetailRow[]{
 const rows:DetailRow[]=[];
 const add=(key:keyof PlaceDetails,term:string,make:(value:string)=>Omit<DetailRow,'key'|'term'>)=>{const value=details[key];if(value)rows.push({key,term,...make(value)});};
 add('opening_hours',LABEL.openingHours,v=>({lines:list(v)}));
 add('phone',LABEL.phone,v=>({lines:[v],href:telephone(v)}));
 add('website',LABEL.website,v=>{const {text,href}=site(v);return {lines:[text],href};});
 add('wheelchair',LABEL.wheelchairAccess,v=>({lines:[Object.hasOwn(ACCESS,v)?ACCESS[v]:v]}));
 add('cuisine',LABEL.cuisine,v=>({lines:[list(v).map(part=>part.replace(/_/g,' ')).join(', ')]}));
 add('brand',LABEL.brand,v=>({lines:[v]}));
 add('operator',LABEL.operator,v=>({lines:[v]}));
 return rows;
}
