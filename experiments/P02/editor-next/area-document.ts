// Isolated editor feasibility candidate. IDs are revision data, not array
// positions or mutable drawing-library properties. This is not server storage.
import type {Feature, Polygon, MultiPolygon, Position} from 'geojson';
import {splitForEditor, composeAfterEdit, type RingDraft} from '../ring-composition.ts';
import {validatePreviewTopology} from './topology.ts';

export type AreaFeature = Feature<Polygon | MultiPolygon>;
export type PartIdentity = {id:string; outerRingId:string; holeRingIds:string[]};
export type AreaRevision = {schemaVersion:1; revision:number; feature:AreaFeature; parts:PartIdentity[]};
const uuid=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
export const HISTORY_LIMIT=100;

function jsonValue(value:unknown, seen=new Set<object>(), depth=0):void {
  if(depth>32)throw new Error('Preview JSON nesting limit exceeded');
  if(value===null || typeof value==='string' || typeof value==='boolean')return;
  if(typeof value==='number' && Number.isFinite(value))return;
  if(typeof value!=='object' || seen.has(value as object))throw new Error('Expected finite acyclic JSON values');
  if(!Array.isArray(value) && Object.getPrototypeOf(value)!==Object.prototype && Object.getPrototypeOf(value)!==null)throw new Error('Expected plain JSON object');
  seen.add(value as object);
  for(const item of Object.values(value as object))jsonValue(item,seen,depth+1);
  seen.delete(value as object);
}
function partsOf(f:AreaFeature):Position[][][]{return f.geometry.type==='Polygon'?[f.geometry.coordinates]:f.geometry.coordinates;}
function validate(value:AreaRevision):void {
  jsonValue(value);
  if(value.schemaVersion!==1 || !Number.isSafeInteger(value.revision) || value.revision<0)throw new Error('Invalid revision envelope');
  if(value.feature?.type!=='Feature' || !['string','number'].includes(typeof value.feature.id))throw new Error('Stable feature identity required');
  // Existing adapter performs dimensionality, coordinate and closure checks.
  splitForEditor(value.feature);
  const coords=partsOf(value.feature);
  if(!Array.isArray(value.parts) || value.parts.length!==coords.length)throw new Error('Part identity count mismatch');
  const ids=new Set<string>();
  value.parts.forEach((part,i)=>{
    if(!part || !Array.isArray(part.holeRingIds) || part.holeRingIds.length!==coords[i].length-1)throw new Error('Ring identity count mismatch');
    for(const id of [part.id,part.outerRingId,...part.holeRingIds]){
      if(typeof id!=='string' || !uuid.test(id) || ids.has(id))throw new Error('Invalid or duplicate component identity');
      ids.add(id);
    }
  });
  validatePreviewTopology(value.feature);
}
function identity(rings:number):PartIdentity{return {id:crypto.randomUUID(),outerRingId:crypto.randomUUID(),holeRingIds:Array.from({length:rings-1},()=>crypto.randomUUID())};}
function newRing(feature:Feature<Polygon>):Position[]{
  if(feature?.geometry?.type!=='Polygon' || feature.geometry.coordinates.length!==1)throw new Error('Draw exactly one simple ring');
  splitForEditor(feature);
  return structuredClone(feature.geometry.coordinates[0]);
}

export class AreaDocument {
  #state:AreaRevision;
  #undo:AreaRevision[]=[];
  #redo:AreaRevision[]=[];
  private constructor(value:AreaRevision){validate(value);this.#state=structuredClone(value);}
  static create(feature:AreaFeature):AreaDocument {
    // Validate shape before enumerating parts, including malformed JS callers.
    splitForEditor(feature);
    return new AreaDocument({schemaVersion:1,revision:0,feature,parts:partsOf(feature).map(p=>identity(p.length))});
  }
  static restore(serialized:string):AreaDocument{return new AreaDocument(JSON.parse(serialized));}
  get value():AreaRevision{return structuredClone(this.#state);}
  get history():{undo:number;redo:number}{return {undo:this.#undo.length,redo:this.#redo.length};}
  serialize():string{return JSON.stringify(this.#state);}
  draft():RingDraft {
    const draft=splitForEditor(this.#state.feature);
    for(let i=0;i<draft.bindings.length;i++){
      const b=draft.bindings[i],p=this.#state.parts[b.partIndex];
      b.partId=p.id;b.id=b.role==='outer'?p.outerRingId:p.holeRingIds[b.ringIndex-1];
      draft.editorFeatures[i].id=b.id;
      draft.editorFeatures[i].properties.partId=p.id;
    }
    return draft;
  }
  #commit(expectedRevision:number, edit:(next:AreaRevision)=>void):boolean {
    if(expectedRevision!==this.#state.revision)throw new Error('Stale editor revision');
    const next=structuredClone(this.#state);edit(next);validate(next);
    if(JSON.stringify(next)===JSON.stringify(this.#state))return false;
    if(next.revision>=Number.MAX_SAFE_INTEGER)throw new Error('Revision limit reached');
    next.revision++;
    this.#undo.push(this.#state);if(this.#undo.length>HISTORY_LIMIT)this.#undo.shift();
    this.#redo=[];this.#state=next;return true;
  }
  replaceEditor(features:Feature<Polygon>[], expectedRevision=this.#state.revision):boolean {
    return this.#commit(expectedRevision,next=>{next.feature=composeAfterEdit(this.draft(),features);});
  }
  addHole(partId:string, ring:Feature<Polygon>, expectedRevision=this.#state.revision):boolean {
    return this.#commit(expectedRevision,next=>{
      const i=next.parts.findIndex(p=>p.id===partId);if(i<0)throw new Error('Unknown target part');
      partsOf(next.feature)[i].push(newRing(ring));next.parts[i].holeRingIds.push(crypto.randomUUID());
    });
  }
  addPart(ring:Feature<Polygon>, expectedRevision=this.#state.revision):boolean {
    return this.#commit(expectedRevision,next=>{
      next.feature.geometry={type:'MultiPolygon',coordinates:[...partsOf(next.feature),[newRing(ring)]]};
      next.parts.push(identity(1));
    });
  }
  removeRing(ringId:string, expectedRevision=this.#state.revision):boolean {
    return this.#commit(expectedRevision,next=>{
      const i=next.parts.findIndex(p=>p.outerRingId===ringId || p.holeRingIds.includes(ringId));
      if(i<0)throw new Error('Unknown ring identity');
      const p=next.parts[i],coords=partsOf(next.feature);
      if(p.outerRingId===ringId){
        if(next.parts.length===1)throw new Error('Cannot remove the last part');
        coords.splice(i,1);next.parts.splice(i,1);
        // A MultiPolygon keeps its kind even when one part remains.
        next.feature.geometry={type:'MultiPolygon',coordinates:coords};
      }else{const j=p.holeRingIds.indexOf(ringId);coords[i].splice(j+1,1);p.holeRingIds.splice(j,1);}
    });
  }
  #travel(source:AreaRevision[],destination:AreaRevision[]):boolean {
    if(!source.length)return false;
    if(this.#state.revision>=Number.MAX_SAFE_INTEGER)throw new Error('Revision limit reached');
    const target=structuredClone(source[source.length-1]);target.revision=this.#state.revision+1;validate(target);
    source.pop();destination.push(this.#state);this.#state=target;return true;
  }
  undo():boolean{return this.#travel(this.#undo,this.#redo);}
  redo():boolean{return this.#travel(this.#redo,this.#undo);}
}
