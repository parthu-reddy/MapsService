import type {Feature,Polygon,Position} from 'geojson';
import type {TerraDraw} from 'terra-draw';
import * as maplibregl from 'maplibre-gl';
import {AreaDocument,type AreaFeature} from './area-document.ts';
import {preserveEditorOverlays} from '../editor-style.ts';
import {editRingVertex,type VertexOperation} from '../editor-vertices.ts';
const globals=globalThis as unknown as {terraDraw:typeof import('terra-draw');terraDrawMaplibreGlAdapter:typeof import('terra-draw-maplibre-gl-adapter')};
const $=<T extends HTMLElement>(id:string)=>document.getElementById(id) as T;
const outer=[[77.590,12.970],[77.606,12.970],[77.606,12.983],[77.590,12.983],[77.590,12.970]];
const hole=[[77.594,12.974],[77.594,12.979],[77.602,12.979],[77.602,12.974],[77.594,12.974]];
const second=[[77.610,12.970],[77.620,12.970],[77.620,12.980],[77.610,12.980],[77.610,12.970]];
const fixture=(multipart=false):AreaFeature=>({type:'Feature',id:'area-fixture',properties:{arbitrary:{'ಕನ್ನಡ':'हिन्दी',nullable:null,checked:true}},geometry:multipart?{type:'MultiPolygon',coordinates:[[outer,hole],[second]]}:{type:'Polygon',coordinates:[outer,hole]}});
let doc=AreaDocument.create(fixture()),draw:TerraDraw,loading=false,theme=false;
let drawing:{kind:'hole'|'part';partId:string;baseRevision:number}|undefined;
const style=():maplibregl.StyleSpecification=>({version:8,sources:{},layers:[{id:'background',type:'background',paint:{'background-color':theme?'#152130':'#ecf2f5'}}]});
const map=new maplibregl.Map({container:'map',style:style(),center:[77.604,12.977],zoom:14,attributionControl:false});
map.addControl(new maplibregl.NavigationControl());
function status(message:string){$('status').textContent=message;}
function snapshot():Feature<Polygon>[]{const ids=new Set(doc.draft().bindings.map(b=>b.id));return draw.getSnapshot().filter(f=>ids.has(String(f.id))) as Feature<Polygon>[];}
function overlay(){
  const feature=doc.value.feature,source=map.getSource('canonical-area') as maplibregl.GeoJSONSource|undefined;
  if(source)source.setData(feature);
  else{
    map.addSource('canonical-area',{type:'geojson',data:feature});
    map.addLayer({id:'canonical-fill',source:'canonical-area',type:'fill',paint:{'fill-color':'#2384dc','fill-opacity':.38}});
    map.addLayer({id:'canonical-line',source:'canonical-area',type:'line',paint:{'line-color':'#1365b2','line-width':2}});
  }
}
function coordinates(){
  const f=draw.getSnapshotFeature($<HTMLSelectElement>('rings').value) as Feature<Polygon>|undefined;
  const p=f?.geometry.coordinates[0][Number($<HTMLSelectElement>('vertices').value)];
  if(p){$<HTMLInputElement>('longitude').value=String(p[0]);$<HTMLInputElement>('latitude').value=String(p[1]);}
}
function vertices(){
  const selected=$<HTMLSelectElement>('vertices'),previous=selected.value;
  const f=draw.getSnapshotFeature($<HTMLSelectElement>('rings').value) as Feature<Polygon>|undefined;selected.replaceChildren();
  f?.geometry.coordinates[0].slice(0,-1).forEach((_v,i)=>selected.add(new Option(`Vertex ${i+1}`,String(i))));
  if([...selected.options].some(o=>o.value===previous))selected.value=previous;coordinates();
}
function state(message:string){
  const v=doc.value;
  $('counts').textContent=`${v.feature.geometry.type} · ${v.parts.length} part(s) · ${v.parts.reduce((n,p)=>n+p.holeRingIds.length,0)} hole(s) · revision ${v.revision}`;
  $('canonical').textContent=JSON.stringify(v,null,2);$('history').textContent=`Undo ${doc.history.undo} / Redo ${doc.history.redo}`;status(message);
  $('cancel-drawing').hidden=!drawing;
  for(const id of ['draw-hole','draw-part','remove-ring','select-ring','insert-vertex','remove-vertex','apply-coordinate','reload','polygon','multipart'])$<HTMLButtonElement>(id).disabled=Boolean(drawing);
  $<HTMLSelectElement>('rings').disabled=Boolean(drawing);
}
function refresh(message:string){
  const previous=$<HTMLSelectElement>('rings').value,previousPart=$<HTMLSelectElement>('parts').value;
  loading=true;
  try{
    draw.setMode('select');draw.clear();
    const draft=doc.draft(),added=draw.addFeatures(draft.editorFeatures);
    if(added.some(result=>!result.valid))throw new Error('Native editor rejected canonical ring');
    const rings=$<HTMLSelectElement>('rings');rings.replaceChildren();
    draft.bindings.forEach(b=>rings.add(new Option(`Part ${b.partIndex+1} · ${b.role} ${b.ringIndex}`,b.id)));
    if([...rings.options].some(o=>o.value===previous))rings.value=previous;
    const parts=$<HTMLSelectElement>('parts');parts.replaceChildren();
    doc.value.parts.forEach((p,i)=>parts.add(new Option(`Part ${i+1}`,p.id)));
    if([...parts.options].some(o=>o.value===previousPart))parts.value=previousPart;
    vertices();overlay();state(message);
  }finally{loading=false;}
}
function action(run:()=>void,message:string){try{run();refresh(message);}catch(error){refresh('Rejected: '+String(error));}}
function vertex(operation:VertexOperation){
  const id=$<HTMLSelectElement>('rings').value,index=Number($<HTMLSelectElement>('vertices').value),features=snapshot();
  const f=features.find(f=>f.id===id);if(!f)throw new Error('Select an existing ring');
  f.geometry=editRingVertex(f.geometry,index,operation);doc.replaceEditor(features);
}
function begin(kind:'hole'|'part'){
  if(drawing)return;
  drawing={kind,partId:$<HTMLSelectElement>('parts').value,baseRevision:doc.value.revision};
  draw.setMode('polygon');state(`Drawing ${kind}: click or tap at least three vertices; close on the first vertex or press Enter. Escape or Cancel discards it.`);
}
function cancel(){drawing=undefined;refresh('Drawing discarded; canonical revision and history unchanged');}
map.on('load',()=>{
  const {TerraDraw,TerraDrawPolygonMode,TerraDrawSelectMode,TerraDrawModeUndoRedo}=globals.terraDraw;
  draw=new TerraDraw({adapter:new globals.terraDrawMaplibreGlAdapter.TerraDrawMapLibreGLAdapter({map,coordinatePrecision:9,prefixId:'editor-probe'}),
    undoRedo:{modeLevel:new TerraDrawModeUndoRedo()},
    modes:[new TerraDrawPolygonMode({styles:{fillOpacity:0,outlineWidth:2,outlineColor:f=>f.properties.ringRole==='hole'?'#b53b52':'#166fba'}}),
      new TerraDrawSelectMode({flags:{polygon:{feature:{draggable:true,coordinates:{draggable:true,midpoints:true,deletable:true}}}}})]});
  draw.start();refresh('Fixture loaded; stable component identities retained');
  draw.on('change',()=>{
    if(loading || drawing)return;
    // Native selection/cursor cleanup can emit change after a touch drawing
    // commits. Only an actual uncommitted ring geometry change is an edit;
    // otherwise a late property event masks the successful commit message.
    const expected=doc.draft().editorFeatures,actual=snapshot();
    if(actual.length!==expected.length || actual.some(f=>{
      const original=expected.find(candidate=>candidate.id===f.id);
      return !original || JSON.stringify(f.geometry)!==JSON.stringify(original.geometry);
    }))status('Edit in progress; finish the gesture to validate and commit');
  });
  draw.on('finish',(id,context)=>{
    if(loading)return;
    // Run after the native mode finishes its synchronous cleanup.
    const pending=drawing,captured=draw.getSnapshotFeature(id) as Feature<Polygon>|undefined;
    if(context.action==='draw' && pending){
      queueMicrotask(()=>{
        if(drawing!==pending)return;
        drawing=undefined;
        action(()=>{
          if(!captured)throw new Error('Native drawing did not produce a ring');
          if(pending.kind==='hole')doc.addHole(pending.partId,captured,pending.baseRevision);
          else doc.addPart(captured,pending.baseRevision);
        },`New ${pending.kind} committed with stable identity`);
      });
    }else if(!pending){
      const features=snapshot(),revision=doc.value.revision;
      queueMicrotask(()=>action(()=>{doc.replaceEditor(features,revision);},'Edit committed; holes, parts and identities retained'));
    }
  });
  $('polygon').onclick=()=>{doc=AreaDocument.create(fixture());refresh('New polygon fixture session');};
  $('multipart').onclick=()=>{doc=AreaDocument.create(fixture(true));refresh('New multipart fixture session');};
  $('draw-hole').onclick=()=>begin('hole');$('draw-part').onclick=()=>begin('part');$('cancel-drawing').onclick=cancel;
  $('remove-ring').onclick=()=>action(()=>{doc.removeRing($<HTMLSelectElement>('rings').value);},'Selected hole or entire part removed');
  $('select-ring').onclick=()=>{draw.selectFeature($<HTMLSelectElement>('rings').value);status('Ring selected; drag, insert a midpoint or use the coordinate form');};
  $('undo').onclick=()=>{if(drawing){draw.undo();return;}action(()=>{doc.undo();},'Undo applied if available');};
  $('redo').onclick=()=>{if(drawing){draw.redo();return;}action(()=>{doc.redo();},'Redo applied if available');};
  $('reload').onclick=()=>action(()=>{
    const serialized=doc.serialize(),reloaded=AreaDocument.restore(serialized);
    if(reloaded.serialize()!==serialized)throw new Error('Round-trip mismatch');doc=reloaded;
  },'Serialized revision reloaded; component IDs retained; new session history empty');
  $('switch-style').onclick=()=>{theme=!theme;map.setStyle(style(),{transformStyle:preserveEditorOverlays});state('Style switched; committed revision and unfinished drawing retained');};
  $('rings').onchange=vertices;$('vertices').onchange=coordinates;
  $('insert-vertex').onclick=()=>action(()=>vertex({type:'insert-midpoint'}),'Vertex inserted');
  $('remove-vertex').onclick=()=>action(()=>vertex({type:'remove'}),'Vertex removed');
  $('coordinate-form').onsubmit=event=>{
    event.preventDefault();if(drawing)return;
    const position:Position=[Number($<HTMLInputElement>('longitude').value),Number($<HTMLInputElement>('latitude').value)];
    action(()=>vertex({type:'move',position}),'Coordinate applied');
  };
  document.addEventListener('keydown',event=>{
    const input=event.target instanceof HTMLInputElement || event.target instanceof HTMLTextAreaElement || event.target instanceof HTMLSelectElement;
    if(event.key==='Escape' && drawing){event.preventDefault();cancel();}
    else if(!input && (event.ctrlKey || event.metaKey) && event.key.toLowerCase()==='z'){
      event.preventDefault();if(drawing){if(event.shiftKey)draw.redo();else draw.undo();}
      else action(()=>{if(event.shiftKey)doc.redo();else doc.undo();},'History applied');
    }
  });
  for(const id of ['undo','redo','switch-style'])$<HTMLButtonElement>(id).disabled=false;
  map.fitBounds([[77.588,12.968],[77.622,12.985]],{padding:30,duration:0});
});
map.on('error',event=>status('Map error: '+event.error.message));
map.on('zoomend',()=>{$('zoom-level').textContent=`Zoom ${map.getZoom().toFixed(3)}`;});
