import {publicReference} from './model';

/** `at` is a point of the feature that directions can use: its own, or where it was tapped. */
export type Selection={ref:string;layer:string;properties:Record<string,unknown>;release:string;at?:[number,number]};
export type Rendered={sourceLayer?:string;properties:Record<string,unknown>;geometry?:{type:string;coordinates?:unknown}};
/** The ids of the layers that mark the selection begin with this. They never answer a tap and no filter narrows them. */
export const HIGHLIGHT='selected-';
export const SELECTABLE_LAYERS=['roads','pois','buildings','water','land','boundaries','labels'];
export const SHOWN_AT_ONCE=200;

export function selectionOf(feature:Rendered,release:string):Selection|null{
 const ref=publicReference(feature.properties);
 if(!ref)return null;
 const found:Selection={ref,layer:feature.sourceLayer??'',properties:{...feature.properties},release};
 if(feature.geometry?.type==='Point')found.at=feature.geometry.coordinates as [number,number];
 return found;
}
/** The topmost feature that has a public identity; a feature without one can be drawn but not selected. */
export function firstSelection(features:Rendered[],release:string):Selection|null{
 for(const feature of features){const found=selectionOf(feature,release);if(found)return found;}
 return null;
}
/** The remembered feature, only when the map shows the very release it was chosen in. */
export function restoredSelection(features:()=>Rendered[],wanted:{id:string;release:string},release:string):Selection|null{
 if(wanted.release!==release)return null;
 const hit=features().find(feature=>publicReference(feature.properties)===wanted.id);
 return hit?selectionOf(hit,release):null;
}
/** Each visible feature once, by reference. The country map can show thousands, so only the first are listed. */
export function visibleSelections(features:Rendered[],release:string,limited:boolean):{items:Selection[];message:string}{
 const found=new Map<string,Selection>();
 for(const feature of features){const item=selectionOf(feature,release);if(item&&!found.has(item.ref))found.set(item.ref,item);}
 const ordered=[...found.values()].sort((a,b)=>a.ref.localeCompare(b.ref)),cut=limited&&found.size>SHOWN_AT_ONCE;
 return {items:limited?ordered.slice(0,SHOWN_AT_ONCE):ordered,
  message:cut?'Showing the first '+SHOWN_AT_ONCE+' of '+found.size+' visible features. Zoom in to narrow the list.':found.size?'Choose a visible feature below.':'No public features in this view.'};
}
