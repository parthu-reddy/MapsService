/** Decisions of the area studio: what a key or a drawing does to the draft, what an access change discards, and the texts about it. No React and no renderer. */
import type {TransformStyleFunction} from 'maplibre-gl';
import type {Feature,Polygon,Position} from 'geojson';
import type {PrivateClearReason} from '../session-controller';
import {AreaDocument,type AreaFeature,type AreaRevision} from './document';
import {metadataJSON,type AreaInput,type Result} from './model';

export const UNTITLED='Untitled area',EMPTY_METADATA='{"attributes":{}}';

/** A style switch keeps the drawing and canonical layers, which the new style does not hold. */
export const preserveDrawing:TransformStyleFunction=(previous,next)=>{
 if(!previous)return next;
 const owns=(id:string)=>id.startsWith('area-draw-')||id==='area-canonical'||id==='area-repair';
 return {...next,sources:{...next.sources,...Object.fromEntries(Object.entries(previous.sources).filter(([id])=>owns(id)))},layers:[...next.layers,...previous.layers.filter(l=>'source'in l&&typeof l.source==='string'&&owns(l.source))]};
};

export type Drawing={kind:'new'|'part'|'hole';part:string;revision:number};
/** The draft after a completed ring: a new document, or the same one with the ring added. */
export function withDrawnRing(doc:AreaDocument|null,operation:Drawing,captured:Feature<Polygon>|undefined):AreaDocument{
 if(!captured)throw Error('No completed ring');
 if(operation.kind==='new')return AreaDocument.create({...captured,id:crypto.randomUUID(),properties:{}});
 if(operation.kind==='part')doc!.addPart(captured,operation.revision);else doc!.addHole(operation.part,captured,operation.revision);
 return doc!;
}
/** A server or saved result as the parts of a draft: its shape as a new feature, its other fields and their exact text. */
export function draftFrom(value:Result){
 const feature:AreaFeature={type:'Feature',id:crypto.randomUUID(),properties:{},geometry:value.document.geometry};
 const {geometry:_,...fields}=value.document;
 return {feature,fields:fields as Omit<AreaInput,'geometry'>,raw:value.metadata_json};
}

export type KeyPress={key:string;ctrlKey:boolean;metaKey:boolean;shiftKey:boolean};
/** `typing` keeps the browser's own undo inside a text field. */
export function studioShortcut(e:KeyPress,drawing:boolean,typing:boolean):'cancel'|'undo'|'redo'|null{
 if(e.key==='Escape'&&drawing)return 'cancel';
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'&&!typing)return e.shiftKey?'redo':'undo';
 return null;
}
/** Where Tab goes when it would leave the dialog; null while the browser's own order stays inside. */
export function tabWrap<T>(controls:T[],active:T|null,inside:boolean,backwards:boolean):{to:T|undefined}|null{
 const first=controls[0],last=controls.at(-1);
 if(first&&((backwards?active===first:active===last)||!inside))return {to:backwards?last:first};
 return null;
}

/**
 * What an access change does to the studio. A draft that came from a saved area, or any draft when the account
 * changes, is discarded. A local draft stays; in Maps identity mode its server answers do not.
 */
export function clearedBy(reason:PrivateClearReason,fromSaved:boolean,identity:boolean):'discard'|'forget-answers'|'keep'{
 if(reason==='account_changed'||fromSaved)return 'discard';
 return identity?'forget-answers':'keep';
}
export function clearedMessage(reason:PrivateClearReason){return reason==='account_changed'?'Previous account draft discarded.':'Private saved draft cleared after access changed.';}

/** The ring, part and vertex choices after the draft changed: a choice that no longer exists falls back to the first. */
export function keptSelection(bindings:{id:string}[],parts:{id:string}[],ring:string,part:string,points:number){
 return {
  ring:bindings.some(b=>b.id===ring)?undefined:bindings[0].id,
  part:parts.some(p=>p.id===part)?undefined:parts[0].id,
  lastVertex:(bindings.some(b=>b.id===ring)?points:1)-1,
 };
}
/** The typed coordinate, or null while a box is empty. */
export function typedPosition(lon:string,lat:string):Position|null{return !lon.trim()||!lat.trim()?null:[Number(lon),Number(lat)];}

export function areaCounts(state:AreaRevision|undefined){return state?`${state.feature.geometry.type} · ${state.parts.length} parts · ${state.parts.reduce((n,p)=>n+p.holeRingIds.length,0)} holes · draft ${state.revision}`:'No geometry yet';}
export function draftText(state:AreaRevision|undefined,name:string,raw:string){return state?JSON.stringify(state).slice(0,-1)+',"metadata":'+metadataJSON(name,raw)+'}':'null';}
export function candidateText(value:Result){return `Candidate: ${value.document.geometry.type}; ${value.summary?`${value.summary.parts} parts, ${value.summary.holes} holes, ${value.summary.area_m2} m²`:'geometry and metadata shown below'}. Draft remains unchanged.`;}
