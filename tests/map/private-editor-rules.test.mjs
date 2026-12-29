// The decisions of the four private editors (metadata, saved areas, area studio, road panel), apart from React and the
// map: which request follows, whether an answer is the one asked for, and what a failure or an access change hides.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({
  resolve(s,c,next){return next(s.startsWith('.')&&!/\.[a-z]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);},
  load(url,c,next){const loaded=next(url,c);return url.includes('/apps/web/src/')?{...loaded,source:loaded.source.toString().replaceAll('import.meta.env.BASE_URL',"'/'").replaceAll('import.meta.env.VITE_MAPS_AUTH_MODE',"'oidc-fixture'")}:loaded;},
});
const src='../../apps/web/src/';
const editor=await import(src+'metadata/editor-rules.ts');
const saved=await import(src+'areas/saved-rules.ts');
const studio=await import(src+'areas/studio-rules.ts');
const road=await import(src+'roads/road-rules.ts');
const {Failure:MetadataFailure}=await import(src+'metadata/client.ts');
const {AreaFailure}=await import(src+'areas/saved.ts');
const {Failure:RoadFailure}=await import(src+'roads/client.ts');

const id='12345678-1234-4123-8123-123456789abc',other='12345678-1234-4123-8123-123456789abd',uuidShape=/^[0-9a-f-]{36}$/;
const tag=(revision,of=id)=>`"metadata:${of}:${revision}"`;

// Metadata editor

const draft=(change={})=>({subject:{id,revision:2},target:null,head:null,definition:null,fieldEdits:new Map(),useTemplate:false,template:null,
  schema:editor.NEW_SCHEMA,attributes:'{"n":0.10}',from:'',to:'',sources:'[]',reason:'why',version:7,...change});

test('a metadata command creates, then replaces at the loaded revision, and refuses a draft that cannot be sent',()=>{
  const created=editor.editorCommand('save',draft());
  assert.deepEqual([created.kind,created.method,created.path,created.etag,created.version,created.reason],['record','POST','records',undefined,7,'why']);
  assert.match(created.key,uuidShape);assert.match(created.body,/"attributes":\{"n":0\.10\},"template":null/);
  const replaced=editor.editorCommand('save',draft({target:{id:other,etag:tag(3,other)}}));
  assert.deepEqual([replaced.method,replaced.path,replaced.etag],['PUT','records/'+other,tag(3,other)]);
  assert.throws(()=>editor.editorCommand('save',draft({subject:null})),/Start a metadata record\./);
  const definition={fields:{count:{type:'number'},note:{type:'text'}}};
  assert.throws(()=>editor.editorCommand('save',draft({definition,fieldEdits:new Map([['count','1.']])})),SyntaxError);
  editor.editorCommand('save',draft({definition,fieldEdits:new Map([['note','1.'],['gone','{']])}));
  assert.throws(()=>editor.editorCommand('save',draft({useTemplate:true})),/Load an optional template first\./);
  const template={id:other,revision:4,etag:tag(4,other),document_json:'{}'};
  assert.match(editor.editorCommand('save',draft({useTemplate:true,template})).body,new RegExp(`"template":\\{"id":"${other}","revision":4\\}`));
  assert.match(editor.editorCommand('save',draft({template})).body,/"template":null/);
});

test('publication and template commands follow the loaded record and template',()=>{
  assert.throws(()=>editor.editorCommand('publish',draft()),/Save a record first\./);
  const head={id,revision:3,etag:tag(3)};
  const publish=editor.editorCommand('withdraw',draft({head}));
  assert.deepEqual([publish.path,publish.method,publish.etag,publish.body],[`records/${id}/withdraw`,'POST',tag(3),'{}']);
  const template={id:other,revision:4,etag:tag(4,other),document_json:'{}'};
  const route=(kind,t)=>{const op=editor.editorCommand(kind,draft({template:t,schema:'{"a":1}'}));assert.equal(op.kind,'template');assert.equal(op.body,'{"a":1}');return [op.method,op.path,op.etag];};
  assert.deepEqual(route('save-template',null),['POST','templates',undefined]);
  assert.deepEqual(route('save-template',template),['PUT','templates/'+other,tag(4,other)]);
  assert.deepEqual(route('new-template',template),['POST','templates',undefined]);
  assert.deepEqual(route('retire-template',template),['POST',`templates/${other}/retire`,tag(4,other)]);
  assert.throws(()=>editor.editorCommand('save-template',draft({schema:'[]'})));
  assert.throws(()=>editor.editorCommand('nothing',draft()),/Unknown operation\./);
});

test('an acknowledgement and the read after it must be of this command',()=>{
  const op={kind:'record',path:'records/'+id,method:'PUT',etag:tag(3),version:1};
  const receipt={resource_id:id,revision:4,event_id:'e'};
  editor.checkReceipt(op,receipt);
  for(const bad of [{revision:3},{revision:5},{resource_id:other},{resource_id:'x'},{event_id:undefined}])
    assert.throws(()=>editor.checkReceipt(op,{...receipt,...bad}),/Invalid metadata acknowledgement\./);
  editor.checkReceipt({kind:'record',path:'records',method:'POST'},{resource_id:other,revision:1,event_id:'e'});
  editor.checkCommitted(op,{id,revision:5},receipt);
  assert.throws(()=>editor.checkCommitted(op,{id,revision:3},receipt),/committed metadata revision/);
  assert.throws(()=>editor.checkCommitted(op,{id:other,revision:4},receipt),/committed metadata revision/);
  const template={kind:'template'},v={id,revision:4,etag:tag(4),document_json:'{}'};
  editor.checkCommitted(template,v,receipt);
  for(const bad of [{revision:5,etag:tag(5)},{etag:tag(3)},{document_json:1},{id:other,etag:tag(4,other)}])
    assert.throws(()=>editor.checkCommitted(template,{...v,...bad},receipt),/Invalid committed template\./);
  editor.checkPinnedTemplate(v,{id,revision:4});
  assert.throws(()=>editor.checkPinnedTemplate({...v,etag:tag(3)},{id,revision:4}),/Invalid template\./);
  assert.throws(()=>editor.checkPinnedTemplate({...v,document_json:'[]'},{id,revision:4}));
  editor.checkChosenTemplate({id,revision:4,document_json:'{}'},{id,revision:4});
  assert.throws(()=>editor.checkChosenTemplate(v,{id,revision:5}),/Invalid template\./);
  editor.checkHistory({items:[{revision:1,reason:''}]});
  for(const bad of [{},{items:Array(21).fill({revision:1,reason:''})},{items:[{revision:1.5,reason:''}]},{items:[{revision:1}]}])
    assert.throws(()=>editor.checkHistory(bad),/Invalid metadata history\./);
});

test('a saved record replaces the draft only when the draft itself was saved and nothing was typed since',()=>{
  const op={kind:'record',path:'records',method:'POST',version:2};
  assert.equal(editor.replacesDraft(op,2,false),true);
  assert.equal(editor.replacesDraft({...op,path:'records/'+id,method:'PUT'},2,false),true);
  assert.equal(editor.replacesDraft({...op,path:`records/${id}/publish`},2,false),false);
  assert.equal(editor.replacesDraft(op,3,false),false);
  assert.equal(editor.replacesDraft(op,2,true),false);
  assert.equal(editor.savedMessage(op,4,2),'Saved metadata revision 4.');
  assert.equal(editor.savedMessage(op,4,3),'Saved metadata revision 4. Current draft retained.');
  assert.equal(editor.savedMessage({kind:'template',path:'templates',version:2},4,3),'Saved template revision 4.');
  assert.equal(editor.savedMessage({kind:'template',path:`templates/${id}/retire`},4,3),'Template retired. Historical definitions retained.');
  const many=Array.from({length:20},(_,i)=>({id:'t'+i,revision:1}));
  const listed=editor.withTemplate(many,{id:'t5',revision:2,document_json:'{}'});
  assert.deepEqual(listed[0],{id:'t5',revision:2});assert.equal(listed.length,20);
  assert.equal(editor.withTemplate(many,{id:'new',revision:1}).at(-1).id,'t18');
});

test('a metadata failure hides everything after a failed read or a refusal, and only a client error drops the command',()=>{
  const lost=Error('offline');
  assert.deepEqual(editor.failureOf(lost,false,false),{errorKind:'operation_unavailable',hides:false,refused:false});
  assert.deepEqual(editor.failureOf(lost,true,true),{errorKind:'cancelled',hides:true,refused:false});
  for(const status of [401,403,404])assert.deepEqual(editor.failureOf(new MetadataFailure(status,'X'),false,false),{errorKind:'access_denied',hides:true,refused:true});
  assert.deepEqual(editor.failureOf(new MetadataFailure(409,'X'),false,false),{errorKind:'operation_unavailable',hides:false,refused:true});
  assert.equal(editor.failureOf(new MetadataFailure(503,'X'),false,false).refused,false);
  assert.equal(editor.failureMessage(lost,false),'Error: offline · Draft retained.');
  assert.equal(editor.failureMessage(lost,true),'Metadata outcome unknown. Retry the same operation. Draft retained. Error: offline');
  assert.match(editor.discardedMessage(true),/server outcome remains unknown/);
  assert.doesNotMatch(editor.discardedMessage(false),/outcome/);
});

test('a loaded snapshot fills the draft with its exact attribute text and its pinned template',()=>{
  const document_json=`{"schema_version":1,"subject_kind":"road_section","subject_id":"${id}","subject_revision":"3","attributes":{"n":0.10},"template":{"id":"${other}","revision":2},"valid_from":"2026-01-01T00:00:00Z","valid_to":null,"sources":["a"]}`;
  const d=editor.draftFrom({document_json,template_json:'{"name":"T"}'});
  assert.deepEqual(d,{subject:{id,revision:3,kind:'road_section'},attributes:'{"n":0.10}',from:'2026-01-01T00:00:00Z',to:'',sources:'["a"]',useTemplate:true,
    template:{id:other,revision:2,etag:tag(2,other),document_json:'{"name":"T"}'}});
  const bare=editor.draftFrom({document_json:'{"subject_id":"a","subject_revision":"1","attributes":{}}'});
  assert.deepEqual([bare.sources,bare.useTemplate,bare.template],['[]',false,null]);
});

test('template fields show, keep and add values without rewriting the other attributes',()=>{
  assert.equal(editor.fieldText('number','0.10'),'0.10');assert.equal(editor.fieldText('text','"a"'),'a');
  assert.equal(editor.fieldText('text','null'),'');assert.equal(editor.fieldText('text','{'),'');assert.equal(editor.fieldText('text',undefined),'');
  assert.deepEqual([undefined,'null','0'].map(editor.fieldPresence),['absent','null','present']);
  assert.equal(editor.withFieldInput('{"a":0.10}','b','text','x'),'{"a":0.10,"b":"x"}');
  assert.equal(editor.withFieldInput('{}','b','boolean','true'),'{"b":true}');
  assert.throws(()=>editor.withFieldInput('{}','b','number','1.'));
  const field={key:'k',type:'number',label:'',unit:'m',values:'a, b',required:true,nullable:false};
  const add=change=>JSON.parse(editor.withTemplateField('{"name":"T","fields":{}}',{...field,...change})).fields.k;
  assert.deepEqual(add({}),{type:'number',label:'k',required:true,nullable:false,unit:'m'});
  assert.deepEqual(add({type:'enum',label:'L'}),{type:'enum',label:'L',required:true,nullable:false,values:['a','b']});
  assert.throws(()=>add({key:''}),/Enter a field key\./);
  assert.equal(editor.definitionOf(false,{document_json:'{"name":"T"}'}),null);
  assert.equal(editor.definitionOf(true,{document_json:'{'}),null);
  assert.equal(editor.definitionOf(true,{document_json:'{"name":"T"}'}).name,'T');
  assert.equal(editor.attributeValues('{').size,0);
  assert.deepEqual(editor.recordOptions({items:[{id,revision:1}]},{id,revision:2}),[{id,revision:1}]);
  assert.equal(editor.recordOptions({items:[]},{id,revision:2}).length,1);
});

// Saved areas

const current={id,revision:2,etag:`"area:${id}:2"`,lifecycle:'active',document:{geometry:{type:'Polygon',coordinates:[]}}};

test('a saved-area command keeps the loaded revision, and a repair sends the shape before it with its preview',()=>{
  const state={current,getDraft:()=>'DRAFT',version:5};
  const put=saved.saveCommand('save',state);
  assert.deepEqual({...put,key:''},{method:'PUT',path:'/'+id,key:'',etag:current.etag,body:'DRAFT',version:5});assert.match(put.key,uuidShape);
  const fresh=saved.saveCommand('new',state);
  assert.deepEqual([fresh.method,fresh.path,fresh.etag],['POST','',undefined]);
  assert.deepEqual([saved.saveCommand('save',{...state,current:null}).method],['POST']);
  const repair=saved.saveCommand('save',{...state,getRepair:()=>({before:'BEFORE',preview:'p'}),getDraft:()=>{throw Error('unused');}});
  assert.deepEqual([repair.method,repair.path,repair.body,repair.repairMatch,repair.etag],['POST',`/${id}/repair`,'BEFORE','p',current.etag]);
  const archive=saved.saveCommand('archive',state);
  assert.deepEqual([archive.method,archive.path,archive.etag,archive.body],['POST',`/${id}/archive`,current.etag,'{}']);
  assert.throws(()=>saved.saveCommand('publish',{...state,current:null}),/Load an area first\./);
});

test('a save is acknowledged only by its own key and the next revision, and replaces the draft only if unchanged',()=>{
  const op={method:'PUT',path:'/'+id,key:'k',etag:current.etag,version:5};
  const value={id,operation_key:'k',committed_revision:3};
  saved.checkAcknowledged(value,op);
  for(const bad of [{committed_revision:undefined},{committed_revision:2},{operation_key:'x'},{id:other}])
    assert.throws(()=>saved.checkAcknowledged({...value,...bad},op),/Missing save acknowledgement\./);
  saved.checkAcknowledged({id:other,operation_key:'k',committed_revision:1},{method:'POST',path:'',key:'k'});
  assert.equal(saved.replacesDraft(op,5,false),true);
  assert.equal(saved.replacesDraft({...op,method:'POST',path:''},5,false),true);
  assert.equal(saved.replacesDraft({...op,method:'POST',path:`/${id}/repair`,repairMatch:'p'},5,false),true);
  assert.equal(saved.replacesDraft({...op,method:'POST',path:`/${id}/archive`},5,false),false);
  assert.equal(saved.replacesDraft(op,6,false),false);
  assert.equal(saved.replacesDraft(op,5,true),false);
  assert.equal(saved.savedMessage(op,3,5,false),'Saved revision 3.');
  assert.equal(saved.savedMessage(op,3,6,false),'Saved revision 3. Current draft retained.');
  assert.equal(saved.savedMessage(op,3,5,true),'Saved revision 3. Current draft retained.');
  assert.equal(saved.selectionChanged({...current},current),false);
  for(const change of [{id:other},{revision:3},{lifecycle:'archived'}])assert.equal(saved.selectionChanged({...current,...change},current),true);
});

test('a saved-area failure hides private data after a read or a refused command, never for a public preview',()=>{
  const denied=new AreaFailure(403,'X'),conflict=new AreaFailure(412,'X'),lost=Error('offline');
  assert.deepEqual(saved.failureOf(lost,'save',false,false),{stage:'mutation',errorKind:'operation_unavailable',hides:false,refused:false});
  assert.deepEqual(saved.failureOf(lost,'load',true,false),{stage:'read',errorKind:'operation_unavailable',hides:true,refused:false});
  assert.deepEqual(saved.failureOf(denied,'save',false,false),{stage:'mutation',errorKind:'access_denied',hides:true,refused:true});
  assert.deepEqual(saved.failureOf(denied,'preview',false,false),{stage:'mutation',errorKind:'access_denied',hides:false,refused:false});
  assert.deepEqual(saved.failureOf(conflict,'save',false,false),{stage:'mutation',errorKind:'operation_unavailable',hides:false,refused:true});
  assert.deepEqual(saved.failureOf(lost,'find',false,true),{stage:'discovery',errorKind:'input_rejected',hides:false,refused:false});
  assert.equal(saved.failureOf(lost,'find',true,true).errorKind,'cancelled');
  assert.equal(saved.readErrorKind(lost,false,'export_unavailable'),'export_unavailable');
  assert.equal(saved.failureMessage(lost,true),'Save outcome unknown. Retry the same save. Draft retained. Error: offline');
  assert.equal(saved.failureMessage(lost,false),'Error: offline · Draft retained.');
});

test('the list holds the shown area once, and the overlay draws only an active area that is still shown',()=>{
  const items=[{id:other,revision:1,label:'Long',label_truncated:true}];
  assert.deepEqual(saved.areaOptions(items,current),[...items,{id,revision:2}]);
  assert.deepEqual(saved.areaOptions([{id,revision:1}],current),[{id,revision:1}]);
  assert.equal(saved.areaLabel(items[0]),`Long… · ${other} · revision 1`);
  assert.equal(saved.areaLabel({id,revision:2}),`${id} · revision 2`);
  const data=saved.overlayData(current,true);
  assert.equal(data.features.length,1);assert.equal(saved.overlayHolds(data,current),true);
  assert.equal(saved.overlayHolds(data,{...current,revision:3}),false);
  assert.equal(saved.overlayHolds('url',current),false);
  assert.equal(saved.overlayData(current,false).features.length,0);
  assert.equal(saved.overlayData({...current,lifecycle:'archived'},true).features.length,0);
});

// Area studio

test('an access change discards a saved or foreign draft, and keeps a local one without its server answers',()=>{
  assert.equal(studio.clearedBy('account_changed',false,false),'discard');
  assert.equal(studio.clearedBy('authority_changed',true,true),'discard');
  assert.equal(studio.clearedBy('authority_unavailable',false,true),'forget-answers');
  assert.equal(studio.clearedBy('authority_unavailable',false,false),'keep');
  assert.equal(studio.clearedMessage('account_changed'),'Previous account draft discarded.');
  assert.equal(studio.clearedMessage('authority_changed'),'Private saved draft cleared after access changed.');
});

test('Escape cancels only a drawing, undo keys stay with a text field, and Tab wraps at the ends of the dialog',()=>{
  const press=(key,extra={})=>({key,ctrlKey:false,metaKey:false,shiftKey:false,...extra});
  assert.equal(studio.studioShortcut(press('Escape'),true,true),'cancel');
  assert.equal(studio.studioShortcut(press('Escape'),false,false),null);
  assert.equal(studio.studioShortcut(press('z',{ctrlKey:true}),false,false),'undo');
  assert.equal(studio.studioShortcut(press('Z',{metaKey:true,shiftKey:true}),true,false),'redo');
  assert.equal(studio.studioShortcut(press('z',{ctrlKey:true}),false,true),null);
  assert.equal(studio.studioShortcut(press('z'),false,false),null);
  const controls=['a','b','c'];
  assert.deepEqual(studio.tabWrap(controls,'c',true,false),{to:'a'});
  assert.deepEqual(studio.tabWrap(controls,'a',true,true),{to:'c'});
  assert.equal(studio.tabWrap(controls,'b',true,false),null);
  assert.equal(studio.tabWrap(controls,'c',true,true),null);
  assert.deepEqual(studio.tabWrap(controls,null,false,false),{to:'a'});
  assert.equal(studio.tabWrap([],null,false,false),null);
});

const ring=(x=0)=>({type:'Feature',properties:{},geometry:{type:'Polygon',coordinates:[[[x,0],[x+1,0],[x+1,1],[x,0]]]}});

test('a completed ring starts a draft or adds to it at the revision the drawing began on',()=>{
  assert.throws(()=>studio.withDrawnRing(null,{kind:'new',part:'',revision:0},undefined),/No completed ring/);
  const doc=studio.withDrawnRing(null,{kind:'new',part:'',revision:0},ring());
  assert.equal(doc.value.parts.length,1);
  assert.equal(studio.withDrawnRing(doc,{kind:'part',part:'',revision:0},ring(3)),doc);
  assert.equal(doc.value.parts.length,2);
  assert.throws(()=>studio.withDrawnRing(doc,{kind:'part',part:'',revision:0},ring(6)),/Stale editor revision/);
  const hole={type:'Feature',properties:{},geometry:{type:'Polygon',coordinates:[[[0.6,0.1],[0.8,0.1],[0.8,0.3],[0.6,0.1]]]}};
  studio.withDrawnRing(doc,{kind:'hole',part:doc.value.parts[0].id,revision:1},hole);
  assert.equal(doc.value.parts[0].holeRingIds.length,1);
  assert.equal(studio.areaCounts(doc.value),'MultiPolygon · 2 parts · 1 holes · draft 2');
  assert.equal(studio.areaCounts(undefined),'No geometry yet');
});

test('a result becomes a new feature and its other fields, keeping their exact text',()=>{
  const value={document:{name:'A',attributes:{},geometry:ring().geometry},metadata_json:'{"attributes":{"n":0.10}}'};
  const d=studio.draftFrom(value);
  assert.match(d.feature.id,uuidShape);assert.equal(d.feature.geometry,value.document.geometry);
  assert.deepEqual(d.fields,{name:'A',attributes:{}});assert.equal(d.raw,value.metadata_json);
  const doc=studio.withDrawnRing(null,{kind:'new',part:'',revision:0},ring());
  assert.match(studio.draftText(doc.value,'A',d.raw),/,"metadata":\{"name":"A","attributes":\{"n":0\.10\}\}\}$/);
  assert.equal(studio.draftText(undefined,'A',d.raw),'null');
  assert.equal(studio.candidateText(value),'Candidate: Polygon; geometry and metadata shown below. Draft remains unchanged.');
  assert.equal(studio.candidateText({...value,summary:{parts:1,holes:0,area_m2:9}}),'Candidate: Polygon; 1 parts, 0 holes, 9 m². Draft remains unchanged.');
});

test('vertex choices fall back when their ring or part is gone, and a style switch keeps the drawing',()=>{
  const list=[{id:'a'},{id:'b'}];
  assert.deepEqual(studio.keptSelection(list,list,'b','b',4),{ring:undefined,part:undefined,lastVertex:3});
  assert.deepEqual(studio.keptSelection(list,list,'x','',4),{ring:'a',part:'a',lastVertex:0});
  assert.deepEqual(studio.typedPosition('1.5','-2'),[1.5,-2]);
  assert.equal(studio.typedPosition(' ','1'),null);assert.equal(studio.typedPosition('1',''),null);
  const previous={sources:{'area-draw-x':1,'area-canonical':2,'area-repair':3,other:4},layers:[{id:'l1',source:'area-canonical'},{id:'l2',source:'other'},{id:'l3'}]};
  const next={sources:{base:0},layers:[{id:'b'}]};
  assert.equal(studio.preserveDrawing(undefined,next),next);
  const kept=studio.preserveDrawing(previous,next);
  assert.deepEqual(Object.keys(kept.sources),['base','area-draw-x','area-canonical','area-repair']);
  assert.deepEqual(kept.layers.map(l=>l.id),['b','l1']);
});

// Road panel

const edge={edge_id:'1',segment_id:'s',road_id:id,forward:true,carriageway:'north',level:0,node_ids:['a','b'],geometry:[[0,0],[1,1]]};
const reverse={...edge,edge_id:'2',forward:false},second={...edge,edge_id:'3',segment_id:'t',forward:false};
const loaded={road_id:id,graph_release:'g',profile_release:'p',catalog_sha256:'c',edges:[edge,reverse,second]};
const chosen={road_id:id,scope:'interval',spans:[]};
const binding=(change={})=>({graph_release:'g',profile_release:'p',catalog_sha256:'c',state:'matched',selection:chosen,bindings:[{edge,from_ppm:0,to_ppm:1000000},{edge,from_ppm:0,to_ppm:0}],...change});

test('a road command pins the release and catalogue, and its answers must keep them',()=>{
  const body=road.selectionBody(loaded,chosen);
  assert.equal(body,JSON.stringify({graph_release:'g',profile_release:'p',catalog_sha256:'c',selection:chosen}));
  assert.deepEqual(road.pinnedBy(body),{road_id:id,graph_release:'g',profile_release:'p',catalog_sha256:'c'});
  assert.equal(road.sameCatalog(loaded,road.pinnedBy(body)),true);
  for(const change of [{road_id:other},{graph_release:'x'},{profile_release:'x'},{catalog_sha256:'x'}])
    assert.equal(road.sameCatalog({...loaded,...change},loaded),false);
  road.checkPreview({binding:binding()},loaded,chosen);
  road.checkSaved({id,revision:1,binding:binding()},id,body);
  for(const change of [{graph_release:'x'},{profile_release:'x'},{catalog_sha256:'x'},{selection:{...chosen,scope:'point'}}]){
    assert.throws(()=>road.checkPreview({binding:binding(change)},loaded,chosen),/preview identity mismatch/);
    assert.throws(()=>road.checkSaved({id,revision:1,binding:binding(change)},id,body),/differs from its acknowledgement/);
  }
  assert.throws(()=>road.checkSaved({id:other,revision:1,binding:binding()},id,body));
  assert.throws(()=>road.checkSaved({id,revision:2,binding:binding()},id,body));
  road.checkReceipt({resource_id:id,revision:1,event_id:other});
  for(const bad of [{resource_id:'x'},{revision:2},{event_id:'x'}])
    assert.throws(()=>road.checkReceipt({resource_id:id,revision:1,event_id:other,...bad}),/Invalid road acknowledgement\./);
  road.checkSavable({binding:binding()},loaded);
  for(const [value,current] of [[null,loaded],[{},null],[{id},loaded]])assert.throws(()=>road.checkSavable(value,current),/Preview the draft first\./);
  assert.equal(road.sameSection({id,revision:1},{id,revision:1}),true);
  assert.equal(road.sameSection({id,revision:2},{id,revision:1}),false);
  assert.deepEqual(road.metadataSubject({id,revision:1,binding:binding()}),{id,revision:1});
  assert.equal(road.metadataSubject({id,revision:1,binding:binding({state:'review_required'})}),null);
  assert.equal(road.metadataSubject({binding:binding()}),null);
  assert.match(road.previewMessage({binding:binding()}),/preview ready/);
  assert.match(road.previewMessage({binding:binding({state:'review_required'})}),/requires review/);
});

test('road spans follow the direction of their edges',()=>{
  assert.deepEqual(road.edgeRange(edge),{from:'0',to:'100'});
  assert.deepEqual(road.edgeRange(reverse),{from:'100',to:'0'});
  assert.deepEqual(road.wholeRoad(loaded.edges),[{edge_id:'1',from_ppm:0,to_ppm:1000000},{edge_id:'3',from_ppm:1000000,to_ppm:0}]);
  const input={edge_id:'1',scope:'interval',direction:'selected',from:'10',to:'20'},first={edge_id:'1',from_ppm:100000,to_ppm:200000};
  assert.deepEqual(road.withSpan(loaded,[first],input),[first,first]);
  assert.deepEqual(road.withSpan(loaded,[first],{...input,scope:'point'}),[{edge_id:'1',from_ppm:100000,to_ppm:100000}]);
  assert.throws(()=>road.withSpan(null,[],input),/Load a road\./);
  assert.throws(()=>road.withSpan(loaded,[],{...input,from:'30'}),/selected direction/);
  assert.deepEqual(road.pointSpan('1',123400),{spans:[{edge_id:'1',from_ppm:123400,to_ppm:123400}],from:'12.34',to:'12.34'});
});

test('the road map draws the selected extent and accepts a click only on the loaded edge',()=>{
  const features=road.sectionFeatures({binding:binding()}).features;
  assert.deepEqual(features.map(f=>[f.geometry.type,f.properties.state]),[['LineString','matched'],['Point','matched']]);
  assert.equal(road.sectionFeatures(null).features.length,0);
  assert.deepEqual(road.bounds(road.sectionPoints({binding:binding()})),[[0,0],[1,1]]);
  assert.deepEqual(road.edgeFeature(edge,loaded),{type:'Feature',properties:{edge_id:'1',road_id:id,catalog_sha256:'c'},geometry:{type:'LineString',coordinates:edge.geometry}});
  const hit={properties:{edge_id:'1',road_id:id,catalog_sha256:'c'}};
  assert.equal(road.hitsEdge([hit],edge,loaded),true);
  for(const change of [{edge_id:'2'},{road_id:other},{catalog_sha256:'x'}])assert.equal(road.hitsEdge([{properties:{...hit.properties,...change}}],edge,loaded),false);
  assert.equal(road.hitsEdge([],edge,loaded),false);
});

test('a road failure says whether access was refused and whether the save may still have happened',()=>{
  assert.deepEqual(road.failureOf(new RoadFailure(404,'X'),false),{errorKind:'access_denied',denied:true,refused:true});
  assert.deepEqual(road.failureOf(new RoadFailure(409,'X'),false),{errorKind:'request_unavailable',denied:false,refused:true});
  assert.deepEqual(road.failureOf(new RoadFailure(503,'X'),false),{errorKind:'request_unavailable',denied:false,refused:false});
  assert.equal(road.failureOf(Error('x'),true).errorKind,'cancelled');
  assert.equal(road.failureMessage(Error('x'),false,true),'Save outcome unknown. Retry the same save to check it safely.');
  assert.equal(road.failureMessage(Error('Bad'),false,false),'Bad Draft retained.');
  assert.equal(road.failureMessage(Error('Bad'),true,false),'Request cancelled or timed out. Draft retained.');
  assert.equal(road.failureMessage('x',false,false),'Road selection unavailable. Draft retained.');
});
