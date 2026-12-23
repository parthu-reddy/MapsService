import {useEffect,useState} from 'react';
import {ReleaseClient} from './release';
import {Workspace} from './Workspace';
import {checkRouteCapabilities,directionRequest,type RouteCapabilities} from './directions';
import {countryOption,countrySearchOption} from './country';

/** One client owns the lifetime of this whole public workspace, including style retries. */
export function ReleaseWorkspace({base,terrainURL}:{base:string;terrainURL?:string}){
 const [client]=useState(()=>new ReleaseClient(new URL(base,location.href).href));
 const [connected,setConnected]=useState(false),[attempt,setAttempt]=useState(0),[message,setMessage]=useState('Checking map availability…');
 const [countryURL,setCountryURL]=useState<string>();
 const [countryRouting,setCountryRouting]=useState(false);
 const [countrySearch,setCountrySearch]=useState(false);
 useEffect(()=>{
  const abort=new AbortController();
  let hasCountry=!!countryURL,hasRouting=countryRouting,hasSearch=countrySearch;
  client.onRecovery=()=>setMessage(hasSearch?'India development place search recovered. PIN boundary availability follows the selected source; nearby POIs remain regional.':hasRouting?'India routing recovered. Search and postal data remain Bengaluru-only.':hasCountry?'Regional services recovered. India basemap uses its separate pinned archive.':'The map service recovered. Map, search and directions share this map version.');
  client.onFailure=code=>setMessage(code==='RELEASE_RELOAD_REQUIRED'?'This map version is no longer available. Reload the current map to continue.':'A map service request failed. You can retry or reload the current map.');
  void client.connect(abort.signal).then(async pin=>{const country=pin.synthetic?undefined:await countryOption(new URL(base,location.href).href,abort.signal);const national=country?checkRouteCapabilities(await directionRequest<RouteCapabilities>('capabilities',abort.signal,undefined,client)).scope==='country_development':false;const search=country?await countrySearchOption(new URL(base,location.href).href,abort.signal):false;if(!abort.signal.aborted){hasSearch=search;setCountrySearch(search);hasRouting=national;setCountryRouting(national);hasCountry=!!country;setCountryURL(country);setConnected(true);setMessage(search?'India basemap, source-guarded development directions and place search are available. PIN results identify their source; PIN boundary availability follows the selected source; nearby POIs remain regional.':national?'India basemap and source-guarded development directions are available. Search and postal data remain limited to Bengaluru.':country?'India basemap is separately pinned. Search, directions and postal data currently use the Bengaluru service region.':'Map, search and directions share this map version.');}}).catch(()=>{if(!abort.signal.aborted)setMessage('A map service request failed. You can retry or reload the current map.');});
  return()=>{abort.abort();client.onFailure=undefined;client.onRecovery=undefined;};
 },[client,attempt]);
 return <><div className="map-notice release-notice"><p role="status" aria-label="Map version status">{message}</p>{!connected&&<button onClick={()=>setAttempt(n=>n+1)}>Retry map connection</button>}<button onClick={()=>location.reload()}>Reload current map</button></div>{connected&&<Workspace releaseURL="" release={client} countryURL={countryURL} countryRouting={countryRouting} countrySearch={countrySearch} terrainURL={terrainURL}/>}</>;
}
