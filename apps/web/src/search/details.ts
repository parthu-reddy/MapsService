import {telephone,type PlaceDetails,type SearchFeature} from '../map/discovery';
import {boundsOf} from '../map/uncover';
import {LABEL} from '../shell/copy';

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
/** Where a feature is drawn on the map: its point, or the middle of its shape. */
export function featurePoint(f:SearchFeature):[number,number]|null{
 const box=f.geometry&&boundsOf([f.geometry.coordinates]);
 return box?[(box[0][0]+box[1][0])/2,(box[0][1]+box[1][1])/2]:null;
}
