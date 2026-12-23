import {useEffect,useState} from 'react';
import {checkPostalPoint,postalMessages,postalRequest,type PostalPoint} from './postal';
import type {ReleaseClient} from './release';
import {SkeletonRows} from './SkeletonRows';

function resultMessage(result:PostalPoint){
 if(result.state==='INCOMPLETE_DATASET')return 'Postal coverage is incomplete. Additional boundaries may exist.';
 if(result.state==='OUT_OF_COVERAGE')return postalMessages.OUT_OF_COVERAGE;
 if(result.ambiguous)return 'This point matches multiple postal boundaries. No unique address is inferred.';
 if(result.matches.length===0)return 'No postal boundary matches this point in the complete release.';
 return 'One postal boundary matches this point. This does not establish an address.';
}

const CHECKING='Checking exact postal boundaries…';

export function PostalPointLookup({point,release,onPIN}:{point:[number,number];release?:ReleaseClient;onPIN?:(code:string)=>void}){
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
    if(current&&!controller.signal.aborted){setResult(checked);setMessage(resultMessage(checked));}
   }catch{
    if(current){
     setMessage('Postal boundaries are unavailable for this lookup.');
     console.info(JSON.stringify({operation:'postal_point_lookup',stage:'matches',run_id:run,elapsed_ms:Math.max(0,Math.round(performance.now()-started)),error_kind:controller.signal.aborted?'deadline_exceeded':'response_unavailable'}));
    }
   }finally{clearTimeout(timeout);}
  })();
  return ()=>{current=false;clearTimeout(timeout);controller.abort();};
 },[lon,lat,release,retry]);
 return <section aria-label="Postal boundaries at this point"><h3>Postal boundaries at this point</h3>
  <p role="status" aria-label="Postal boundary lookup status">{message}</p>
  {message===CHECKING&&<SkeletonRows/>}
  {result&&result.matches.length>0&&<ul aria-label="Postal boundary candidates">{result.matches.map(match=><li key={match.postal_code}>
   {onPIN?<button onClick={()=>onPIN(match.postal_code)}>Explore PIN {match.postal_code}</button>:<>PIN {match.postal_code}</>}
   {match.on_boundary&&<span> · on the boundary</span>}
  </li>)}</ul>}
  {message.startsWith('Postal boundaries are unavailable')&&<button onClick={()=>setRetry(n=>n+1)}>Retry postal boundary lookup</button>}
 </section>;
}
