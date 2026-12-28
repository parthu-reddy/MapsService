import {useEffect,useRef,useState} from 'react';
import {usePrivateScope} from '../Session';
import {boundedResponse} from '../net/read-bounded';
import {anySignal} from '../signals';
type Job={id:string;state:'queued'|'complete'};
const uuid=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
export function ResourceExport({id,revision}:{id:string;revision:number}){
 const [job,setJob]=useState<Job|null>(null),[text,setText]=useState(''),[busy,setBusy]=useState(false),[message,setMessage]=useState('Create an export request for the current saved area.');
 const epoch=useRef(0),pending=useRef<AbortController|null>(null),latest=useRef({job,text}),blob=useRef('');latest.current={job,text};
 function clear(){epoch.current++;pending.current?.abort();latest.current={job:null,text:''};if(blob.current)URL.revokeObjectURL(blob.current);blob.current='';setJob(null);setText('');setBusy(false);setMessage('Private export cleared. Create a new request after checking access.');}
 async function request(path:string,signal:AbortSignal,method='GET'){
  const response=await fetch(import.meta.env.BASE_URL+'api/v1/'+path,{method,credentials:'same-origin',cache:'no-store',signal,redirect:'error',referrerPolicy:'no-referrer',headers:method==='POST'?{'X-CSRF-Token':controller.mutationProof()}:{}});
  const policy=response.headers.get('Cache-Control')?.split(',').map(value=>value.trim().toLowerCase())??[];
  if(!response.ok||!policy.includes('private')||!policy.includes('no-store')||!response.headers.get('Content-Type')?.startsWith('application/json')){await response.body?.cancel();throw Error('Private export unavailable');}
  return boundedResponse(response,signal,1048576);
 }
 function parse(raw:string):Job{const value=JSON.parse(raw);if(typeof value?.id!=='string'||!uuid.test(value.id)||!['queued','complete'].includes(value.state))throw Error('Invalid export response');return {id:value.id,state:value.state};}
 const controller=usePrivateScope({clear,validate:async signal=>{
  const selected=latest.current.job,token=epoch.current;if(!selected)return;
  const value=parse(await request('resource-jobs/'+selected.id,signal));
  if(token!==epoch.current||latest.current.job!==selected||signal.aborted)return;
  if(value.id!==selected.id)throw Error('Export identity changed');
  if(selected.state==='complete'&&value.state!=='complete'){clear();return;}
  if(latest.current.text)await request('resource-jobs/'+selected.id+'/download',signal);
 }},'saved_area');
 useEffect(()=>{clear();return()=>{epoch.current++;pending.current?.abort();if(blob.current)URL.revokeObjectURL(blob.current);};},[id,revision]);
 async function run(kind:'create'|'execute'|'read'|'download'){
  if(busy)return;const selected=job;epoch.current++;pending.current?.abort();const token=epoch.current,abort=new AbortController(),started=performance.now(),runID=crypto.randomUUID();pending.current=abort;setBusy(true);
  if(blob.current)URL.revokeObjectURL(blob.current);blob.current='';setText('');
  try{await controller.privateRead(async signal=>{
   const combined=anySignal([signal,abort.signal]);
   if(kind==='create'){const value=parse(await request('resources/'+id+'/export-jobs',combined,'POST'));if(token===epoch.current&&!combined.aborted){setJob(value);setMessage('Export queued. Choose Generate export to execute with current access.');}return;}
   if(!selected)throw Error('Create an export first');
   if(kind==='execute'){
    const value=JSON.parse(await request('resource-jobs/'+selected.id+'/execute',combined,'POST'));if(value.state!=='complete')throw Error('Export not acknowledged');
    if(token===epoch.current&&!combined.aborted){setJob({...selected,state:'complete'});setMessage('Export generated. Read it with current access.');}return;
   }
   const raw=await request('resource-jobs/'+selected.id+'/download',combined);if(token!==epoch.current||combined.aborted)return;
   if(kind==='download'){const objectURL=URL.createObjectURL(new Blob([raw],{type:'application/json'}));blob.current=objectURL;const link=document.createElement('a');link.href=objectURL;link.download='saved-area-export.json';link.click();setTimeout(()=>{URL.revokeObjectURL(objectURL);if(blob.current===objectURL)blob.current='';},1000);setMessage('Export downloaded after checking current permission.');}else{setText(raw);setMessage('Export checked with current permission.');}
  });}catch{if(token===epoch.current&&!abort.signal.aborted){clear();setMessage('Export changed, expired or access is unavailable. Create a new request.');console.info(JSON.stringify({operation:'private_export',stage:kind,run_id:runID,elapsed_ms:Math.round(performance.now()-started),error_kind:'access_unavailable'}));}}
  finally{if(token===epoch.current)setBusy(false);}
 }
 return <section aria-label="Saved area export job"><h4>Saved area export</h4><p>Generation and download each check your current permission. Requests expire after fifteen minutes.</p><button disabled={busy} onClick={()=>void run('create')}>Create export request</button>{job&&<><button disabled={busy} onClick={()=>void run('execute')}>Generate export</button><button disabled={busy||job.state!=='complete'} onClick={()=>void run('read')}>Read export result</button></>}{busy&&<button onClick={clear}>Cancel export request</button>}<p role="status" aria-label="Export job status">{message}</p>{text&&<><textarea readOnly aria-label="Generated export JSON" value={text}/><button disabled={busy} onClick={()=>void run('download')}>Download export file</button></>}</section>;
}
