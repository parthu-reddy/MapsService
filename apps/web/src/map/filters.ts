import type {ExpressionSpecification,FilterSpecification,LayerSpecification} from 'maplibre-gl';
import {publicReference,validateFilters,type Filters} from './model';
import {HIGHLIGHT} from './selection';

export type StateBoundary={id:string;name:string};
export const stateBoundary:ExpressionSpecification=['all',['==',['get','class'],'administrative'],['==',['get','admin_level'],'4']];
type StyledMap={getStyle():{layers:LayerSpecification[]};getFilter(id:string):FilterSpecification|void|null;getLayer(id:string):unknown;
 setLayoutProperty(id:string,name:'visibility',value:'visible'|'none'):unknown;setFilter(id:string,filter?:FilterSpecification|null):unknown};

/** Applies the visitor's layer choices on top of the style's own filters, which `originals` keeps from the first time. */
export function applyFilters(map:StyledMap,filters:Filters,state:string,originals:Map<string,FilterSpecification|undefined>){
 const f=validateFilters(filters);
 for(const layer of map.getStyle().layers){
  if(layer.id.startsWith(HIGHLIGHT)||!('source-layer' in layer)||!['roads','boundaries'].includes(String(layer['source-layer'])))continue;
  const id=layer.id;
  if(!originals.has(id))originals.set(id,map.getFilter(id) as FilterSpecification|undefined);
  const original=originals.get(id),narrow=(filter:FilterSpecification)=>map.setFilter(id,(original?['all',original,filter]:filter) as FilterSpecification);
  if(layer['source-layer']==='roads'){
   map.setLayoutProperty(id,'visibility',f.roads?'visible':'none');
   narrow(['in',['get','class'],['literal',f.highways]]);
   continue;
  }
  if(!state){map.setFilter(id,original);continue;}
  const otherBoundaries:ExpressionSpecification=['!',stateBoundary];
  narrow(state==='hidden'?otherBoundaries:['any',otherBoundaries,['==',['get','feature_ref'],state]]);
 }
 if(map.getLayer('pois'))map.setLayoutProperty('pois','visibility',f.pois?'visible':'none');
}
/** The states in the loaded tiles, by name. A chosen state stays listed after the map has moved away from it. */
export function listedStates(features:{properties:Record<string,unknown>}[],previous:StateBoundary[],chosen:string):StateBoundary[]{
 const available=new Map<string,StateBoundary>();
 for(const {properties} of features){
  const id=publicReference(properties);
  if(id)available.set(id,{id,name:typeof properties.name==='string'&&properties.name?properties.name:id});
 }
 const selected=previous.find(state=>state.id===chosen);
 if(selected&&!available.has(selected.id))available.set(selected.id,selected);
 return [...available.values()].sort((a,b)=>a.name.localeCompare(b.name)||a.id.localeCompare(b.id));
}
