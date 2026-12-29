import type {SearchFeature} from '../map/discovery';
import {LABEL} from '../shell/copy';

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
