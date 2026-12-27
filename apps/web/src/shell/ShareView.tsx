import {useState} from 'react';
import {Share2} from 'lucide-react';
import {Button} from '@labouffe/ui';
import {shareReason} from '../map/camera';
import type {useCamera} from '../map/useCamera';
import {LABEL} from './copy';

/** A link to the public view, shown and also copied where the browser allows. While it is paused it says why. */
export function ShareView({camera,ready,locating,sensitiveLocation}:{camera:ReturnType<typeof useCamera>;ready:boolean;locating:boolean;sensitiveLocation:boolean}){
 const {share,privateFocus}=camera,[copied,setCopied]=useState('');
 const reason=shareReason({privateFocus,sensitiveLocation,locating});
 async function create(){const link=camera.createLink();if(!link)return;setCopied('');try{await navigator.clipboard.writeText(link);setCopied(link);}catch{/* the field below holds the link */}}
 return <div className="share-view">
  <Button variant="secondary" disabled={!ready||!!reason} aria-describedby={reason?'share-paused':undefined} onClick={()=>void create()}><Share2 size={18} aria-hidden="true"/>{LABEL.share}</Button>
  {reason&&<small id="share-paused">{reason}</small>}
  {share&&<label>Public view link<input aria-label={LABEL.publicViewLink} readOnly value={share} onFocus={e=>e.target.select()}/></label>}
  <p role="status" aria-label={LABEL.shareStatus}>{share&&copied===share?LABEL.linkCopied:''}</p>
 </div>;
}
