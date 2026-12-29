/** Decisions of the metadata editor: what a command is, whether an answer is the one asked for, and what a failure means. No React. */
import {fit,members,object} from '../json-members';
import {document,Failure,setField,uuid,type Definition,type Field,type Operation,type Snapshot} from './client';

export type Subject={id:string;revision:number;kind?:'custom_area'|'road_section'};export type Template={id:string;revision:number;etag:string;document_json:string};
export type History={items:{revision:number;lifecycle:string;recorded_at:string;reason:string}[];next_before?:number};
export type ListedRecords={items:{id:string;revision:number}[]};
export const SELECT_SUBJECT='Select a saved subject, then start a metadata record.';
export const NEW_SCHEMA='{"schema_version":1,"name":"Inspection","additional_fields":true,"fields":{}}';

export const templateTag=(id:string,revision:number)=>`"metadata:${id}:${revision}"`;
const templateText=(value:any)=>typeof value==='string'&&fit(value);
/** A pinned template read again before a hidden draft reopens: the same revision, still well formed. */
export function checkPinnedTemplate(value:any,pinned:{id:string;revision:number}){
 if(value?.id!==pinned.id||value?.revision!==pinned.revision||value.etag!==templateTag(pinned.id,pinned.revision)||!templateText(value.document_json))throw Error('Invalid template.');
 members(value.document_json);
}
export function checkChosenTemplate(value:any,item:{id:string;revision:number}){if(value.id!==item.id||value.revision!==item.revision||!templateText(value.document_json))throw Error('Invalid template.');}
export function checkHistory(value:any){if(!Array.isArray(value.items)||value.items.length>20||value.items.some((x:any)=>!Number.isSafeInteger(x.revision)||typeof x.reason!=='string'))throw Error('Invalid metadata history.');}

/** The draft fields a saved snapshot fills in. */
export function draftFrom(value:Snapshot){
 const m=members(value.document_json),d=JSON.parse(value.document_json);
 const template:Template|null=d.template&&value.template_json?{...d.template,etag:templateTag(d.template.id,d.template.revision),document_json:value.template_json}:null;
 return {subject:{id:d.subject_id,revision:Number(d.subject_revision),kind:d.subject_kind} as Subject,attributes:m.get('attributes')!,from:(d.valid_from??'') as string,to:(d.valid_to??'') as string,sources:m.get('sources')??'[]',useTemplate:!!d.template,template};
}

export type CommandState={
 subject:Subject|null;target:{id:string;etag:string}|null;head:Snapshot|null;definition:Definition|null;fieldEdits:Map<string,string>;
 useTemplate:boolean;template:Template|null;schema:string;attributes:string;from:string;to:string;sources:string;reason:string;version:number;
};
/** The request a button asks for. It throws where the draft cannot be sent, so nothing becomes pending. */
export function editorCommand(kind:string,s:CommandState):Operation{
 const {subject,target,head,template,useTemplate,reason,version,schema}=s;
 if(kind==='save'){
  // A structured field still holding unfinished text is not in the attributes yet.
  for(const [key,text] of s.fieldEdits){const f=s.definition?.fields[key];if(f&&['number','json','boolean'].includes(f.type))JSON.parse(text);}
  if(!subject)throw Error('Start a metadata record.');
  const op:Operation={kind:'record',path:target?'records/'+target.id:'records',method:target?'PUT':'POST',key:crypto.randomUUID(),etag:target?.etag,reason,body:document(subject,s.attributes,useTemplate&&template?{id:template.id,revision:template.revision}:null,s.from,s.to,s.sources),version};
  if(useTemplate&&!template)throw Error('Load an optional template first.');
  return op;
 }
 if(kind==='publish'||kind==='withdraw'){if(!head)throw Error('Save a record first.');return {kind:'record',path:`records/${head.id}/${kind}`,method:'POST',key:crypto.randomUUID(),etag:head.etag,reason,body:'{}',version};}
 if(kind==='save-template'||kind==='new-template'||kind==='retire-template'){members(schema);return {kind:'template',path:kind==='new-template'||!template?'templates':`templates/${template.id}`+(kind==='retire-template'?'/retire':''),method:kind==='retire-template'||kind==='new-template'||!template?'POST':'PUT',key:crypto.randomUUID(),etag:kind==='new-template'?undefined:template?.etag,body:schema,version};}
 throw Error('Unknown operation.');
}

export function checkReceipt(op:Operation,receipt:any){
 const expectedID=op.path.split('/')[1],expectedRevision=op.etag?Number(op.etag.split(':').at(-1)!.slice(0,-1))+1:1;
 if(!uuid.test(receipt.resource_id)||receipt.revision!==expectedRevision||expectedID&&receipt.resource_id!==expectedID||typeof receipt.event_id!=='string')throw Error('Invalid metadata acknowledgement.');
}
/** The read after a write must show what was acknowledged. A record may already be newer; a template revision may not. */
export function checkCommitted(op:Operation,v:any,receipt:{resource_id:string;revision:number}){
 if(op.kind==='template'&&(!uuid.test(v?.id)||v.id!==receipt.resource_id||v.revision!==receipt.revision||v.etag!==templateTag(v.id,v.revision)||!templateText(v.document_json)))throw Error('Invalid committed template.');
 if(op.kind==='record'&&(v.id!==receipt.resource_id||v.revision<receipt.revision))throw Error('Invalid committed metadata revision.');
}
/** A committed record replaces the draft only after a write of the document itself, and only if nothing was typed since. */
export function replacesDraft(op:Operation,version:number,locked:boolean){return (op.path==='records'||op.method==='PUT')&&op.version===version&&!locked;}
export function savedMessage(op:Operation,revision:number,version:number){
 if(op.kind==='record')return 'Saved metadata revision '+revision+'.'+(op.version!==version?' Current draft retained.':'');
 return op.path.endsWith('/retire')?'Template retired. Historical definitions retained.':'Saved template revision '+revision+'.';
}
/** The saved or retired template goes to the head of the list, which stays one page long. */
export function withTemplate<T extends {id:string;revision:number}>(items:T[],v:{id:string;revision:number}){return [{id:v.id,revision:v.revision},...items.filter(i=>i.id!==v.id)].slice(0,20);}

export function failureOf(e:unknown,reading:boolean,aborted:boolean){
 const status=e instanceof Failure?e.status:0,denied=[401,403,404].includes(status);
 return {
  errorKind:aborted?'cancelled':denied?'access_denied':'operation_unavailable',
  // A read that fails, or a refusal, means access cannot be shown to hold: everything private is hidden.
  hides:reading||denied,
  // A client error says the command was not applied, so it need not be retried.
  refused:status>=400&&status<500,
 };
}
export function failureMessage(e:unknown,pending:boolean){return pending?'Metadata outcome unknown. Retry the same operation. Draft retained. '+String(e):String(e)+' · Draft retained.';}
export function discardedMessage(uncertain:boolean){return uncertain?'Retained metadata work discarded from this tab. Its server outcome remains unknown. Check access before starting again.':'Retained metadata draft discarded from this tab. Check access before starting again.';}

export function recordOptions(records:ListedRecords,head:Snapshot|null){return [...records.items,...(head&&!records.items.some(x=>x.id===head.id)?[head]:[])];}
export function definitionOf(useTemplate:boolean,template:Template|null):Definition|null{try{if(useTemplate&&template)return JSON.parse(template.document_json);}catch{/* server owns validation */}return null;}
export function attributeValues(attributes:string){try{return members(attributes);}catch{return new Map<string,string>();/* retain invalid raw editing */}}
/** What a template field's input shows for the raw JSON held in the attributes. */
export function fieldText(type:string,raw:string|undefined){try{return raw===undefined?'':type==='number'||type==='json'?raw:String(JSON.parse(raw)??'');}catch{return '';/* invalid value retained */}}
export function fieldPresence(raw:string|undefined){return raw===undefined?'absent':raw==='null'?'null':'present';}
/** Attributes with a typed field value; throws while structured input is not yet complete JSON. */
export function withFieldInput(attributes:string,key:string,type:string,input:string){return setField(attributes,key,['number','json','boolean'].includes(type)?input:JSON.stringify(input));}
export function withTemplateField(schema:string,input:{key:string;type:string;label:string;unit:string;values:string;required:boolean;nullable:boolean}){
 const current=members(schema),fields=members(current.get('fields')??'{}'),{key,type}=input;if(!key)throw Error('Enter a field key.');
 const f:Field={type,label:input.label||key,required:input.required,nullable:input.nullable};if(type==='number'&&input.unit)f.unit=input.unit;if(type==='enum')f.values=input.values.split(',').map(x=>x.trim());
 fields.set(key,JSON.stringify(f));current.set('fields',object(fields));return object(current);
}
