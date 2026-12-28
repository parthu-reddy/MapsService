import {useEffect,useRef,useState} from 'react';
import {boundedResponse} from '../net/read-bounded';
import {fit,members} from '../json-members';
import {uuid} from './client';
import {usePrivateScope} from '../Session';
type Item={id:string;revision:number;document_json:string;template_json?:string;matches:unknown[]};
type Result={target:string;effective_at:string;items:Item[];next_after?:string;truncated:boolean};
export function inspection(v:any,target:string):Result{
 if(v?.target!==target||!Array.isArray(v.items)||v.items.length>20||typeof v.truncated!=='boolean'||typeof v.effective_at!=='string'||!Number.isFinite(Date.parse(v.effective_at))||v.next_after!==undefined&&(typeof v.next_after!=='string'||v.next_after.length>1024)||!!v.next_after!==v.truncated)throw Error('Invalid metadata response.');
 const seen=new Set<string>();for(const x of v.items){if(!uuid.test(x?.id)||seen.has(x.id)||!Number.isSafeInteger(x.revision)||x.revision<1||typeof x.document_json!=='string'||!fit(x.document_json)||!Array.isArray(x.matches)||x.matches.length>256)throw Error('Invalid metadata record.');seen.add(x.id);const d=members(x.document_json);members(d.get('attributes')??'');if(x.template_json!==undefined){if(typeof x.template_json!=='string')throw Error('Invalid template.');members(x.template_json);}}
 return v;
}
function displayValue(raw:string){return raw.startsWith('"')?JSON.parse(raw) as string:raw;}
export function Inspector({target,locked=false,label='Metadata inspection',heading='Inspect metadata'}:{target:string|null;locked?:boolean;label?:string;heading?:string}){
 const [data,setData]=useState<Result|null>(null),[busy,setBusy]=useState(false),[message,setMessage]=useState('Inspect metadata for the selected feature.');
 const epoch=useRef(0),work=useRef<AbortController|null>(null),latest=useRef({target,locked});latest.current={target,locked};
 const shown=useRef<{target:string;cursor?:string}|null>(null);
 function clear(text='Metadata cleared.'){epoch.current++;work.current?.abort();shown.current=null;setBusy(false);setData(null);setMessage(text);}
 async function read(ref:string,cursor:string|undefined,signal:AbortSignal){
  const response=await fetch(new URL('api/v1/inspection/'+ref+(cursor?'?cursor='+encodeURIComponent(cursor):''),new URL(import.meta.env.BASE_URL,location.origin)),{signal,credentials:'same-origin',cache:'no-store'});
  const raw=await boundedResponse(response,signal,262144);if(!response.ok)throw Error('Metadata unavailable for this selection.');return inspection(JSON.parse(raw),ref);
 }
 usePrivateScope({clear:()=>clear('Private metadata cleared after access changed.'),validate:async signal=>{
  const page=shown.current,token=epoch.current;if(!page||latest.current.locked||page.target!==latest.current.target)return;
  try{const value=await read(page.target,page.cursor,signal);if(token===epoch.current&&shown.current===page&&!signal.aborted&&!latest.current.locked){setData(value);}}
  catch{if(token===epoch.current&&shown.current===page)throw Error('Metadata access unavailable');}
 }});
 useEffect(()=>{clear('Inspect metadata for the selected feature.');return()=>{epoch.current++;work.current?.abort();};},[target,locked]);
 async function load(next=false){if(!target||locked)return;const token=++epoch.current;work.current?.abort();const controller=new AbortController();work.current=controller;const cursor=next?data?.next_after:undefined;shown.current=null;setBusy(true);setData(null);setMessage('Checking permitted metadata…');const timer=setTimeout(()=>controller.abort(),6000);
  try{const value=await read(target,cursor,controller.signal);if(token===epoch.current&&!controller.signal.aborted&&latest.current.target===target&&!latest.current.locked){shown.current={target,cursor};setData(value);setMessage(value.items.length?'Permitted metadata. Independent records may disagree.':'No permitted metadata for this selection.');}}
  catch(e){if(token===epoch.current){setData(null);setMessage(controller.signal.aborted?'Metadata request cancelled or timed out.':e instanceof Error?e.message:'Metadata unavailable.');}}
  finally{clearTimeout(timer);if(token===epoch.current)setBusy(false);}
 }
 const visible=!locked&&data?.target===target?data:null;
 return <section aria-label={label}><h3>{heading}</h3><p>Descriptive notes preserve their own sources and dates. They do not change this route or its time estimate.</p><div className="route-actions"><button disabled={!target||locked||busy} onClick={()=>void load()}>Inspect matching metadata</button><button disabled={!visible?.next_after||busy||locked} onClick={()=>void load(true)}>Next metadata page</button><button disabled={!busy} onClick={()=>clear('Metadata request cancelled.')}>Cancel metadata inspection</button><button onClick={()=>clear()}>Clear metadata inspection</button></div><p role="status" aria-label="Metadata inspection status">{message}</p>
 {visible&&<><p>Effective at {visible.effective_at}</p>{visible.truncated&&<p>More records are available. This page is bounded; use Next metadata page.</p>}{visible.items.map(item=>{const doc=members(item.document_json),fields=members(doc.get('attributes')??'{}');let definitions:any;try{definitions=item.template_json?JSON.parse(item.template_json).fields:undefined;}catch{/* preserve the original snapshot */}return <article key={item.id} aria-label={'Inspected metadata '+item.id}><h4>Record {item.id} · revision {item.revision}</h4><p>Subject {doc.get('subject_kind')} · {doc.get('subject_id')} · revision {doc.get('subject_revision')}</p><p>Valid from {doc.get('valid_from')??'unspecified'} to {doc.get('valid_to')??'unspecified'}</p><p>Sources (unverified): {doc.get('sources')??'[]'}</p><dl>{[...fields].map(([key,value])=><div key={key}><dt>{key}{typeof definitions?.[key]?.unit==='string'?' ('+definitions[key].unit+')':''}</dt><dd><pre>{displayValue(value)}</pre></dd></div>)}</dl><details><summary>Exact matched scope and record</summary><pre>{JSON.stringify(item.matches,null,2)}</pre><pre>{item.document_json}</pre>{item.template_json&&<pre>{item.template_json}</pre>}</details></article>})}</>}
 </section>;
}
