import {useState} from 'react';
import {Star} from 'lucide-react';
import {Button} from '@labouffe/ui';
import {cutLabel,placeInput,validRef,type PlaceKind} from './api';
import {aboutOf,findSaved,kindName} from './store';
import type {Places} from './usePlaces';
import {LABEL} from '../shell/copy';

export type Target={point:[number,number];name:string;ref?:string};

/** What the last command said, with the ways out of it. `about` narrows it to one card. */
export function PlaceNotice({places,about,label}:{places:Places;about?:string;label:string}){
 const {store,state}=places,mine=(value:{about:string}|null)=>!!value&&(!about||value.about===about);
 const notice=mine(state.notice)?state.notice!.text:'';
 return <>
  <p role="status" aria-label={label}>{state.busy?LABEL.saving:notice}</p>
  {state.ask&&mine(state.ask)&&<div className="level-links" role="group" aria-label={LABEL.replaceSavedPlace}>
   {!notice&&<span>Replace {kindName(state.ask.input.kind)}?</span>}
   <button disabled={state.busy} onClick={()=>void store.confirmReplace()}>{LABEL.replace}</button><button onClick={()=>store.keep()}>{LABEL.keep}</button></div>}
  {state.retry&&(!about||notice!=='')&&<button disabled={state.busy} onClick={()=>void store.again()}>{LABEL.tryAgain}</button>}
  {state.removed&&mine(state.removed)&&<button disabled={state.busy} onClick={()=>void store.undo()}>{LABEL.undo}</button>}
 </>;
}

/** Save on a place card. Signed out it only leads to the sign-in; nothing private is asked for. */
export function SavePlace({places,target,onSignIn}:{places:Places;target:Target;onSignIn:()=>void}){
 const [choosing,setChoosing]=useState(false),[label,setLabel]=useState(()=>cutLabel(target.name));
 const {state,store,signedIn}=places,ref=validRef(target.ref)?target.ref:undefined,about=aboutOf(target.point,ref);
 if(!signedIn)return <div className="save-place"><Button variant="secondary" onClick={onSignIn}><Star size={18} aria-hidden="true"/>{LABEL.save}</Button></div>;
 const saved=findSaved(state.places,target.point,ref),ready=state.status==='ready';
 const save=(kind:PlaceKind)=>{void store.save(placeInput(kind,label,target.point,ref),about);setChoosing(false);};
 return <div className="save-place">
  {saved?<div className="level-links"><span>{saved.kind==='starred'?LABEL.starred:'Saved as '+kindName(saved.kind)}</span><button disabled={state.busy} aria-label={LABEL.removeFromYourPlaces} onClick={()=>void store.remove(saved)}>{LABEL.remove}</button></div>
   :<Button variant="secondary" aria-expanded={choosing} disabled={!ready||state.busy} onClick={()=>setChoosing(!choosing)}><Star size={18} aria-hidden="true"/>{LABEL.save}</Button>}
  {!saved&&choosing&&ready&&<><label>Name<input aria-label={LABEL.savedPlaceName} maxLength={64} value={label} onChange={e=>setLabel(e.target.value)}/></label>
   <div className="level-links"><button disabled={state.busy} onClick={()=>save('home')}>{LABEL.saveAsHome}</button><button disabled={state.busy} onClick={()=>save('work')}>{LABEL.saveAsWork}</button><button disabled={state.busy} onClick={()=>save('starred')}>{LABEL.star}</button></div></>}
  {state.problem&&<p>{state.problem}</p>}
  <PlaceNotice places={places} about={about} label={LABEL.saveStatus}/>
 </div>;
}
