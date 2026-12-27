import type {SearchFeature} from '../map/discovery';
import {LABEL} from '../shell/copy';

export function metres([lon1,lat1]:[number,number],[lon2,lat2]:[number,number]):number{
 const rad=Math.PI/180,half=(d:number)=>Math.sin(d*rad/2)**2;
 return 12742000*Math.asin(Math.min(1,Math.sqrt(half(lat2-lat1)+Math.cos(lat1*rad)*Math.cos(lat2*rad)*half(lon2-lon1))));
}
/** A distance without a false precision: tens of metres, then tenths of a kilometre, then whole ones. */
export function distanceText(m:number):string{
 if(m<995)return Math.max(10,Math.round(m/10)*10)+' m';
 return (m<99950?(m/1000).toFixed(1):String(Math.round(m/1000)))+' km';
}
/** What a card calls a place, and the rest of its full label: the source's label starts with the name. */
export function placeHeading({name,label}:Pick<SearchFeature,'name'|'label'>):{title:string;where:string}{
 const full=label.text;
 return name&&full.startsWith(name+', ')?{title:name,where:full.slice(name.length+2)}:{title:full,where:''};
}
export function addressLine(address:SearchFeature['address']):string{
 return ['addr:housenumber','addr:street','addr:city','addr:state'].map(k=>address[k]).filter(Boolean).join(', ')||LABEL.stateUnknown;
}
