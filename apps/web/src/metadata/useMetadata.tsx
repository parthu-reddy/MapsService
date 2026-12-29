import {useEffect,useRef,useState} from 'react';
import {usePrivateScope} from '../Session';
import {discardsAccountWork,type PrivateClearReason} from '../session-controller';
import {StudioResources} from '../areas/resources';
import {fit} from '../json-members';
import {page,request as metadataRequest,setField,snapshot,type Operation,type Snapshot} from './client';
import {MetadataView} from './MetadataView';
import {attributeValues,checkChosenTemplate,checkCommitted,checkHistory,checkPinnedTemplate,checkReceipt,definitionOf,discardedMessage,draftFrom,editorCommand,failureMessage,failureOf,NEW_SCHEMA,replacesDraft,savedMessage,SELECT_SUBJECT,withFieldInput,withTemplate,withTemplateField,type History,type Subject,type Template} from './editor-rules';
type Input={area:Subject|null;open:boolean;locked:boolean;kind?:'custom_area'|'road_section'};
/** The editor's state and effects. MetadataView draws it; editor-rules decides. */
export function useMetadataEditor({area,open,locked,kind='custom_area'}:Input){
 const road=kind==='road_section',collection=road?'sections':'areas',namespace=road?'road-metadata':'metadata';
 const request=(path:string,signal:AbortSignal,op?:Operation)=>metadataRequest(path,signal,op,namespace,op?sessionController.mutationProof():undefined);
 const subjectKey=area?area.id+':'+area.revision:null;
 const [subject,setSubject]=useState<Subject|null>(null),[attributes,setAttributes]=useState('{}'),[from,setFrom]=useState(''),[to,setTo]=useState(''),[sources,setSources]=useState('[]'),[reason,setReason]=useState(''),[message,setMessage]=useState(SELECT_SUBJECT);
 const [head,setHead]=useState<Snapshot|null>(null),[comparison,setComparison]=useState<Snapshot|null>(null),[records,setRecords]=useState<ReturnType<typeof page>>({items:[]}),[selected,setSelected]=useState(''),[busy,setBusy]=useState(false),[uncertain,setUncertain]=useState(false),[history,setHistory]=useState<History>({items:[]}),[historical,setHistorical]=useState<Snapshot|null>(null);
 const [templates,setTemplates]=useState<ReturnType<typeof page>>({items:[]}),[template,setTemplate]=useState<Template|null>(null),[templateChoice,setTemplateChoice]=useState(''),[useTemplate,setUseTemplate]=useState(false),[schema,setSchema]=useState(NEW_SCHEMA);
 const [fieldEdits,setFieldEdits]=useState<Map<string,string>>(new Map());
 const [fieldKey,setFieldKey]=useState(''),[fieldType,setFieldType]=useState('text'),[fieldLabel,setFieldLabel]=useState(''),[fieldUnit,setFieldUnit]=useState(''),[enumValues,setEnumValues]=useState('new,review'),[required,setRequired]=useState(false),[nullable,setNullable]=useState(false);
 const generation=useRef(0),version=useRef(0),pending=useRef<Operation|null>(null),work=useRef(new StudioResources()),running=useRef(false),latest=useRef({area,locked});latest.current={area,locked};
 const lastArea=useRef(subjectKey),recordTarget=useRef<{id:string;etag:string}|null>(null);
 const [privateHidden,setPrivateHidden]=useState(false),draftOwner=useRef<string|null>(null);
 function discardAccountDraft(){
  generation.current++;work.current.cancelRequest();running.current=false;setBusy(false);clearProtected();setPrivateHidden(true);
  pending.current=null;recordTarget.current=null;draftOwner.current=null;setUncertain(false);setSubject(null);setSelected('');setAttributes('{}');setFrom('');setTo('');setSources('[]');setReason('');setTemplate(null);setTemplateChoice('');setUseTemplate(false);setSchema(NEW_SCHEMA);setFieldEdits(new Map());setFieldKey('');setFieldType('text');setFieldLabel('');setFieldUnit('');setEnumValues('new,review');setRequired(false);setNullable(false);version.current++;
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
  if(template)checkPinnedTemplate(await request(`templates/${template.id}/${template.revision}`,signal),template);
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
   setPrivateHidden(false);setMessage(subject?'Metadata draft reopened after checking current access.':SELECT_SUBJECT);
  }catch{console.info(JSON.stringify({operation:'private_projection',stage:'reopen',projection:'metadata_editor',run_id:run,elapsed_ms:Math.max(0,Math.round(performance.now()-started)),error_kind:token!==generation.current?'cancelled':'access_unavailable'}));if(token===generation.current)setMessage('Metadata access could not be verified. The editor remains hidden.');}
  finally{if(token===generation.current)setBusy(false);}
 }
 function stop(){generation.current++;running.current=false;work.current.cancelRequest();setBusy(false);if(pending.current){setUncertain(true);setMessage('Metadata outcome unknown. Retry the same operation. Draft retained.');}}
 useEffect(()=>{if(!open)stop();return()=>{generation.current++;work.current.dispose();};},[open]);
 useEffect(()=>{if(lastArea.current!==subjectKey){stop();lastArea.current=subjectKey;setRecords({items:[]});setComparison(null);setHistory({items:[]});setHistorical(null);setHead(null);setSelected('');}},[subjectKey]);
 function edit(update:()=>void){draftOwner.current=sessionController.getSnapshot().session?.subject??null;version.current++;update();}
 function bounded(value:string,put:(v:string)=>void,limit=65536){if(fit(value,limit))edit(()=>put(value));else setMessage('PAYLOAD_TOO_LARGE · Draft retained.');}
 function load(value:Snapshot){setFieldEdits(new Map());const d=draftFrom(value);setSubject(d.subject);setAttributes(d.attributes);setFrom(d.from);setTo(d.to);setSources(d.sources);setUseTemplate(d.useTemplate);setTemplate(d.template);version.current++;}
 function clearProtected(){setHead(null);setComparison(null);setHistory({items:[]});setHistorical(null);setRecords({items:[]});setTemplates({items:[]});}
 async function run(kind:string,more=false){
   if(privateHidden||running.current||latest.current.locked)return;if(draftOwner.current&&draftOwner.current!==sessionController.getSnapshot().session?.subject){discardAccountDraft();return;}draftOwner.current=sessionController.getSnapshot().session?.subject??null;const token=++generation.current,started=version.current;const lease=work.current.request(),began=performance.now(),runID=crypto.randomUUID();let reading=false;running.current=true;setBusy(true);setMessage('Checking metadata…');
  const current=()=>token===generation.current;
  try{
   if(kind==='records'){if(!area)throw Error(road?'Select a saved road section.':'Select a saved area.');reading=true;const p=page(await request(collection+'/'+area.id+(more?'?after='+records.next_after:''),lease.signal));if(current()){setRecords(p);setMessage('Choose a metadata record. Loading replaces the metadata draft.');}return;}
   if(kind==='templates'){reading=true;const p=page(await request('templates'+(more?'?after='+templates.next_after:''),lease.signal));if(current()){setTemplates(p);setMessage('Choose an optional template.');}return;}
   if(kind==='load-template'){const item=templates.items.find(x=>x.id===templateChoice);if(!item)throw Error('Choose a template.');reading=true;const v=await request(`templates/${item.id}/${item.revision}`,lease.signal);checkChosenTemplate(v,item);if(current()){if(version.current===started){setTemplate(v);setSchema(v.document_json);setUseTemplate(true);version.current++;setMessage('Pinned template loaded. Existing attributes retained.');}else setMessage('Template response superseded. Draft retained.');}return;}
   if(kind==='load'||kind==='compare'){if(!selected)throw Error('Choose a record.');reading=true;const v=await snapshot(await request('records/'+selected,lease.signal));if(v.id!==selected)throw Error('Metadata identity mismatch');if(current()){if(kind==='compare'||started!==version.current||latest.current.locked){setComparison(v);setMessage('Latest revision shown for comparison. Draft retained.');}else{setHead(v);recordTarget.current={id:v.id,etag:v.etag};load(v);setHistory({items:[]});setHistorical(null);setComparison(null);setMessage('Loaded metadata revision '+v.revision+'.');}}return;}
   if(kind==='history'){if(!head)throw Error('Load a record.');reading=true;const v=await request(`records/${head.id}/history`+(more?'?before='+history.next_before:''),lease.signal);checkHistory(v);if(current()){setHistory(v);setMessage('Immutable metadata history.');}return;}
   if(kind.startsWith('revision:')){if(!head)throw Error('Load a record.');reading=true;const v=await snapshot(await request(`records/${head.id}/${kind.split(':')[1]}`,lease.signal));if(v.id!==head.id||v.revision!==Number(kind.split(':')[1]))throw Error('Metadata identity mismatch');if(current()){setHistorical(v);setMessage('Historical snapshot shown. Draft retained.');}return;}
   if(kind==='public'){if(!head)throw Error('Load a record.');reading=true;const v=await snapshot(await request('public/'+head.id,lease.signal));if(v.id!==head.id)throw Error('Metadata identity mismatch');if(current()){setComparison(v);setMessage('Current effective published projection.');}return;}
   let op=pending.current;
   if(kind!=='retry'){
    if(op)throw Error('Resolve the pending operation first.');
    op=editorCommand(kind,{subject,target:recordTarget.current,head,definition,fieldEdits,useTemplate,template,schema,attributes,from,to,sources,reason,version:version.current});
    pending.current=op;
   }
   if(!op)throw Error('No pending operation.');const receipt=await request(op.path,lease.signal,op);
   checkReceipt(op,receipt);
   reading=true;const v=op.kind==='record'?await snapshot(await request('records/'+receipt.resource_id,lease.signal)):await request(`templates/${receipt.resource_id}/${receipt.revision}`,lease.signal);
   if(!current())return;
   checkCommitted(op,v,receipt);
   pending.current=null;setUncertain(false);
   if(op.kind==='record'){setHead(v);recordTarget.current={id:v.id,etag:v.etag};setSelected(v.id);setComparison(null);if(replacesDraft(op,version.current,latest.current.locked))load(v);setMessage(savedMessage(op,receipt.revision,version.current));}
   else{setTemplate(v);setTemplateChoice(v.id);setTemplates(p=>({items:withTemplate(p.items,v)}));if(op.version===version.current){setSchema(v.document_json);setUseTemplate(true);}setMessage(savedMessage(op,receipt.revision,version.current));}
  }catch(e){if(current()){
   const failure=failureOf(e,reading,lease.signal.aborted);
   console.info(JSON.stringify({operation:'private_projection',projection:'metadata_editor',stage:reading?'read':'mutation',action:kind.startsWith('revision:')?'revision':kind,run_id:runID,elapsed_ms:Math.max(0,Math.round(performance.now()-began)),error_kind:failure.errorKind}));
   if(failure.hides){
    // A denied read-after-write cannot prove that the command did not commit.
    // Keep its retry identity only in hidden same-account memory.
    if(pending.current)setUncertain(true);
    sessionController.clear('Private metadata is hidden because current access could not be verified.','authority_unavailable');return;
   }
   if(failure.refused){pending.current=null;setUncertain(false);}
   if(pending.current)setUncertain(true);
   setMessage(failureMessage(e,!!pending.current));
  }}
  finally{lease.finish();if(current()){running.current=false;setBusy(false);}}
 }
 const definition=definitionOf(useTemplate,template),values=attributeValues(attributes);
 const disabled=locked||busy||uncertain;
 function discardRetained(){const uncertain=!!pending.current;discardAccountDraft();setMessage(discardedMessage(uncertain));console.info(JSON.stringify({operation:'private_projection',projection:'metadata_editor',stage:'discard_pending',run_id:crypto.randomUUID(),elapsed_ms:0,error_kind:uncertain?'outcome_unknown':'local_draft_discarded'}));}
 function startRecord(){edit(()=>{setSubject(area?{...area,kind}:null);setHead(null);recordTarget.current=null;setSelected('');setAttributes('{}');setFieldEdits(new Map());setFrom('');setTo('');setSources('[]');setComparison(null);setHistory({items:[]});setHistorical(null);});setMessage('New private metadata draft.');}
 function editAttributes(value:string){setFieldEdits(new Map());bounded(value,setAttributes);}
 const changeField=(key:string,value:string|undefined)=>{setFieldEdits(previous=>{const next=new Map(previous);next.delete(key);return next;});try{edit(()=>setAttributes(setField(attributes,key,value)));}catch(e){setMessage(String(e));}};
 function typeField(key:string,type:string,input:string){version.current++;setFieldEdits(previous=>new Map(previous).set(key,input));try{setAttributes(withFieldInput(attributes,key,type,input));}catch{setMessage('Complete the JSON value for '+key+' before saving.');}}
 function addTemplateField(){try{bounded(withTemplateField(schema,{key:fieldKey,type:fieldType,label:fieldLabel,unit:fieldUnit,values:enumValues,required,nullable}),setSchema);}catch(e){setMessage(String(e));}}
 return {area,open,locked,road,sessionController,privateHidden,message,busy,uncertain,disabled,subject,attributes,from,to,sources,reason,head,comparison,records,selected,history,historical,templates,template,templateChoice,useTemplate,schema,definition,values,fieldEdits,fieldKey,fieldType,fieldLabel,fieldUnit,enumValues,required,nullable,pending,
  reopen,discardRetained,startRecord,run,stop,edit,bounded,changeField,typeField,editAttributes,addTemplateField,
  setSelected,setComparison,setFrom,setTo,setSources,setReason,setSchema,setTemplateChoice,setUseTemplate,setFieldKey,setFieldType,setFieldLabel,setFieldUnit,setEnumValues,setRequired,setNullable};
}
export function useMetadata(input:Input){return <MetadataView editor={useMetadataEditor(input)}/>;}
