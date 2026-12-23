import {useEffect,useState} from 'react';
import {checkPostalPoint,postalRequest,type PostalPoint} from '../map/postal';
import type {ReleaseClient} from '../map/release';
import {SkeletonRows} from '../map/SkeletonRows';
import {pointMessage} from './pin';

const CHECKING='Checking exact postal boundaries…';

export function PostalAtPoint({point,release,onPIN}:{point:[number,number];release?:ReleaseClient;onPIN?:(code:string)=>void}){
 const [result,setResult]=useState<PostalPoint|null>(null);
 const [message,setMessage]=useState(CHECKING);
 const [retry,setRetry]=useState(0);
 const [lon,lat]=point;
 useEffect(()=>{
  const controller=new AbortController(),started=performance.now(),run=crypto.randomUUID();
  let current=true;
  const timeout=setTimeout(()=>controller.abort(),5000);
  setResult(null);setMessage(CHECKING);
  void (async()=>{
   try{
    const checked=checkPostalPoint(await postalRequest<PostalPoint>('at-point',new URLSearchParams({lon:String(lon),lat:String(lat)}),controller.signal,release));
    if(current&&!controller.signal.aborted){setResult(checked);setMessage(pointMessage(checked));}
   }catch{
    if(current){
     setMessage('Postal boundaries are unavailable for this lookup.');
     console.info(JSON.stringify({operation:'postal_point_lookup',stage:'matches',run_id:run,elapsed_ms:Math.max(0,Math.round(performance.now()-started)),error_kind:controller.signal.aborted?'deadline_exceeded':'response_unavailable'}));
    }
   }finally{clearTimeout(timeout);}
  })();
  return ()=>{current=false;clearTimeout(timeout);controller.abort();};
 },[lon,lat,release,retry]);
 return <section className="postal-at-point" aria-label="Postal boundaries at this point"><h3>Postal boundaries at this point</h3>
  <p role="status" aria-label="Postal boundary lookup status">{message}</p>
  {message===CHECKING&&<SkeletonRows/>}
  {result&&result.matches.length>0&&<ul aria-label="Postal boundary candidates">{result.matches.map(match=><li key={match.postal_code}>
   <span>PIN {match.postal_code}{match.on_boundary&&' · on the boundary'}</span>
   {onPIN&&<button aria-label={'Show boundary of PIN '+match.postal_code} onClick={()=>onPIN(match.postal_code)}>Show boundary</button>}
  </li>)}</ul>}
  {message.startsWith('Postal boundaries are unavailable')&&<button onClick={()=>setRetry(n=>n+1)}>Retry postal boundary lookup</button>}
 </section>;
}
