// The panels that arrive later keep their place in the cascade: their styles load with the page, before style.css.
import 'maplibre-gl/dist/maplibre-gl.css';
import './map/workspace.css';
import './areas/studio.css';
import './roads/roads.css';
import {ReleaseWorkspace} from './map/ReleaseWorkspace';
import { useCallback,useEffect,useState } from 'react';
import { createRoot } from 'react-dom/client';
import { capabilities,type Capabilities } from './api';
import './style.css';
import {Account} from './Account';
import {SessionProvider} from './Session';
import {Workspace} from './map/LazyWorkspace';
import {startup,type Startup} from './map/startup';
const terrainURL=import.meta.env.VITE_TERRAIN_CAPABILITIES||undefined;
function ConfiguredApp(){
 const [found,setFound]=useState<Startup|null|undefined>(undefined);
 const [attempt,setAttempt]=useState(0);const retryStartup=useCallback(()=>setAttempt(n=>n+1),[]);
 useEffect(()=>{const controller=new AbortController();void startup(import.meta.env.BASE_URL,controller.signal).then(result=>{if(!controller.signal.aborted)setFound(result);});return()=>controller.abort();},[attempt]);
 if(found===undefined)return <div className="app"><p role="status">Checking map availability…</p></div>;
 return found?<SessionProvider publicOnly><div className="app"><main style={{display:'block'}}><ReleaseWorkspace base={found.base} initial={found} terrainURL={terrainURL}/></main></div></SessionProvider>:<SessionProvider><App retryStartup={retryStartup}/></SessionProvider>;
}
function App({retryStartup}:{retryStartup?:()=>void}){
 const [data,setData]=useState<Capabilities|null>(null);const [error,setError]=useState('');const [loading,setLoading]=useState(true);const [attempt,setAttempt]=useState(0);
 const refresh=useCallback(()=>{setAttempt(n=>n+1);retryStartup?.();},[retryStartup]);
 // The national release set is served beside the static basemap: search, PIN lookup and directions only.
 const [national,setNational]=useState<Startup|null|undefined>(import.meta.env.VITE_PUBLIC_MAP_RELEASE?undefined:null);
 useEffect(()=>{if(!import.meta.env.VITE_PUBLIC_MAP_RELEASE)return;const controller=new AbortController();void startup(import.meta.env.BASE_URL,controller.signal).then(result=>{if(!controller.signal.aborted)setNational(result);});return()=>controller.abort();},[]);
 // The foundation page alone asks for capabilities; with a map release the startup document says what is available.
 useEffect(()=>{if(import.meta.env.VITE_PUBLIC_MAP_RELEASE)return;const controller=new AbortController();setLoading(true);setError('');void capabilities(controller.signal).then(result=>{setData(result);}).catch((e:unknown)=>{if(!controller.signal.aborted)setError(e instanceof Error?e.message:'Could not connect to the map service.');}).finally(()=>{if(!controller.signal.aborted)setLoading(false);});return ()=>controller.abort();},[attempt]);
 if(import.meta.env.VITE_PUBLIC_MAP_RELEASE)return <div className="app"><a className="skip" href="#public-map">Skip to public map</a><header><a className="brand" href={import.meta.env.BASE_URL} aria-label="Atlas home"><span className="brand-icon" aria-hidden="true">A</span>atlas<span className="country">INDIA</span></a><span className="header-note">Your world, in detail</span><Account/></header><main id="public-map" style={{display:'block'}}>{national===undefined?<p role="status">Checking map availability…</p>:<Workspace releaseURL={import.meta.env.VITE_PUBLIC_MAP_RELEASE} release={national?.client} countryRouting={national?.routing} countrySearch={national?.search} notices={national?.notices} assets={national?.assets} searchAvailable={!!national?.searchAvailable} terrainURL={terrainURL}/>}</main></div>;
 return <div className="app"><a className="skip" href="#map-status">Skip to map status</a><header><a className="brand" href={import.meta.env.BASE_URL} aria-label="Atlas home"><span className="brand-icon" aria-hidden="true">A</span>atlas<span className="country">INDIA</span></a><span className="header-note">Your world, in detail</span><Account/></header><main><aside><div className="eyebrow">EXPLORE INDIA</div><h1>Every place.<br/>A clearer picture.</h1><p className="intro">Find places, understand boundaries and plan your way.</p><label className="search-label" htmlFor="search">Search the map</label><div className="search-box"><span aria-hidden="true">⌕</span><input id="search" placeholder="Search a place or PIN code" disabled aria-describedby="search-note"/></div><p className="hint" id="search-note">Search will open when map data is ready.</p><nav aria-label="Map tools"><button disabled><span aria-hidden="true">↗</span>Directions<span className="soon">Preparing</span></button><button disabled><span aria-hidden="true">▧</span>Postal boundaries<span className="soon">Preparing</span></button><button disabled><span aria-hidden="true">◇</span>My areas<span className="soon">Preparing</span></button></nav><div className="aside-bottom"><span className="status-dot" aria-hidden="true"/>Public map · approved editors</div></aside><section className="map-panel" aria-labelledby="map-status"><div className="map-grid" aria-hidden="true"/><div className="status-card"><div className="map-symbol" aria-hidden="true">⌁</div><span className="eyebrow">GETTING THINGS READY</span><h2 id="map-status">A good map starts<br/>with good data.</h2><p>We’re preparing the map. Places, directions and boundaries will appear here once the data is ready.</p><div className="connection" role="status" aria-live="polite">{loading?'Checking map availability…':error|| (data?'Connected · map data is being prepared':'Map availability is unknown.')}</div><button className="retry" onClick={refresh} disabled={loading}>{loading?'Checking…':'Check again'}<span aria-hidden="true">↻</span></button></div><div className="map-footer"><span>India</span><span>Map awaiting a published data release</span></div></section></main></div>;
}
const node=document.getElementById('root');if(!node)throw new Error('Missing application root');createRoot(node).render(import.meta.env.VITE_PUBLIC_RELEASE_BASE?<SessionProvider publicOnly><div className="app"><main style={{display:'block'}}><ReleaseWorkspace base={import.meta.env.VITE_PUBLIC_RELEASE_BASE} terrainURL={terrainURL}/></main></div></SessionProvider>:import.meta.env.VITE_PUBLIC_MAP_RELEASE?<SessionProvider><App/></SessionProvider>:<ConfiguredApp/>);
