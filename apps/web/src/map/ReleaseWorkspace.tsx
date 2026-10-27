import {useEffect,useState} from 'react';
import {ReleaseClient} from './release';
import {Workspace} from './Workspace';

/** One client owns the lifetime of this whole public workspace, including style retries. */
export function ReleaseWorkspace({base}:{base:string}){
 const [client]=useState(()=>new ReleaseClient(new URL(base,location.href).href));
 const [connected,setConnected]=useState(false),[attempt,setAttempt]=useState(0),[message,setMessage]=useState('Checking map availability…');
 useEffect(()=>{
  const abort=new AbortController();
  client.onRecovery=()=>setMessage('The map service recovered. Map, search and directions share this map version.');
  client.onFailure=code=>setMessage(code==='RELEASE_RELOAD_REQUIRED'?'This map version is no longer available. Reload the current map to continue.':'A map service request failed. You can retry or reload the current map.');
  void client.connect(abort.signal).then(()=>{if(!abort.signal.aborted){setConnected(true);setMessage('Map, search and directions share this map version.');}}).catch(()=>{if(!abort.signal.aborted)setMessage('A map service request failed. You can retry or reload the current map.');});
  return()=>{abort.abort();client.onFailure=undefined;client.onRecovery=undefined;};
 },[client,attempt]);
 return <><div className="map-notice release-notice"><p role="status" aria-label="Map version status">{message}</p>{!connected&&<button onClick={()=>setAttempt(n=>n+1)}>Retry map connection</button>}<button onClick={()=>location.reload()}>Reload current map</button></div>{connected&&<Workspace releaseURL="" release={client}/>}</>;
}
