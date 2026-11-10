import {useEffect,useRef,useState} from 'react';
import {usePrivateScope,useSession} from '../Session';
import {areaRequest,savedPage,savedSnapshot,type SavedArea} from '../areas/saved';
import {boundedResponse} from '../areas/response';
type Pair={id:string;relation:string;shared_border_m:number;distance_m:number|null;de9im:string;within_3m_diagnostic:boolean};
type Analysis={crs:'EPSG:4326';algorithm_version:string;analysis_sha256:string;total_count:number;returned_count:number;next_cursor:string|null;results:Pair[]};
class AnalysisFailure extends Error{}
const relations=new Set(['IDENTICAL','CONTAINS','WITHIN','OVERLAP','EDGE_NEIGHBOUR','POINT_CONTACT','DISJOINT']);
export function RelationsPanel(){
 const {session}=useSession(),[areas,setAreas]=useState<SavedArea[]>([]),[target,setTarget]=useState(''),[candidates,setCandidates]=useState<string[]>([]),[page,setPage]=useState<Analysis|null>(null),[rows,setRows]=useState<Pair[]>([]),[message,setMessage]=useState('Sign in and refresh areas to compare saved shapes.'),[busy,setBusy]=useState(false);
 const generation=useRef(0),abort=useRef<AbortController|null>(null),running=useRef(false),latest=useRef({areas,target,candidates,page});latest.current={areas,target,candidates,page};
 function invalidate(){generation.current++;abort.current?.abort();running.current=false;setBusy(false);setPage(null);setRows([]);}
 function clear(){invalidate();latest.current={areas:[],target:'',candidates:[],page:null};setAreas([]);setTarget('');setCandidates([]);setMessage('Private analysis cleared. Refresh areas to check access.');}
 useEffect(()=>()=>{generation.current++;abort.current?.abort();},[]);
 useEffect(()=>{const changed=()=>clear();window.addEventListener('maps-private-areas-changed',changed);return()=>window.removeEventListener('maps-private-areas-changed',changed);},[]);
 const controller=usePrivateScope({clear,validate:async signal=>{
  if(!latest.current.areas.length)return;
  const fresh=savedPage(await areaRequest('',signal));
  if(latest.current.areas.some(old=>!fresh.items.some(ref=>ref.id===old.id&&ref.revision===old.revision)))throw new AnalysisFailure('Analysis area access changed');
 }},'private_boundaries');
 function chooseTarget(id:string){invalidate();setTarget(id);setCandidates(old=>old.filter(value=>value!==id));setMessage('Selection changed. Analyze again to compare current saved revisions.');}
 async function run(kind:'refresh'|'analyze'|'more'){
  if(running.current)return;
  const previous=kind==='more'?page:null,previousRows=kind==='more'?rows:[];
  invalidate();running.current=true;setBusy(true);const token=generation.current,work=new AbortController(),started=performance.now(),runID=crypto.randomUUID();abort.current=work;
  try{
   await controller.privateRead(async signal=>{
    const combined=AbortSignal.any([signal,work.signal]);
    if(kind==='refresh'){
     const list=savedPage(await areaRequest('',combined)),options:SavedArea[]=[];
     for(const item of list.items){const area=await savedSnapshot(await areaRequest('/'+item.id,combined));if(area.lifecycle==='active'&&area.revision===item.revision)options.push(area);}
     if(token!==generation.current)return;setAreas(options);setTarget('');setCandidates([]);setMessage(options.length?'Choose a target and areas to compare. Only the first saved page is listed.':'No active saved areas on this page.');return;
    }
    const selected=latest.current,targetArea=selected.areas.find(a=>a.id===selected.target),others=selected.candidates.map(id=>selected.areas.find(a=>a.id===id));
    if(!targetArea||!others.length||others.some(a=>!a))throw new AnalysisFailure('Choose a target and at least one different area.');
    const ref=(area:SavedArea)=>({id:area.id,revision:area.revision});
    const response=await fetch(import.meta.env.BASE_URL+'api/v1/spatial/relations',{method:'POST',credentials:'same-origin',cache:'no-store',signal:combined,headers:{'Content-Type':'application/json','X-CSRF-Token':controller.mutationProof()},body:JSON.stringify({crs:'EPSG:4326',private_selection:{target:ref(targetArea),candidates:others.map(area=>ref(area!))},limit:16,...(previous?.next_cursor?{cursor:previous.next_cursor}:{})})});
    const raw=await boundedResponse(response,combined,1048576);if(!response.ok)throw new AnalysisFailure(response.status===404?'A selected area changed or is unavailable. Refresh areas.':response.status===403?'Current Maps approval is required.':'Analysis unavailable. Check access and try again.');
    const value=JSON.parse(raw) as Analysis;
    if(value.crs!=='EPSG:4326'||value.algorithm_version!=='postal-exact-wgs84-v1'||!/^[a-f0-9]{64}$/.test(value.analysis_sha256)||value.total_count!==others.length||!Array.isArray(value.results)||value.results.length!==value.returned_count||value.results.length>16||value.results.some(row=>!others.some(a=>a!.id===row.id)||!relations.has(row.relation)||!Number.isFinite(row.shared_border_m)||row.shared_border_m<0||row.distance_m!==null&&(!Number.isFinite(row.distance_m)||row.distance_m<0)||!/^[012FT*]{9}$/.test(row.de9im)||typeof row.within_3m_diagnostic!=='boolean')||value.next_cursor!==null&&(typeof value.next_cursor!=='string'||value.next_cursor.length>2048)||previous&&previous.analysis_sha256!==value.analysis_sha256)throw new AnalysisFailure('Invalid analysis response. Refresh areas.');
    const all=[...previousRows,...value.results];if(new Set(all.map(row=>row.id)).size!==all.length||all.length>value.total_count||!value.next_cursor&&all.length!==value.total_count)throw new AnalysisFailure('Inconsistent analysis page. Analyze again.');
    if(token!==generation.current)return;setPage(value);setRows(all);setMessage('Compared '+all.length+' of '+value.total_count+' saved areas.');
   });
  }catch(error){if(token===generation.current&&!work.signal.aborted){setPage(null);setRows([]);setMessage(error instanceof AnalysisFailure?error.message:'Analysis unavailable. Refresh areas and try again.');console.info(JSON.stringify({operation:'private_relations',stage:kind,run_id:runID,elapsed_ms:Math.round(performance.now()-started),error_kind:'access_unavailable'}));}}
  finally{if(token===generation.current){running.current=false;setBusy(false);}}
 }
 return <section aria-label="Spatial relations"><h2>Compare saved areas</h2><p>Compare exact saved boundaries. Nearby shapes are distinct from touching boundaries.</p><button disabled={busy||!session?.authenticated} onClick={()=>void run('refresh')}>Refresh analysis areas</button><label>Target area<select aria-label="Analysis target area" value={target} disabled={busy} onChange={event=>chooseTarget(event.target.value)}><option value="">Choose a target</option>{areas.map(area=><option value={area.id} key={area.id}>{area.document.name} · revision {area.revision}</option>)}</select></label><fieldset disabled={busy}><legend>Areas to compare</legend>{areas.filter(area=>area.id!==target).map(area=><label key={area.id}><input type="checkbox" aria-label={'Compare area '+area.id} checked={candidates.includes(area.id)} onChange={event=>{invalidate();setCandidates(old=>event.target.checked?[...old,area.id]:old.filter(id=>id!==area.id));}}/>{area.document.name} · revision {area.revision}</label>)}</fieldset><button disabled={busy||!target||!candidates.length} onClick={()=>void run('analyze')}>Analyze saved areas</button>{busy&&<button onClick={()=>{invalidate();setMessage('Analysis cancelled.');}}>Cancel analysis</button>}<p role="status" aria-label="Analysis status">{message}</p>{page&&<><ul aria-label="Spatial relation results">{rows.map(row=><li key={row.id}>{areas.find(area=>area.id===row.id)?.document.name}: {row.relation.replaceAll('_',' ')} · shared border {row.shared_border_m.toFixed(2)} m{row.distance_m!==null?' · distance '+row.distance_m.toFixed(2)+' m':''}{row.within_3m_diagnostic?' · within 3 m diagnostic; no shared boundary':''}</li>)}</ul>{page.next_cursor&&<button disabled={busy} onClick={()=>void run('more')}>More analysis results</button>}</>}</section>;
}
