import type {Feature, Polygon, MultiPolygon, Position} from 'geojson';
import type {TerraDraw} from 'terra-draw';
import * as maplibregl from 'maplibre-gl';
import {splitForEditor,composeAfterEdit,type RingDraft} from './ring-composition.js';
import {preserveEditorOverlays} from './editor-style.js';
import {editRingVertex,type VertexOperation} from './editor-vertices.js';

const globals=globalThis as unknown as {
  terraDraw:typeof import('terra-draw');
  terraDrawMaplibreGlAdapter:typeof import('terra-draw-maplibre-gl-adapter');
};
const $=<T extends HTMLElement>(id:string)=>document.getElementById(id) as T;
const outer=[[77.590,12.970],[77.606,12.970],[77.606,12.983],[77.590,12.983],[77.590,12.970]];
const hole=[[77.594,12.974],[77.594,12.979],[77.602,12.979],[77.602,12.974],[77.594,12.974]];
const second=[[77.610,12.970],[77.620,12.970],[77.620,12.980],[77.610,12.980],[77.610,12.970]];
const properties={arbitrary:{reviewed:true,nullable:null,'ಕನ್ನಡ':'हिन्दी'},contractor:'optional example'};
let area:Feature<Polygon|MultiPolygon>={type:'Feature',id:'area-fixture',properties,geometry:{type:'Polygon',coordinates:[outer,hole]}};
let draft:RingDraft,draw:TerraDraw,theme=false,loading=false;
const style=():import('maplibre-gl').StyleSpecification=>({version:8,sources:{},layers:[{id:'background',type:'background',paint:{'background-color':theme?'#152130':'#ecf2f5'}}]});
const map=new maplibregl.Map({container:'map',style:style(),center:[77.604,12.977],zoom:14,attributionControl:false});
map.addControl(new maplibregl.NavigationControl());

function snapshot(){
  const ids=new Set(draft.bindings.map(b=>b.id));
  return draw.getSnapshot().filter(f=>ids.has(String(f.id))) as Feature<Polygon>[];
}
function syncCanonical(){
  const source=map.getSource('canonical-area') as import('maplibre-gl').GeoJSONSource|undefined;
  if(source){source.setData(area);return;}
  map.addSource('canonical-area',{type:'geojson',data:area});
  map.addLayer({id:'canonical-fill',source:'canonical-area',type:'fill',paint:{'fill-color':'#2384dc','fill-opacity':.38}});
  map.addLayer({id:'canonical-line',source:'canonical-area',type:'line',paint:{'line-color':'#1365b2','line-width':2}});
}
function renderState(message='Ready'){
  const parts=area.geometry.type==='Polygon'?[area.geometry.coordinates]:area.geometry.coordinates;
  $('status').textContent=message;
  $('counts').textContent=`${area.geometry.type} · ${parts.length} part(s) · ${parts.reduce((n,p)=>n+p.length-1,0)} hole(s)`;
  $('canonical').textContent=JSON.stringify(area,null,2);
}
function refreshVertices(){
  const ringId=$<HTMLSelectElement>('rings').value;
  const feature=draw.getSnapshotFeature(ringId) as Feature<Polygon>|undefined;
  const select=$<HTMLSelectElement>('vertices'),chosen=select.value;select.replaceChildren();
  feature?.geometry.coordinates[0].slice(0,-1).forEach((_p,i)=>select.add(new Option(`Vertex ${i+1}`,String(i))));
  if([...select.options].some(option=>option.value===chosen))select.value=chosen;
  refreshCoordinate();
}
function refreshCoordinate(){
  const feature=draw.getSnapshotFeature($<HTMLSelectElement>('rings').value) as Feature<Polygon>|undefined;
  const point=feature?.geometry.coordinates[0][Number($<HTMLSelectElement>('vertices').value)];
  if(point){$<HTMLInputElement>('longitude').value=String(point[0]);$<HTMLInputElement>('latitude').value=String(point[1]);}
}
function applyVertexOperation(operation:VertexOperation){
  const id=$<HTMLSelectElement>('rings').value,index=Number($<HTMLSelectElement>('vertices').value);
  const feature=draw.getSnapshotFeature(id) as Feature<Polygon>;
  const geometry=editRingVertex(feature.geometry,index,operation);
  composeAfterEdit(draft,snapshot().map(item=>item.id===id?{...item,geometry}:item));
  draw.updateFeatureGeometry(id,geometry);
  const actual=(draw.getSnapshotFeature(id) as Feature<Polygon>).geometry;
  if(JSON.stringify(actual)!==JSON.stringify(geometry))throw new Error('Candidate did not apply the vertex operation');
  const nextIndex=operation.type==='insert-midpoint'?index+1:Math.min(index,geometry.coordinates[0].length-2);
  $<HTMLSelectElement>('vertices').value=String(nextIndex);refreshCoordinate();
}
function load(value:typeof area){
  loading=true;
  draw.clear();area=structuredClone(value);draft=splitForEditor(area);
  const added=draw.addFeatures(draft.editorFeatures);
  if(added.some(result=>!result.valid))throw new Error('Candidate rejected a composed ring');
  draw.setMode('select');
  const rings=$<HTMLSelectElement>('rings');rings.replaceChildren();
  draft.bindings.forEach(b=>rings.add(new Option(`Part ${b.partIndex+1} · ${b.role} ${b.ringIndex}`,b.id)));
  draw.clearUndoRedoHistory();
  loading=false;syncCanonical();renderState('Fixture loaded');refreshVertices();
  if(window.innerWidth<=700)map.fitBounds([[77.589,12.969],[77.621,12.984]],{padding:24,duration:0});
}
map.on('load',()=>{
  const {TerraDraw,TerraDrawPolygonMode,TerraDrawSelectMode,TerraDrawSessionUndoRedo,TerraDrawModeUndoRedo,TerraDrawUndoRedoKeyboardShortcuts}=globals.terraDraw;
  draw=new TerraDraw({adapter:new globals.terraDrawMaplibreGlAdapter.TerraDrawMapLibreGLAdapter({map,coordinatePrecision:9,prefixId:'editor-probe'}),
    undoRedo:{sessionLevel:new TerraDrawSessionUndoRedo(),modeLevel:new TerraDrawModeUndoRedo(),keyboardShortcuts:new TerraDrawUndoRedoKeyboardShortcuts()},
    modes:[new TerraDrawPolygonMode({styles:{fillOpacity:0,outlineWidth:2,outlineColor:f=>f.properties.ringRole==='hole'?'#b53b52':'#166fba'}}),
      new TerraDrawSelectMode({flags:{polygon:{feature:{draggable:true,coordinates:{draggable:true,midpoints:true,deletable:true}}}}})]});
  draw.start();load(area);
  draw.on('change',()=>{
    if(loading)return;
    try{area=composeAfterEdit(draft,snapshot());syncCanonical();renderState('Edit retained');refreshVertices();}
    catch(error){renderState('Edit requires validation: '+String(error));}
  });
  $('polygon').onclick=()=>load({type:'Feature',id:'area-fixture',properties,geometry:{type:'Polygon',coordinates:[outer,hole]}});
  $('multipart').onclick=()=>load({type:'Feature',id:'area-fixture',properties,geometry:{type:'MultiPolygon',coordinates:[[outer,hole],[second]]}});
  $('select-ring').onclick=()=>{draw.selectFeature($<HTMLSelectElement>('rings').value);renderState('Ring selected; drag a vertex or use coordinate controls');};
  $('undo').onclick=()=>{const changed=draw.undo();renderState(changed?'Undo applied':'No undo available');refreshCoordinate();};
  $('redo').onclick=()=>{const changed=draw.redo();renderState(changed?'Redo applied':'No redo available');refreshCoordinate();};
  $('reload').onclick=()=>load(JSON.parse(JSON.stringify(area)));
  $('switch-style').onclick=()=>{theme=!theme;map.setStyle(style(),{transformStyle:preserveEditorOverlays});renderState('Style switched; draft and history retained');};
  $('rings').onchange=refreshVertices;$('vertices').onchange=refreshCoordinate;
  $('insert-vertex').onclick=()=>{
    try{applyVertexOperation({type:'insert-midpoint'});renderState('Vertex inserted');}
    catch(error){renderState('Vertex insertion rejected: '+String(error));}
  };
  $('remove-vertex').onclick=()=>{
    try{applyVertexOperation({type:'remove'});renderState('Vertex removed');}
    catch(error){renderState('Vertex removal rejected: '+String(error));}
  };
  $('coordinate-form').onsubmit=event=>{
    event.preventDefault();
    try{
      const point:Position=[Number($<HTMLInputElement>('longitude').value),Number($<HTMLInputElement>('latitude').value)];
      applyVertexOperation({type:'move',position:point});
    }catch(error){renderState('Coordinate rejected: '+String(error));}
  };
  document.querySelectorAll<HTMLButtonElement>('button').forEach(button=>button.disabled=false);
});
map.on('error',event=>renderState('Map error: '+event.error.message));
