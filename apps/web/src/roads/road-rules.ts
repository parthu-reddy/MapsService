/** Decisions of the road panel: the spans chosen, the command that is saved, whether an answer is the one asked for, and what a failure means. No React. */
import {clipped,Failure,fraction,percent,selection,uuid,type Catalog,type Edge,type Point,type Selection,type Snapshot,type Span} from './client';

export type Pins={road_id:string;graph_release:string;profile_release:string;catalog_sha256:string};
export type PendingSave={body:string;key:string;owner:string};
/** The road is still the one of the same release and catalogue. */
export function sameCatalog(checked:Catalog,pinned:Pins){return checked.road_id===pinned.road_id&&checked.catalog_sha256===pinned.catalog_sha256&&checked.graph_release===pinned.graph_release&&checked.profile_release===pinned.profile_release;}
export function sameSection(checked:Snapshot,shown:Snapshot){return checked.id===shown.id&&checked.revision===shown.revision;}
/** What a pending save pinned, read back from the exact bytes it sends. */
export function pinnedBy(body:string):Pins{const saved=JSON.parse(body);return {road_id:saved.selection.road_id,graph_release:saved.graph_release,profile_release:saved.profile_release,catalog_sha256:saved.catalog_sha256};}

export function selectionBody(current:Catalog,chosen:Selection){return JSON.stringify({graph_release:current.graph_release,profile_release:current.profile_release,catalog_sha256:current.catalog_sha256,selection:chosen});}
export function checkPreview(v:Snapshot,current:Catalog,chosen:Selection){if(v.binding.catalog_sha256!==current.catalog_sha256||v.binding.graph_release!==current.graph_release||v.binding.profile_release!==current.profile_release||JSON.stringify(v.binding.selection)!==JSON.stringify(chosen))throw Error('Road preview identity mismatch.');}
export function previewMessage(v:Snapshot){return v.binding.state==='matched'?'Selection preview ready. Review its extent, then save.':'Selection requires review. It cannot be used as an approved binding.';}
/** Only an unsaved preview of a loaded road can be saved. */
export function checkSavable(value:Snapshot|null,current:Catalog|null):asserts value is Snapshot{if(!value||!current||value.id)throw Error('Preview the draft first.');}
export function checkReceipt(receipt:any){if(!uuid.test(receipt.resource_id)||receipt.revision!==1||!uuid.test(receipt.event_id))throw Error('Invalid road acknowledgement.');}
export function checkSaved(v:Snapshot,id:string,body:string){const sent=JSON.parse(body);if(v.id!==id||v.revision!==1||JSON.stringify(v.binding.selection)!==JSON.stringify(sent.selection)||v.binding.graph_release!==sent.graph_release||v.binding.profile_release!==sent.profile_release||v.binding.catalog_sha256!==sent.catalog_sha256)throw Error('Saved selection differs from its acknowledgement.');}

export function failureOf(e:unknown,aborted:boolean){
 const status=e instanceof Failure?e.status:0,denied=[401,403,404].includes(status);
 return {errorKind:aborted?'cancelled':denied?'access_denied':'request_unavailable',denied,
  // A client error says the save was not applied, so it need not be retried.
  refused:status>=400&&status<500};
}
export function failureMessage(e:unknown,aborted:boolean,pending:boolean){
 if(pending)return 'Save outcome unknown. Retry the same save to check it safely.';
 return (aborted?'Request cancelled or timed out.':e instanceof Error?e.message:'Road selection unavailable.')+' Draft retained.';
}

/** A directed edge starts as its whole length, in the direction it runs. */
export function edgeRange(edge:Edge):{from:string;to:string}{return edge.forward?{from:'0',to:'100'}:{from:'100',to:'0'};}
/** Every physical segment once, in the direction of the first edge that covers it. */
export function wholeRoad(edges:Edge[]):Span[]{const seen=new Set<string>();return edges.filter(e=>{if(seen.has(e.segment_id))return false;seen.add(e.segment_id);return true;}).map(e=>({edge_id:e.edge_id,from_ppm:e.forward?0:1000000,to_ppm:e.forward?1000000:0}));}
/** The spans after the typed edge and percentages are added; a point replaces them. Throws if the result is not selectable. */
export function withSpan(current:Catalog|null,spans:Span[],input:{edge_id:string;scope:string;direction:string;from:string;to:string}):Span[]{
 if(!current)throw Error('Load a road.');const {edge_id,scope,direction,from,to}=input,span={edge_id,from_ppm:fraction(from),to_ppm:scope==='point'?fraction(from):fraction(to)};
 const next=scope==='point'?[span]:[...spans,span];selection(current,next,scope,direction);return next;
}
export function pointSpan(edge_id:string,n:number){return {spans:[{edge_id,from_ppm:n,to_ppm:n}],from:percent(n),to:percent(n)};}

export function sectionFeatures(v:Snapshot|null):GeoJSON.FeatureCollection{return {type:'FeatureCollection',features:v?v.binding.bindings.map(b=>{const p=clipped(b.edge,b.from_ppm,b.to_ppm);return {type:'Feature',properties:{state:v.binding.state},geometry:p.length===1?{type:'Point',coordinates:p[0]}:{type:'LineString',coordinates:p}};}):[]};}
export function sectionPoints(v:Snapshot):Point[]{return v.binding.bindings.flatMap(b=>clipped(b.edge,b.from_ppm,b.to_ppm));}
export function bounds(points:Point[]):[Point,Point]{return [[Math.min(...points.map(p=>p[0])),Math.min(...points.map(p=>p[1]))],[Math.max(...points.map(p=>p[0])),Math.max(...points.map(p=>p[1]))]];}
export function edgeFeature(edge:Edge,road:Catalog):GeoJSON.Feature{return {type:'Feature',properties:{edge_id:edge.edge_id,road_id:road.road_id,catalog_sha256:road.catalog_sha256},geometry:{type:'LineString',coordinates:edge.shape??edge.geometry}};}
/** A click counts only on the loaded edge of the loaded catalogue, never on another road drawn there. */
export function hitsEdge(hits:{properties?:Record<string,unknown>|null}[],edge:Edge,road:Catalog){return hits.some(f=>f.properties?.edge_id===edge.edge_id&&f.properties?.road_id===road.road_id&&f.properties?.catalog_sha256===road.catalog_sha256);}
/** The saved, matched section that metadata may be attached to. */
export function metadataSubject(value:Snapshot|null){return value?.id&&value.binding.state==='matched'?{id:value.id,revision:value.revision!}:null;}
