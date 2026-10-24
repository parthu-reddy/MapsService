import test from 'node:test';
import assert from 'node:assert/strict';
import {preserveEditorOverlays} from './editor-style.ts';

test('style replacement keeps live drawing sources and selection layers, replaces basemap, and never duplicates overlays',()=>{
  const source={type:'geojson',data:{type:'FeatureCollection',features:[]}};
  const previous={version:8,sources:{oldBase:source,'canonical-area':source,'editor-probe-point':source,'editor-probe-polygon':source},layers:[
    {id:'old-base',source:'oldBase',type:'fill'},
    {id:'canonical-fill',source:'canonical-area',type:'fill'},
    {id:'editor-probe-point',source:'editor-probe-point',type:'circle'},
    {id:'editor-probe-polygon',source:'editor-probe-polygon',type:'fill'}]};
  const next={version:8,sources:{newBase:source},layers:[{id:'background',type:'background',paint:{'background-color':'#152130'}},{id:'new-base',source:'newBase',type:'fill'}]};
  const before=structuredClone({previous,next});
  const result=preserveEditorOverlays(previous,next);
  assert.deepEqual(Object.keys(result.sources).sort(),['canonical-area','editor-probe-point','editor-probe-polygon','newBase']);
  assert.deepEqual(result.layers.map(layer=>layer.id),['background','new-base','canonical-fill','editor-probe-point','editor-probe-polygon']);
  assert.strictEqual(result.sources['editor-probe-point'],source);
  assert.deepEqual(preserveEditorOverlays(result,result),result);
  assert.deepEqual({previous,next},before);
  assert.strictEqual(preserveEditorOverlays(undefined,next),next);
});
