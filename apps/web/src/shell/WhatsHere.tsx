import {useEffect,useRef,useState,type ReactNode} from 'react';
import {checkSearchPage,discoveryRequest,type PlaceRequest,type SearchPage} from '../map/discovery';
import type {Pin} from '../map/gestures';
import {RequestEpoch} from '../map/model';
import {PostalAtPoint} from '../search/PostalAtPoint';
import type {Target} from '../places/SavePlace';
import {PrivateBoundaryLookup} from '../map/PrivateBoundaryLookup';
import type {ReleaseClient} from '../map/release';
import {AddressList,SearchProvenance} from '../map/SearchResult';
import {SkeletonRows} from '../map/SkeletonRows';

type Props={save?:(target:Target)=>ReactNode;pin:Pin;release?:ReleaseClient;countrySearch:boolean;addressAvailable:boolean;postalAvailable:boolean;privateAreas:boolean;
 onDirections:(destination:boolean)=>void;onPIN?:(code:string)=>void;onPlace:(place:PlaceRequest)=>void};

/** Everything about one dropped pin. The address and the PIN are asked for at once and answer on their own, so one that
 * fails never hides the other. Give it a key per pin: a newer pin then cancels what the older one asked for. */
export function WhatsHere({pin,release,countrySearch,addressAvailable,postalAvailable,privateAreas,onDirections,onPIN,onPlace,save}:Props){
 return <section className="whats-here" aria-label="What's here">
  <Coordinates point={pin.point}/>
  <div className="level-links"><button onClick={()=>onDirections(true)}>Directions to here</button><button onClick={()=>onDirections(false)}>Directions from here</button></div>
  {save?.({point:pin.point,name:'Dropped pin'})}
  {addressAvailable?<Address point={pin.point} release={release} countrySearch={countrySearch} onPlace={onPlace}/>:<section aria-label="Address"><h3>Address or nearest place</h3><p>Place search is not available yet.</p></section>}
  <section aria-label="PIN code">{postalAvailable?<PostalAtPoint point={pin.point} release={release} onPIN={onPIN}/>:<><h3>PIN code</h3><p>Postal boundaries are not available here.</p></>}</section>
  {privateAreas&&<PrivateBoundaryLookup point={pin.point} sequence={pin.sequence}/>}
 </section>;
}

function Coordinates({point:[lon,lat]}:{point:[number,number]}){
 const [message,setMessage]=useState('');
 async function copy(order:string,value:string){
  try{await navigator.clipboard.writeText(value);setMessage('Copied '+order+'.');}
  catch{setMessage('Could not copy. Select the coordinates and copy them by hand.');}
 }
 return <section aria-label="Coordinates"><dl>{[['longitude, latitude',lon+', '+lat],['latitude, longitude',lat+', '+lon]].map(([order,value])=>
  <div key={order} className="coordinate-row"><dt>{order[0].toUpperCase()+order.slice(1)}</dt><dd><span>{value}</span><button aria-label={'Copy '+order} onClick={()=>void copy(order,value)}>Copy</button></dd></div>)}</dl>
  <p role="status" aria-label="Copy status">{message}</p>
 </section>;
}

function Address({point:[lon,lat],release,countrySearch,onPlace}:{point:[number,number];release?:ReleaseClient;countrySearch:boolean;onPlace:Props['onPlace']}){
 const [found,setFound]=useState<{page?:SearchPage;error?:string}>({}),[retry,setRetry]=useState(0),epoch=useRef(new RequestEpoch());
 useEffect(()=>{
  const token=epoch.current.next(),abort=new AbortController(),timer=setTimeout(()=>abort.abort(),8000),started=performance.now(),run=crypto.randomUUID();
  setFound({});
  void (async()=>{
   try{
    const page=checkSearchPage(await discoveryRequest<SearchPage>('reverse',new URLSearchParams({lon:String(lon),lat:String(lat),lang:'en'}),abort.signal,release));
    if(epoch.current.current(token))setFound({page});
   }catch(error){
    if(!epoch.current.current(token))return;
    setFound({error:abort.signal.aborted?'Search timed out. Try again.':error instanceof Error?error.message:'Search is unavailable. Try again.'});
    console.info(JSON.stringify({operation:'whats_here_address',stage:'reverse',run_id:run,elapsed_ms:Math.max(0,Math.round(performance.now()-started)),error_kind:abort.signal.aborted?'deadline_exceeded':'response_unavailable'}));
   }finally{clearTimeout(timer);}
  })();
  return ()=>{epoch.current.next();clearTimeout(timer);abort.abort();};
 },[lon,lat,release,retry]);
 const {page,error}=found,nearest=page?.features[0],others=page?.features.slice(1)??[];
 const show=(id:string)=>page&&onPlace({id,release:page.release.release_id,index:page.release.index_release});
 return <section aria-label="Address"><h3>Address or nearest place</h3>
  <p role="status" aria-label="Address lookup status">{error??(!page?'Looking up the address…':nearest?'Nearest source places. Similar names may refer to different places.':'No source-backed matches in this candidate. This is not an exhaustive inventory.')}</p>
  {!page&&!error&&<SkeletonRows/>}
  {error&&<button onClick={()=>setRetry(n=>n+1)}>Retry address lookup</button>}
  {nearest&&<><h4>{nearest.label.text}</h4><p>{nearest.id} · {nearest.geometry_status}</p><AddressList address={nearest.address}/><button onClick={()=>show(nearest.id)} aria-label={'Select '+nearest.id}>Select</button></>}
  {others.length>0&&<ul aria-label="Other places near this point">{others.map(f=><li key={f.id}><span>{f.label.text}<small>{f.id} · {f.address['addr:state']??'State unknown'}</small></span><button onClick={()=>show(f.id)} aria-label={'Select '+f.id}>Select</button></li>)}</ul>}
  {page&&<SearchProvenance page={page} release={release} countrySearch={countrySearch}/>}
 </section>;
}
