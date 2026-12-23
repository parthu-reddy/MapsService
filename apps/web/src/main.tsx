import 'maplibre-gl/dist/maplibre-gl.css';
// The tokens come first: the page is painted in its theme, and the panels that arrive later keep their place in the cascade.
import '@labouffe/ui/labouffe-ui.css';
import './shell/panels.css';
import './areas/studio.css';
import './roads/roads.css';
import {useCallback,useEffect,useState} from 'react';
import {createRoot} from 'react-dom/client';
import {ReleaseWorkspace} from './map/ReleaseWorkspace';
import {startup,type Startup} from './map/startup';
import {paintPage,PREFERS_DARK,startTheme} from './map/theme';
import {SessionProvider} from './Session';
import {Shell} from './shell/LazyShell';
import {COPY} from './shell/copy';
const terrainURL=import.meta.env.VITE_TERRAIN_CAPABILITIES||undefined;
const releaseURL=import.meta.env.VITE_PUBLIC_MAP_RELEASE,releaseBase=import.meta.env.VITE_PUBLIC_RELEASE_BASE;
const checking=<p role="status">{COPY.map.checking}</p>;

/** The startup answer of this deployment's own host: undefined while it is asked, null where nothing is published. */
function useStartup(){
 const [found,setFound]=useState<Startup|null|undefined>(undefined),[attempt,setAttempt]=useState(0);
 const retry=useCallback(()=>{setFound(undefined);setAttempt(n=>n+1);},[]);
 useEffect(()=>{const controller=new AbortController();void startup(import.meta.env.BASE_URL,controller.signal).then(result=>{if(!controller.signal.aborted)setFound(result);});return()=>controller.abort();},[attempt]);
 return {found,attempt,retry};
}
function ConfiguredApp(){
 const {found,attempt,retry}=useStartup();
 if(found===undefined&&!attempt)return checking;
 if(found)return <SessionProvider publicOnly><ReleaseWorkspace base={found.base} initial={found} terrainURL={terrainURL}/></SessionProvider>;
 // Nothing is published: the shell stands, says so and offers to ask again. It builds no map and pretends nothing.
 return <SessionProvider><Shell releaseURL="" searchAvailable={false} unavailable={{checking:found===undefined,retry}}/></SessionProvider>;
}
/** A static basemap build: the national release set serves search, PIN lookup and directions beside it. */
function StaticMap({releaseURL}:{releaseURL:string}){
 const {found}=useStartup();
 if(found===undefined)return checking;
 return <SessionProvider><Shell releaseURL={releaseURL} release={found?.client} routes={found?.routes} countryRouting={found?.routing} countrySearch={found?.search} notices={found?.notices} assets={found?.assets} searchAvailable={!!found?.searchAvailable} suggest={found?.suggest} terrainURL={terrainURL}/></SessionProvider>;
}
paintPage(startTheme(location.search,matchMedia(PREFERS_DARK).matches));
const node=document.getElementById('root');if(!node)throw new Error('Missing application root');
createRoot(node).render(releaseBase?<SessionProvider publicOnly><ReleaseWorkspace base={releaseBase} terrainURL={terrainURL}/></SessionProvider>:releaseURL?<StaticMap releaseURL={releaseURL}/>:<ConfiguredApp/>);
