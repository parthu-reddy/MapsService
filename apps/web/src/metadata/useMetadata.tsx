import {mapsIdentity} from '../auth-lifecycle';
import {useEffect,useRef,useState} from 'react';
import {Inspector} from './Inspector';
import {usePrivateScope} from '../Session';
import {discardsAccountWork,type PrivateClearReason} from '../session-controller';
import {StudioResources} from '../areas/resources';
import {fit,members,object} from '../json-members';
import {document,Failure,page,request as metadataRequest,setField,snapshot,uuid,type Definition,type Field,type Operation,type Snapshot} from './client';

type Subject={id:string;revision:number;kind?:'custom_area'|'road_section'};type Template={id:string;revision:number;etag:string;document_json:string};
export function useMetadata({area,open,locked,kind='custom_area'}:{area:Subject|null;open:boolean;locked:boolean;kind?:'custom_area'|'road_section'}){
 const road=kind==='road_section',collection=road?'sections':'areas',namespace=road?'road-metadata':'metadata';
 const request=(path:string,signal:AbortSignal,op?:Operation)=>metadataRequest(path,signal,op,namespace,op?sessionController.mutationProof():undefined);
 const subjectKey=area?area.id+':'+area.revision:null;
 const [subject,setSubject]=useState<Subject|null>(null),[attributes,setAttributes]=useState('{}'),[from,setFrom]=useState(''),[to,setTo]=useState(''),[sources,setSources]=useState('[]'),[reason,setReason]=useState(''),[message,setMessage]=useState('Select a saved subject, then start a metadata record.');
 const [head,setHead]=useState<Snapshot|null>(null),[comparison,setComparison]=useState<Snapshot|null>(null),[records,setRecords]=useState<ReturnType<typeof page>>({items:[]}),[selected,setSelected]=useState(''),[busy,setBusy]=useState(false),[uncertain,setUncertain]=useState(false),[history,setHistory]=useState<{items:{revision:number;lifecycle:string;recorded_at:string;reason:string}[];next_before?:number}>({items:[]}),[historical,setHistorical]=useState<Snapshot|null>(null);
 const [templates,setTemplates]=useState<ReturnType<typeof page>>({items:[]}),[template,setTemplate]=useState<Template|null>(null),[templateChoice,setTemplateChoice]=useState(''),[useTemplate,setUseTemplate]=useState(false),[schema,setSchema]=useState('{"schema_version":1,"name":"Inspection","additional_fields":true,"fields":{}}');
 const [fieldEdits,setFieldEdits]=useState<Map<string,string>>(new Map());
 const [fieldKey,setFieldKey]=useState(''),[fieldType,setFieldType]=useState('text'),[fieldLabel,setFieldLabel]=useState(''),[fieldUnit,setFieldUnit]=useState(''),[enumValues,setEnumValues]=useState('new,review'),[required,setRequired]=useState(false),[nullable,setNullable]=useState(false);
 const generation=useRef(0),version=useRef(0),pending=useRef<Operation|null>(null),work=useRef(new StudioResources()),running=useRef(false),latest=useRef({area,locked});latest.current={area,locked};
 const lastArea=useRef(subjectKey),recordTarget=useRef<{id:string;etag:string}|null>(null);
 const [privateHidden,setPrivateHidden]=useState(false),draftOwner=useRef<string|null>(null);
 function discardAccountDraft(){
  generation.current++;work.current.cancelRequest();running.current=false;setBusy(false);clearProtected();setPrivateHidden(true);
  pending.current=null;recordTarget.current=null;draftOwner.current=null;setUncertain(false);setSubject(null);setSelected('');setAttributes('{}');setFrom('');setTo('');setSources('[]');setReason('');setTemplate(null);setTemplateChoice('');setUseTemplate(false);setSchema('{"schema_version":1,"name":"Inspection","additional_fields":true,"fields":{}}');setFieldEdits(new Map());setFieldKey('');setFieldType('text');setFieldLabel('');setFieldUnit('');setEnumValues('new,review');setRequired(false);setNullable(false);version.current++;
 }
 function hidePrivate(reason:PrivateClearReason){
  generation.current++;work.current.cancelRequest();running.current=false;setBusy(false);clearProtected();setPrivateHidden(true);
  draftOwner.current??=sessionController.getSnapshot().session?.subject??null;
  if(discardsAccountWork(reason))discardAccountDraft();
  setMessage('Private metadata is hidden. Check access before reopening the editor.');
 }
 const sessionController=usePrivateScope({clear:hidePrivate,validate:async signal=>{
  // A failed/offline check can erase the controller's prior session. The
  // retained draft owner must still be checked before any later reopening.
  if(draftOwner.current&&draftOwner.current!==sessionController.getSnapshot().session?.subject){discardAccountDraft();return;}
  if(!privateHidden&&open&&subject)await checkDraftAccess(signal);
 }},'metadata_editor');
 async function checkDraftAccess(signal:AbortSignal){
  // This is a resource check through the existing Maps API, not a new session
  // authority. Keep exact draft bytes in tab memory during transient failures.
  if(subject)page(await request(collection+'/'+subject.id,signal));
  const target=recordTarget.current;
  if(target){const value=await snapshot(await request('records/'+target.id,signal));if(value.id!==target.id)throw Error('Metadata identity mismatch.');}
  if(template){const value=await request(`templates/${template.id}/${template.revision}`,signal);if(value?.id!==template.id||value?.revision!==template.revision||value.etag!==`"metadata:${template.id}:${template.revision}"`||typeof value.document_json!=='string'||!fit(value.document_json))throw Error('Invalid template.');members(value.document_json);}
 }
 async function reopen(){
  const token=++generation.current,started=performance.now(),run=crypto.randomUUID();setBusy(true);
  try{
   await sessionController.refresh();const state=sessionController.getSnapshot(),owner=state.session?.subject;
   if(token!==generation.current)throw Error('Metadata access check superseded');
   if(!owner||!state.session?.authenticated||state.message)throw Error('Metadata authority unavailable');
   if(draftOwner.current&&draftOwner.current!==owner){discardAccountDraft();return;}
   await sessionController.privateRead(checkDraftAccess);
   if(token!==generation.current||sessionController.getSnapshot().session?.subject!==owner)throw Error('Metadata access check superseded');
   setPrivateHidden(false);setMessage(subject?'Metadata draft reopened after checking current access.':'Select a saved subject, then start a metadata record.');
  }catch{console.info(JSON.stringify({operation:'private_projection',stage:'reopen',projection:'metadata_editor',run_id:run,elapsed_ms:Math.max(0,Math.round(performance.now()-started)),error_kind:token!==generation.current?'cancelled':'access_unavailable'}));if(token===generation.current)setMessage('Metadata access could not be verified. The editor remains hidden.');}
  finally{if(token===generation.current)setBusy(false);}
 }
 function stop(){generation.current++;running.current=false;work.current.cancelRequest();setBusy(false);if(pending.current){setUncertain(true);setMessage('Metadata outcome unknown. Retry the same operation. Draft retained.');}}
 useEffect(()=>{if(!open)stop();return()=>{generation.current++;work.current.dispose();};},[open]);
 useEffect(()=>{if(lastArea.current!==subjectKey){stop();lastArea.current=subjectKey;setRecords({items:[]});setComparison(null);setHistory({items:[]});setHistorical(null);setHead(null);setSelected('');}},[subjectKey]);
 function edit(update:()=>void){draftOwner.current=sessionController.getSnapshot().session?.subject??null;version.current++;update();}
 function bounded(value:string,put:(v:string)=>void,limit=65536){if(fit(value,limit))edit(()=>put(value));else setMessage('PAYLOAD_TOO_LARGE · Draft retained.');}
 function load(value:Snapshot){setFieldEdits(new Map());const m=members(value.document_json),d=JSON.parse(value.document_json);setSubject({id:d.subject_id,revision:Number(d.subject_revision),kind:d.subject_kind});setAttributes(m.get('attributes')!);setFrom(d.valid_from??'');setTo(d.valid_to??'');setSources(m.get('sources')??'[]');setUseTemplate(!!d.template);if(d.template&&value.template_json)setTemplate({...d.template,etag:`"metadata:${d.template.id}:${d.template.revision}"`,document_json:value.template_json});else setTemplate(null);version.current++;}
 function clearProtected(){setHead(null);setComparison(null);setHistory({items:[]});setHistorical(null);setRecords({items:[]});setTemplates({items:[]});}
 async function run(kind:string,more=false){
   if(privateHidden||running.current||latest.current.locked)return;if(draftOwner.current&&draftOwner.current!==sessionController.getSnapshot().session?.subject){discardAccountDraft();return;}draftOwner.current=sessionController.getSnapshot().session?.subject??null;const token=++generation.current,started=version.current;const lease=work.current.request(),began=performance.now(),runID=crypto.randomUUID();let reading=false;running.current=true;setBusy(true);setMessage('Checking metadata…');
  const current=()=>token===generation.current;
  try{
   if(kind==='records'){if(!area)throw Error(road?'Select a saved road section.':'Select a saved area.');reading=true;const p=page(await request(collection+'/'+area.id+(more?'?after='+records.next_after:''),lease.signal));if(current()){setRecords(p);setMessage('Choose a metadata record. Loading replaces the metadata draft.');}return;}
   if(kind==='templates'){reading=true;const p=page(await request('templates'+(more?'?after='+templates.next_after:''),lease.signal));if(current()){setTemplates(p);setMessage('Choose an optional template.');}return;}
   if(kind==='load-template'){const item=templates.items.find(x=>x.id===templateChoice);if(!item)throw Error('Choose a template.');reading=true;const v=await request(`templates/${item.id}/${item.revision}`,lease.signal);if(v.id!==item.id||v.revision!==item.revision||typeof v.document_json!=='string'||!fit(v.document_json))throw Error('Invalid template.');if(current()){if(version.current===started){setTemplate(v);setSchema(v.document_json);setUseTemplate(true);version.current++;setMessage('Pinned template loaded. Existing attributes retained.');}else setMessage('Template response superseded. Draft retained.');}return;}
   if(kind==='load'||kind==='compare'){if(!selected)throw Error('Choose a record.');reading=true;const v=await snapshot(await request('records/'+selected,lease.signal));if(v.id!==selected)throw Error('Metadata identity mismatch');if(current()){if(kind==='compare'||started!==version.current||latest.current.locked){setComparison(v);setMessage('Latest revision shown for comparison. Draft retained.');}else{setHead(v);recordTarget.current={id:v.id,etag:v.etag};load(v);setHistory({items:[]});setHistorical(null);setComparison(null);setMessage('Loaded metadata revision '+v.revision+'.');}}return;}
   if(kind==='history'){if(!head)throw Error('Load a record.');reading=true;const v=await request(`records/${head.id}/history`+(more?'?before='+history.next_before:''),lease.signal);if(!Array.isArray(v.items)||v.items.length>20||v.items.some((x:any)=>!Number.isSafeInteger(x.revision)||typeof x.reason!=='string'))throw Error('Invalid metadata history.');if(current()){setHistory(v);setMessage('Immutable metadata history.');}return;}
   if(kind.startsWith('revision:')){if(!head)throw Error('Load a record.');reading=true;const v=await snapshot(await request(`records/${head.id}/${kind.split(':')[1]}`,lease.signal));if(v.id!==head.id||v.revision!==Number(kind.split(':')[1]))throw Error('Metadata identity mismatch');if(current()){setHistorical(v);setMessage('Historical snapshot shown. Draft retained.');}return;}
   if(kind==='public'){if(!head)throw Error('Load a record.');reading=true;const v=await snapshot(await request('public/'+head.id,lease.signal));if(v.id!==head.id)throw Error('Metadata identity mismatch');if(current()){setComparison(v);setMessage('Current effective published projection.');}return;}
   let op=pending.current;
   if(kind!=='retry'){
    if(op)throw Error('Resolve the pending operation first.');
    if(kind==='save'){for(const [key,text] of fieldEdits){const f=definition?.fields[key];if(f&&['number','json','boolean'].includes(f.type))JSON.parse(text);}if(!subject)throw Error('Start a metadata record.');op={kind:'record',path:recordTarget.current?'records/'+recordTarget.current.id:'records',method:recordTarget.current?'PUT':'POST',key:crypto.randomUUID(),etag:recordTarget.current?.etag,reason,body:document(subject,attributes,useTemplate&&template?{id:template.id,revision:template.revision}:null,from,to,sources),version:version.current};if(useTemplate&&!template)throw Error('Load an optional template first.');}
    else if(kind==='publish'||kind==='withdraw'){if(!head)throw Error('Save a record first.');op={kind:'record',path:`records/${head.id}/${kind}`,method:'POST',key:crypto.randomUUID(),etag:head.etag,reason,body:'{}',version:version.current};}
    else if(kind==='save-template'||kind==='new-template'||kind==='retire-template'){members(schema);op={kind:'template',path:kind==='new-template'||!template?'templates':`templates/${template.id}`+(kind==='retire-template'?'/retire':''),method:kind==='retire-template'||kind==='new-template'||!template?'POST':'PUT',key:crypto.randomUUID(),etag:kind==='new-template'?undefined:template?.etag,body:schema,version:version.current};}
    else throw Error('Unknown operation.');
    pending.current=op;
   }
   if(!op)throw Error('No pending operation.');const receipt=await request(op.path,lease.signal,op);
   const expectedID=op.path.split('/')[1],expectedRevision=op.etag?Number(op.etag.split(':').at(-1)!.slice(0,-1))+1:1;
   if(!uuid.test(receipt.resource_id)||receipt.revision!==expectedRevision||expectedID&&receipt.resource_id!==expectedID||typeof receipt.event_id!=='string')throw Error('Invalid metadata acknowledgement.');
   reading=true;const v=op.kind==='record'?await snapshot(await request('records/'+receipt.resource_id,lease.signal)):await request(`templates/${receipt.resource_id}/${receipt.revision}`,lease.signal);
   if(!current())return;
   if(op.kind==='template'&&(!uuid.test(v?.id)||v.id!==receipt.resource_id||v.revision!==receipt.revision||v.etag!==`"metadata:${v.id}:${v.revision}"`||typeof v.document_json!=='string'||!fit(v.document_json)))throw Error('Invalid committed template.');
   if(op.kind==='record'&&(v.id!==receipt.resource_id||v.revision<receipt.revision))throw Error('Invalid committed metadata revision.');
   pending.current=null;setUncertain(false);
   if(op.kind==='record'){setHead(v);recordTarget.current={id:v.id,etag:v.etag};setSelected(v.id);setComparison(null);if(op.path==='records'||op.method==='PUT'){if(op.version===version.current&&!latest.current.locked)load(v);}setMessage('Saved metadata revision '+receipt.revision+'.'+(op.version!==version.current?' Current draft retained.':''));}
   else{setTemplate(v);setTemplateChoice(v.id);setTemplates(p=>({items:[{id:v.id,revision:v.revision},...p.items.filter(i=>i.id!==v.id)].slice(0,20)}));if(op.version===version.current){setSchema(v.document_json);setUseTemplate(true);}setMessage(op.path.endsWith('/retire')?'Template retired. Historical definitions retained.':'Saved template revision '+receipt.revision+'.');}
  }catch(e){if(current()){
   console.info(JSON.stringify({operation:'private_projection',projection:'metadata_editor',stage:reading?'read':'mutation',action:kind.startsWith('revision:')?'revision':kind,run_id:runID,elapsed_ms:Math.max(0,Math.round(performance.now()-began)),error_kind:lease.signal.aborted?'cancelled':e instanceof Failure&&[401,403,404].includes(e.status)?'access_denied':'operation_unavailable'}));
   if(reading||e instanceof Failure&&[401,403,404].includes(e.status)){
    // A denied read-after-write cannot prove that the command did not commit.
    // Keep its retry identity only in hidden same-account memory.
    if(pending.current)setUncertain(true);
    sessionController.clear('Private metadata is hidden because current access could not be verified.','authority_unavailable');return;
   }
   if(e instanceof Failure&&e.status>=400&&e.status<500){pending.current=null;setUncertain(false);}
   if(pending.current){setUncertain(true);setMessage('Metadata outcome unknown. Retry the same operation. Draft retained. '+String(e));}else setMessage(String(e)+' · Draft retained.');
  }}
  finally{lease.finish();if(current()){running.current=false;setBusy(false);}}
 }
 let definition:Definition|null=null;try{if(useTemplate&&template)definition=JSON.parse(template.document_json);}catch{/* server owns validation */}
 let values=new Map<string,string>();try{values=members(attributes);}catch{/* retain invalid raw editing */}
 const disabled=locked||busy||uncertain;
 if(privateHidden)return <section aria-label="Metadata editor"><h3>Metadata</h3><p role="status" aria-label="Metadata status">{message}</p><p>Any retained unsaved draft stays only in this tab and can reopen only for the same account after its resource access is checked.</p><button disabled={!sessionController.getSnapshot().session?.authenticated||busy} onClick={()=>void reopen()}>Check metadata access</button>{(subject||pending.current||template)&&<button disabled={busy} onClick={()=>{const uncertain=!!pending.current;discardAccountDraft();setMessage(uncertain?'Retained metadata work discarded from this tab. Its server outcome remains unknown. Check access before starting again.':'Retained metadata draft discarded from this tab. Check access before starting again.');console.info(JSON.stringify({operation:'private_projection',projection:'metadata_editor',stage:'discard_pending',run_id:crypto.randomUUID(),elapsed_ms:0,error_kind:uncertain?'outcome_unknown':'local_draft_discarded'}));}}>Discard retained metadata draft</button>}</section>;
 const changeField=(key:string,value:string|undefined)=>{setFieldEdits(previous=>{const next=new Map(previous);next.delete(key);return next;});try{edit(()=>setAttributes(setField(attributes,key,value)));}catch(e){setMessage(String(e));}};
 return <section aria-label="Metadata editor"><h3>Metadata</h3>{!road&&<Inspector target={area?`areas/${area.id}/${area.revision}`:null} locked={locked||!open}/>}<p>Private notes with any JSON fields. Unsaved edits stay in your draft. Sources are optional and unverified.{!mapsIdentity&&' Publication exposes the complete saved record, its subject reference and pinned template.'}</p>
 <button disabled={disabled||!area} onClick={()=>{edit(()=>{setSubject(area?{...area,kind}:null);setHead(null);recordTarget.current=null;setSelected('');setAttributes('{}');setFieldEdits(new Map());setFrom('');setTo('');setSources('[]');setComparison(null);setHistory({items:[]});setHistorical(null);});setMessage('New private metadata draft.');}}>New metadata record</button>
 <button disabled={disabled||!area} onClick={()=>void run('records')}>Refresh metadata records</button><label>Metadata record<select aria-label="Metadata record" value={selected} disabled={disabled} onChange={e=>{setSelected(e.target.value);setComparison(null);}}><option value="">Choose a record</option>{[...records.items,...(head&&!records.items.some(x=>x.id===head.id)?[head]:[])].map(x=><option key={x.id} value={x.id}>{x.id} · revision {x.revision}</option>)}</select></label>
 {records.next_after&&<button disabled={disabled} onClick={()=>void run('records',true)}>Next metadata page</button>}
 <button disabled={disabled||!selected} onClick={()=>void run('load')}>Load metadata record</button><button disabled={disabled||!selected} onClick={()=>void run('compare')}>Compare metadata revision</button>
 {subject&&<><p aria-label="Metadata subject">{subject.kind==='road_section'?'Road section':'Area'} {subject.id} · revision {subject.revision}</p><label>Metadata attributes JSON<textarea aria-label="Metadata attributes JSON" value={attributes} onChange={e=>{setFieldEdits(new Map());bounded(e.target.value,setAttributes);}}/></label>
 {definition&&<fieldset disabled={locked}><legend>{definition.name} · pinned revision {template?.revision}</legend>{Object.entries(definition.fields).map(([key,f])=>{const raw=values.get(key);let text='';try{text=raw===undefined?'':f.type==='number'||f.type==='json'?raw:String(JSON.parse(raw)??'');}catch{/* invalid value retained */}return <div key={key}><label>{f.label??key}{f.unit?' ('+f.unit+')':''}{f.required?' · required':''}<input aria-label={'Metadata field '+key} value={fieldEdits.get(key)??text} onChange={e=>{const input=e.target.value;version.current++;setFieldEdits(previous=>new Map(previous).set(key,input));try{const encoded=['number','json','boolean'].includes(f.type)?input:JSON.stringify(input);setAttributes(setField(attributes,key,encoded));}catch{setMessage('Complete the JSON value for '+key+' before saving.');}}}/></label><button onClick={()=>changeField(key,undefined)}>Remove field {key}</button>{f.nullable&&<button onClick={()=>changeField(key,'null')}>Set null {key}</button>}<small>{f.type}{f.values?' · '+f.values.join(', '):''}; {raw===undefined?'absent':raw==='null'?'null':'present'}</small></div>;})}</fieldset>}
 <label>Effective from UTC<input placeholder="2026-10-21T00:00:00Z" value={from} onChange={e=>bounded(e.target.value,setFrom,64)}/></label><label>Effective to UTC<input placeholder="Exclusive end, or leave empty" value={to} onChange={e=>bounded(e.target.value,setTo,64)}/></label><label>Metadata sources JSON<textarea aria-label="Metadata sources JSON" value={sources} onChange={e=>bounded(e.target.value,setSources)}/></label><label>Metadata change reason<input value={reason} onChange={e=>bounded(e.target.value,setReason,1024)}/></label>
 <button disabled={disabled} onClick={()=>void run('save')}>Save metadata</button>{head&&<><p aria-label="Metadata revision">{head.id} · revision {head.revision} · {head.lifecycle} · recorded {head.recorded_at}</p>{!mapsIdentity&&<><button disabled={disabled||head.lifecycle==='published'} onClick={()=>void run('publish')}>Publish metadata</button><button disabled={disabled||head.lifecycle!=='published'} onClick={()=>void run('withdraw')}>Withdraw metadata</button><button disabled={disabled} onClick={()=>void run('public')}>Check published metadata</button></>}<button disabled={disabled} onClick={()=>void run('history')}>Metadata history</button></>}
 </>}
 {<details><summary>Optional metadata template</summary><label>Use metadata template<input type="checkbox" checked={useTemplate} disabled={disabled} onChange={e=>edit(()=>setUseTemplate(e.target.checked))}/></label><button disabled={disabled} onClick={()=>void run('templates')}>Refresh metadata templates</button><label>Metadata template<select aria-label="Metadata template" disabled={disabled} value={templateChoice} onChange={e=>setTemplateChoice(e.target.value)}><option value="">Choose a template</option>{templates.items.map(x=><option key={x.id} value={x.id}>{x.id} · revision {x.revision}</option>)}</select></label>{templates.next_after&&<button disabled={disabled} onClick={()=>void run('templates',true)}>Next template page</button>}<button disabled={disabled||!templateChoice} onClick={()=>void run('load-template')}>Load metadata template</button>
 <fieldset disabled={disabled}><legend>Build an optional template</legend><label>Template field key<input value={fieldKey} onChange={e=>setFieldKey(e.target.value.slice(0,256))}/></label><label>Template field label<input value={fieldLabel} onChange={e=>setFieldLabel(e.target.value.slice(0,256))}/></label><label>Template field type<select aria-label="Template field type" value={fieldType} onChange={e=>setFieldType(e.target.value)}>{['text','long_text','number','boolean','date','datetime','enum','url','reference','json'].map(t=><option key={t}>{t}</option>)}</select></label><label>Template numeric unit<input value={fieldUnit} onChange={e=>setFieldUnit(e.target.value.slice(0,64))}/></label><label>Template enum values<input value={enumValues} onChange={e=>setEnumValues(e.target.value.slice(0,1024))}/></label><label>Template field required<input type="checkbox" checked={required} onChange={e=>setRequired(e.target.checked)}/></label><label>Template field nullable<input type="checkbox" checked={nullable} onChange={e=>setNullable(e.target.checked)}/></label><button onClick={()=>{try{const current=members(schema),fields=members(current.get('fields')??'{}');if(!fieldKey)throw Error('Enter a field key.');const f:Field={type:fieldType,label:fieldLabel||fieldKey,required,nullable};if(fieldType==='number'&&fieldUnit)f.unit=fieldUnit;if(fieldType==='enum')f.values=enumValues.split(',').map(x=>x.trim());fields.set(fieldKey,JSON.stringify(f));current.set('fields',object(fields));bounded(object(current),setSchema);}catch(e){setMessage(String(e));}}}>Add or replace template field</button></fieldset>
 <label>Metadata template JSON<textarea aria-label="Metadata template JSON" value={schema} onChange={e=>bounded(e.target.value,setSchema)}/></label><button disabled={disabled} onClick={()=>void run('new-template')}>Save as new template</button><button disabled={disabled||!template} onClick={()=>void run('save-template')}>Save template revision</button><button disabled={disabled||!template} onClick={()=>void run('retire-template')}>Retire metadata template</button>
 </details>}
 {road&&<p>Templates are optional. Exact values and template definitions stay pinned to this saved section revision.</p>}
 {busy&&<button onClick={stop}>Cancel metadata request</button>}{uncertain&&<button disabled={locked||busy} onClick={()=>void run('retry')}>Retry same metadata operation</button>}
 <p role="status" aria-label="Metadata status">{message}</p>{comparison&&<pre aria-label="Metadata comparison">Revision {comparison.revision}: {comparison.document_json}</pre>}
 {history.items.length>0&&<div aria-label="Metadata history"><ol>{history.items.map(x=><li key={x.revision}>Revision {x.revision} · {x.lifecycle} · {x.recorded_at} · {x.reason} <button disabled={disabled} onClick={()=>void run('revision:'+x.revision)}>Inspect metadata revision {x.revision}</button></li>)}</ol>{history.next_before&&<button disabled={disabled} onClick={()=>void run('history',true)}>Older metadata history</button>}</div>}
 {historical&&<pre aria-label="Historical metadata snapshot">{historical.document_json}{historical.template_json?'\nTemplate: '+historical.template_json:''}</pre>}
 </section>;
}
