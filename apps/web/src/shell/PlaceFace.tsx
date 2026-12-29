import {useState,type ReactNode} from 'react';
import {CornerUpRight,Copy} from 'lucide-react';
import {IconButton} from '@labouffe/ui';
import {metres} from '../earth';
import {distanceText} from '../search/results';
import {COPY,LABEL} from './copy';

/** Where a distance is counted from, and how that is said. */
export type Origin={point:[number,number];said:string;mine:boolean}|null;
/** How far a place is from the visitor. Without their position nothing is said: the middle of the map, which the rows of a
 * search count from, has moved to the place by the time its card is read. */
export function awayText(from:Origin,point:[number,number]|null|undefined):string{
 return from?.mine&&point?distanceText(metres(from.point,point))+' '+from.said:'';
}
/** The face of every card, whatever was opened: what it is and how far, the way there as the one filled button, what else
 * can be done, the address, and one line on who says so. The name is the sheet's own heading. */
export function PlaceFace({kind,point,from,address,source,onDirections,actions,note}:{kind:string;point:[number,number]|null|undefined;from:Origin;address:string;source?:string;onDirections?:()=>void;actions?:ReactNode;note?:string}){
 const [copied,setCopied]=useState({text:'',message:''}),about=[kind,awayText(from,point)].filter(Boolean).join(' · ');
 async function copy(){
  try{await navigator.clipboard.writeText(address);setCopied({text:address,message:COPY.search.addressCopied});}
  catch{setCopied({text:address,message:COPY.search.copyByHand});}
 }
 return <div className="place-face">
  {about&&<p className="place-about">{about}</p>}
  {note&&<p>{note}</p>}
  <div className="place-actions">{onDirections&&<button type="button" className="filled" aria-label={LABEL.directionsToHere} onClick={onDirections}><CornerUpRight size={19} aria-hidden="true"/>{LABEL.directions}</button>}{actions}</div>
  {address&&<p className="place-address"><span>{address}</span><IconButton surface="none" label={LABEL.copyAddress} onClick={()=>void copy()}><Copy size={18}/></IconButton></p>}
  <p role="status" aria-label={LABEL.copyStatus}>{copied.text===address?copied.message:''}</p>
  {source&&<p className="place-source">{source}</p>}
 </div>;
}
