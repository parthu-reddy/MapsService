import {useEffect,useState} from 'react';
import {Shell} from '../shell/LazyShell';
import {releaseStartup,type Startup} from './startup';
import {countryOption} from './country';
import {COPY} from '../shell/copy';

/** One startup document and its pinned client own the lifetime of this whole public workspace, including style
 * retries. `initial` is the document the caller already read; a connection retry reads it again. */
export function ReleaseWorkspace({base,initial,terrainURL}:{base:string;initial?:Startup;terrainURL?:string}){
 const [found,setFound]=useState<Startup|undefined>(initial);
 const [connected,setConnected]=useState(false),[attempt,setAttempt]=useState(0),[message,setMessage]=useState(COPY.map.checking),[failed,setFailed]=useState(false);
 const [countryURL,setCountryURL]=useState<string>();
 useEffect(()=>{
  const abort=new AbortController();let client:Startup['client']|undefined;
  void(async()=>{
   const doc=attempt===0&&initial?initial:await releaseStartup(base,abort.signal);
   if(!doc)throw Error('startup_unavailable');
   if(abort.signal.aborted)return;
   client=doc.client;let hasCountry=false,hasRouting=false,hasSearch=false;
   client.onRecovery=()=>{setFailed(false);setMessage(hasSearch?'India development place search recovered. PIN boundary availability follows the selected source; nearby POIs remain regional.':hasRouting?'India routing recovered. Search and postal data remain Bengaluru-only.':hasCountry?'Regional services recovered. India basemap uses its separate pinned archive.':'The map service recovered. Map, search and directions share this map version.');};
   client.onFailure=code=>{setFailed(true);setMessage(code==='RELEASE_RELOAD_REQUIRED'?'This map version is no longer available. Reload the current map to continue.':'A map service request failed. You can retry or reload the current map.');};
   const country=client.pin!.synthetic?undefined:await countryOption(new URL(base,location.href).href,abort.signal);
   if(abort.signal.aborted)return;
   hasCountry=!!country;hasRouting=hasCountry&&doc.routing;hasSearch=hasCountry&&doc.search;
   setFound(doc);setCountryURL(country);setConnected(true);
   setMessage(hasSearch?'India basemap, source-guarded development directions and place search are available. PIN results identify their source; PIN boundary availability follows the selected source; nearby POIs remain regional.':hasRouting?'India basemap and source-guarded development directions are available. Search and postal data remain limited to Bengaluru.':hasCountry?'India basemap is separately pinned. Search, directions and postal data currently use the Bengaluru service region.':'Map, search and directions share this map version.');
  })().catch(()=>{if(!abort.signal.aborted)setMessage('A map service request failed. You can retry or reload the current map.');});
  return()=>{abort.abort();if(client){client.onFailure=undefined;client.onRecovery=undefined;}};
 },[base,initial,attempt]);
 if(!connected||!found)return <div className="release-notice"><p role="status" aria-label="Map version status">{message}</p><button onClick={()=>setAttempt(n=>n+1)}>Retry map connection</button><button onClick={()=>location.reload()}>Reload current map</button></div>;
 return <Shell connection={{message,failed}} releaseURL="" release={found.client} countryURL={countryURL} countryRouting={!!countryURL&&found.routing} countrySearch={!!countryURL&&found.search} assets={found.assets} suggest={found.suggest} routes={found.routes} terrainURL={terrainURL}/>;
}
