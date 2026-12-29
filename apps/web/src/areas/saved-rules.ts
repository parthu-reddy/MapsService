/** Decisions of the saved areas panel: which command follows, whether an answer is its acknowledgement, and what a failure means. No React. */
import {AreaFailure,type RepairConsent,type SaveOperation,type SavedArea} from './saved';

export type CommandKind='save'|'new'|'archive'|'restore'|'publish'|'withdraw';
export function saveCommand(kind:CommandKind,s:{current:SavedArea|null;getRepair?:()=>RepairConsent|null;getDraft:()=>string;version:number}):SaveOperation{
 const {current,version}=s;
 if(kind==='save'||kind==='new'){
  const repair=s.getRepair?.(),path=kind==='new'||!current?'':'/'+current.id;
  // An accepted repair is saved as the shape before it plus the preview that was shown, so the server repeats the repair.
  return {method:repair?'POST':path?'PUT':'POST',path:repair?path+'/repair':path,key:crypto.randomUUID(),etag:kind==='new'?undefined:current?.etag,body:repair?repair.before:s.getDraft(),version,...(repair?{repairMatch:repair.preview}:{})};
 }
 if(!current)throw Error('Load an area first.');
 return {method:'POST',path:'/'+current.id+'/'+kind,key:crypto.randomUUID(),etag:current.etag,body:'{}',version};
}
export function checkAcknowledged(value:SavedArea,operation:SaveOperation){
 if(value.committed_revision===undefined||value.operation_key!==operation.key||operation.etag&&(value.id!==operation.path.split('/')[1]||value.committed_revision!==Number(operation.etag.split(':').at(-1)!.slice(0,-1))+1))throw Error('Missing save acknowledgement.');
}
/** The committed area replaces the draft only after a write of the draft itself, and only if nothing changed since. */
export function replacesDraft(operation:SaveOperation,version:number,locked:boolean){return (operation.method==='PUT'||operation.path===''||operation.repairMatch!==undefined)&&operation.version===version&&!locked;}
export function savedMessage(operation:SaveOperation,revision:number|undefined,version:number,locked:boolean){return 'Saved revision '+revision+'.'+(operation.version!==version||locked?' Current draft retained.':'');}
/** A selected area read again is no longer what is shown. */
export function selectionChanged(checked:SavedArea,selected:SavedArea){return checked.id!==selected.id||checked.revision!==selected.revision||checked.lifecycle!==selected.lifecycle;}

const denied=(e:unknown)=>e instanceof AreaFailure&&[401,403,404].includes(e.status);
/** The log's word for a private read that failed; `otherwise` names the read. */
export function readErrorKind(e:unknown,aborted:boolean,otherwise:string){return aborted?'cancelled':denied(e)?'access_denied':otherwise;}
export function failureOf(e:unknown,kind:string,readAttempted:boolean,aborted:boolean){
 return {
  stage:kind==='find'?'discovery':readAttempted?'read':'mutation',
  errorKind:kind==='find'&&!readAttempted?'input_rejected':readErrorKind(e,aborted,'operation_unavailable'),
  // A failed read, or a refused command, means access cannot be shown to hold. A preview is public, so its refusal is not.
  hides:readAttempted||kind!=='preview'&&denied(e),
  // A definitive validation or precondition refusal proves that no new mutation happened.
  refused:kind!=='preview'&&e instanceof AreaFailure&&e.status>=400&&e.status<500,
 };
}
export function failureMessage(e:unknown,pending:boolean){return pending?'Save outcome unknown. Retry the same save. Draft retained. '+String(e):String(e)+' · Draft retained.';}

/** The listed areas, with the one on the map added when the page does not hold it. */
export function areaOptions(items:{id:string;revision:number;label?:string;label_truncated?:boolean}[],shown:SavedArea|null):typeof items{return [...items,...(shown&&!items.some(i=>i.id===shown.id)?[{id:shown.id,revision:shown.revision}]:[])];}
export function areaLabel(i:{id:string;revision:number;label?:string;label_truncated?:boolean}){return (i.label?i.label+(i.label_truncated?'…':'')+' · ':'')+i.id+' · revision '+i.revision;}
/** The overlay's features: the area while it is still the one shown and active. */
export function overlayData(area:SavedArea,stillShown:boolean):GeoJSON.FeatureCollection{return {type:'FeatureCollection',features:stillShown&&area.lifecycle==='active'?[{type:'Feature',id:area.id,properties:{revision:area.revision},geometry:area.document.geometry}]:[]};}
export function overlayHolds(data:unknown,area:SavedArea){
 const value=data as GeoJSON.FeatureCollection;
 return typeof data==='object'&&value.type==='FeatureCollection'&&value.features.length===1&&value.features[0].id===area.id&&value.features[0].properties?.revision===area.revision;
}
