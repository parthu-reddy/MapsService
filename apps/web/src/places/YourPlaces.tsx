import {useState} from 'react';
import {forget} from '../search/recents';
import type {Place} from './api';
import {PlaceNotice} from './SavePlace';
import {kindName} from './store';
import type {Places} from './usePlaces';
import {LABEL} from '../shell/copy';

type Actions={onOpen:(place:Place)=>void;onDirections:(place:Place)=>void};

function Row({places,place,onOpen,onDirections}:{places:Places;place:Place}&Actions){
 const [name,setName]=useState<string|null>(null),{store,state}=places;
 if(name!==null)return <li><form onSubmit={e=>{e.preventDefault();if(!name.trim())return;void store.rename(place,name);setName(null);}}>
  <label>New name<input aria-label={'New name for '+place.label} maxLength={64} value={name} autoFocus onChange={e=>setName(e.target.value)}/></label>
  <div className="level-links"><button disabled={state.busy||!name.trim()}>{LABEL.saveName}</button><button type="button" onClick={()=>setName(null)}>{LABEL.cancel}</button></div>
 </form></li>;
 return <li>
  <button className="place-open" onClick={()=>onOpen(place)}>{place.kind!=='starred'&&<small>{kindName(place.kind)}</small>}<span>{place.label}</span></button>
  <div className="level-links">
   <button aria-label={'Directions to '+place.label} onClick={()=>onDirections(place)}>{LABEL.directions}</button>
   <button aria-label={'Rename '+place.label} disabled={state.busy} onClick={()=>setName(place.label)}>{LABEL.rename}</button>
   <button aria-label={'Remove '+place.label} disabled={state.busy} onClick={()=>void store.remove(place)}>{LABEL.remove}</button>
  </div>
 </li>;
}

/** The account level's own list. Only a signed-in account has it. */
export function YourPlaces({places,onSet,...actions}:{places:Places;onSet:()=>void}&Actions){
 const {state,signedIn,home,work,starred}=places;
 if(!signedIn)return null;
 const ready=state.status==='ready';
 return <section className="your-places" aria-label={LABEL.yourPlaces}>
  <h2>{LABEL.yourPlaces}</h2>
  {state.status==='loading'&&<p>{LABEL.loadingYourPlaces}</p>}
  {state.problem&&<p>{state.problem}</p>}
  {ready&&<ul>
   {([['home',home],['work',work]] as const).map(([kind,place])=>place?<Row key={place.id} places={places} place={place} {...actions}/>:<li key={kind}><button onClick={onSet}>Set {kindName(kind)}</button></li>)}
   {starred.map(place=><Row key={place.id} places={places} place={place} {...actions}/>)}
  </ul>}
  {ready&&!state.places.length&&<p>{LABEL.saveAPlaceAnd}</p>}
  <PlaceNotice places={places} label={LABEL.savedPlacesStatus}/>
 </section>;
}

export function Settings({openStyle}:{openStyle:()=>void}){
 const [message,setMessage]=useState('');
 return <section className="account-settings" aria-label={LABEL.settings}>
  <h2>{LABEL.settings}</h2>
  <div className="level-links"><button onClick={openStyle}>{LABEL.mapStyle}</button><button onClick={()=>{forget();setMessage(LABEL.recentSearchesCleared);}}>{LABEL.clearRecentSearches}</button></div>
  <p role="status" aria-label={LABEL.settingsStatus}>{message}</p>
 </section>;
}
