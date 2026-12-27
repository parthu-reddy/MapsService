import {createRoot} from 'react-dom/client';
import {SessionProvider,useSession} from '../../../apps/web/src/Session';
import {Account} from '../../../apps/web/src/Account';
import {Inspector} from '../../../apps/web/src/metadata/Inspector';
import {useMetadata} from '../../../apps/web/src/metadata/useMetadata';
import {SavedRoutes} from '../../../apps/web/src/directions/SavedRoutes';
import {RoadPanel} from '../../../apps/web/src/roads/RoadPanel';
import {useSavedAreas} from '../../../apps/web/src/areas/useSavedAreas';
import {ResourceExport} from '../../../apps/web/src/areas/ResourceExport';
import {useState,useEffect,useRef} from 'react';
import {Map as MapGL,type StyleSpecification} from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import {SearchBar} from '../../../apps/web/src/search/SearchBar';
import {PrivateAreas} from '../../../apps/web/src/map/PrivateAreas';
import {SaveSelection} from '../../../apps/web/src/map/SaveSelection';
import type {DirectionSet} from '../../../apps/web/src/map/directions';
import directionsFixture from '../../fixtures/savedroutes/native-directions.json';

const id='00000000-0000-4000-8000-000000000701';
const nothing=()=>{};
/** The search bar with the account's own areas and the postal lookup, and nothing of the shell around it. */
function BoundarySearch({map}:{map:MapGL|null}){const [open,setOpen]=useState(false);
 return <SearchBar map={map} countrySearch available suggest={false} privateContent postalBoundaries wide open={open} covered={false} onOpen={()=>setOpen(true)} onClose={()=>setOpen(false)} shown={null} origin={()=>null} onPlace={nothing} onDrop={nothing} onEndpoint={nothing} onWhatsHere={nothing} onPrivateFocus={nothing} onShowMap={nothing} onSaved={nothing} onSignIn={nothing} directions={{disabled:true,open:nothing}}/>;}
function Metadata(){return useMetadata({area:{id,revision:1},open:true,locked:false});}
function Areas({map}:{map:MapGL|null}){
 const [draft,setDraft]=useState('');
 const saved=useSavedAreas({open:true,locked:false,version:0,getDraft:()=>draft,loadDraft:value=>setDraft(value.document_json),onPrivateClear:()=>setDraft(''),map});
 return <>{saved.controls}<pre aria-label="Loaded private area draft">{draft}</pre></>;
}
function Fixture(){
 const {controller}=useSession();
 const params=location.hash?new URLSearchParams(location.hash.slice(1)):new URL(location.href).searchParams;
 const kind=params.get('projection');
 const canvas=useRef<HTMLDivElement>(null),[map,setMap]=useState<MapGL|null>(null),[ready,setReady]=useState(false);
 const [saveCallbacks,setSaveCallbacks]=useState(0),[savedRequest,setSavedRequest]=useState<{id:string;sequence:number}|null>(null);
 const [accessChecks,setAccessChecks]=useState(0);
 const realMap=params.get('map')==='1';
 const style=():StyleSpecification=>({version:8,sources:{},layers:[{id:'background',type:'background',paint:{'background-color':'#ffffff'}}]});
 useEffect(()=>{if(!realMap||!canvas.current)return;const m=new MapGL({container:canvas.current,style:style(),center:[77.603,12.977],zoom:14,attributionControl:false,fadeDuration:0});
  // Read-only fixture instrumentation used to inspect actual renderer output.
  (window as any).__projectionMap=m;m.on('load',()=>{setMap(m);setReady(true);});
  return()=>{delete (window as any).__projectionMap;setMap(null);m.remove();};
 },[realMap]);
 return <main><h1>Private projection component checks</h1><p>Owned mock transport; no identity/gateway authentication acceptance.</p><Account/>
  <button onClick={()=>void controller.refresh().then(()=>setAccessChecks(n=>n+1))}>Check fixture access</button><output aria-label="Completed fixture access checks">{accessChecks}</output>
  <p aria-label="Public fixture">Public map availability is independent.</p>
  {realMap&&<><div ref={canvas} aria-label="Projection test map" style={{width:640,height:480}}/><p role="status" aria-label="Projection map status">{ready?'Map ready.':'Starting map…'}</p><button disabled={!ready} onClick={()=>map?.setStyle(style(),{diff:false})}>Switch fixture map style</button></>}
  {kind==='export-job'?<ResourceExport id={id} revision={1}/>:kind==='overlay'?<PrivateAreas map={map}/>:kind==='save'?<><SaveSelection set={{...directionsFixture[0].body,save_selection:'a'.repeat(64)} as DirectionSet} alternative={0} onSaved={id=>{setSaveCallbacks(n=>n+1);setSavedRequest(old=>({id,sequence:(old?.sequence??0)+1}));}}/><output aria-label="Saved route callback count">{saveCallbacks}</output><SavedRoutes map={map} requested={savedRequest}/></>:kind==='boundaries'?<BoundarySearch map={map}/>:kind==='route'?<SavedRoutes map={map}/>:kind==='road'?<RoadPanel map={map}/>:kind==='area'?<Areas map={map}/>:kind==='editor'?<Metadata/>:<Inspector target={'areas/'+id+'/1'}/>}
 </main>;
}
createRoot(document.getElementById('root')!).render(<SessionProvider><Fixture/></SessionProvider>);
