import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(s.startsWith('.')&&!/\.[a-z]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);}});
const at=name=>import('../../apps/web/src/map/'+name+'.ts');
const {cameraIsPublic,viewOf}=await at('camera');
const {firstSelection,restoredSelection,visibleSelections}=await at('selection');
const {dropGesture,droppedPin}=await at('gestures');
const {outsideCoverage}=await at('location');
const {applyFilters,listedStates,stateBoundary}=await at('filters');
const {approvedResource,askForTiles}=await at('map-release');
const {DEFAULT_FILTERS}=await at('model');
const {keepChoice,shownStyle,startChoice,storedChoice}=await at('theme');
globalThis.location={href:'https://maps.example/',origin:'https://maps.example'};
const release='a'.repeat(64);
const feature=(id,extra={},type='node')=>({sourceLayer:'pois',properties:{feature_ref:`osm:${type}:${id}`,osm_type:type,osm_id:String(id),...extra}});

test('the tile description is asked for without cookies, and a failure is left to MapLibre',async()=>{
  const original=globalThis.fetch,asked=[],{signal}=new AbortController(),assets={tilejson:'https://maps.example/public/'+release+'/basemap.json'};let read=0;
  try{
    globalThis.fetch=async(...request)=>{asked.push(request);return {arrayBuffer:async()=>{read++;}};};
    askForTiles({assets},signal);await new Promise(done=>setImmediate(done));
    assert.deepEqual(asked,[[assets.tilejson,{signal,credentials:'omit',redirect:'error'}]]);
    assert.equal(read,1,'an answer nobody reads is not kept');
    askForTiles({assets,inSet:async()=>{}},signal);assert.equal(asked.length,1);
    globalThis.fetch=async()=>{throw Error('offline');};
    askForTiles({assets},signal);await new Promise(done=>setImmediate(done));
  }finally{globalThis.fetch=original;}
});
test('the view keeps the camera and brings a centre past the antimeridian back',()=>{
  const map={getCenter:()=>({lat:12.5,lng:437.6,wrap:()=>({lng:77.6})}),getZoom:()=>14,getBearing:()=>-30,getPitch:()=>45};
  assert.deepEqual(viewOf(map,'dark'),{lon:77.6,lat:12.5,zoom:14,bearing:-30,pitch:45,theme:'dark'});
});
test('each private state alone stops the camera from being remembered or shared',()=>{
  const open={privateFocus:false,sensitiveLocation:false,locating:false};
  assert.equal(cameraIsPublic(open),true);
  for(const key of Object.keys(open))assert.equal(cameraIsPublic({...open,[key]:true}),false,key);
});
test('a press selects the topmost feature with a public identity',()=>{
  const anonymous={sourceLayer:'water',properties:{class:'lake'}},forged={sourceLayer:'pois',properties:{feature_ref:'osm:node:7',osm_type:'node',osm_id:'8'}};
  const found=firstSelection([anonymous,forged,feature(1,{name:'First'}),feature(2)],release);
  assert.deepEqual([found.ref,found.layer,found.properties.name,found.release],['osm:node:1','pois','First',release]);
  assert.equal(firstSelection([anonymous,forged],release),null);
});
test('a remembered feature returns only in the release it was chosen in',()=>{
  let asked=0;const features=()=>{asked++;return [feature(1),feature(2)];};
  assert.equal(restoredSelection(features,{id:'osm:node:2',release},release).ref,'osm:node:2');
  assert.equal(restoredSelection(features,{id:'osm:node:9',release},release),null);
  asked=0;assert.equal(restoredSelection(features,{id:'osm:node:2',release:'b'.repeat(64)},release),null);assert.equal(asked,0);
});
test('visible features are listed once each, and only the country map cuts the list',()=>{
  const many=Array.from({length:201},(_,i)=>feature(1000+i));
  const all=visibleSelections([...many,many[0]],release,false),cut=visibleSelections(many,release,true);
  assert.deepEqual([all.items.length,all.message],[201,'Choose a visible feature below.']);
  assert.equal(cut.items.length,200);assert.match(cut.message,/first 200 of 201/);
  assert.equal(visibleSelections(many.slice(0,200),release,true).message,'Choose a visible feature below.');
  assert.deepEqual(visibleSelections([],release,true),{items:[],message:'No public features in this view.'});
  // The features come topmost first, so a label over its own building stays the label.
  assert.deepEqual(visibleSelections([{...feature(1),sourceLayer:'labels'},{...feature(1),sourceLayer:'buildings'}],release,false).items.map(i=>i.layer),['labels']);
  assert.deepEqual(visibleSelections([feature(2),feature(1)],release,true).items.map(i=>i.ref),['osm:node:1','osm:node:2']);
});
// A clock the test turns by hand.
function held(){
  let at=0,timers=[];
  const clock={set:(run,ms)=>{const timer={run,due:at+ms};timers.push(timer);return timer;},clear:timer=>{timers=timers.filter(t=>t!==timer);}};
  const pass=ms=>{at+=ms;for(const t of timers.filter(t=>t.due<=at)){clock.clear(t);t.run();}};
  const drops=[];let open=true;
  const gesture=dropGesture(where=>drops.push(where),()=>open,clock);
  return {gesture,pass,drops,allow:value=>{open=value;}};
}
const finger=(more={})=>({pointerId:1,pointerType:'touch',isPrimary:true,button:0,clientX:100,clientY:100,...more});
test('a finger or pen held for half a second drops one pin, and that press is then no tap',()=>{
  for(const pointerType of ['touch','pen']){
    const {gesture,pass,drops}=held();
    gesture.down(finger({pointerType}),'here');pass(499);assert.deepEqual(drops,[]);assert.equal(gesture.swallowsClick(),false);
    pass(1);assert.deepEqual(drops,['here']);assert.equal(gesture.swallowsClick(),true);
    gesture.up(finger());pass(1000);assert.equal(drops.length,1);
    gesture.down(finger(),'next');assert.equal(gesture.swallowsClick(),false);
  }
});
test('8 px of jitter keeps the press; more movement, a lift or a second finger ends it',()=>{
  const still=held();still.gesture.down(finger(),'here');still.gesture.move(finger({clientX:108}));still.pass(500);assert.deepEqual(still.drops,['here']);
  for(const [name,end] of [['moved',g=>g.move(finger({clientX:106,clientY:106}))],['lifted or cancelled',g=>g.up(finger())],['second finger',g=>g.down(finger({pointerId:2,isPrimary:false}),'there')]]){
    const {gesture,pass,drops}=held();gesture.down(finger(),'here');pass(200);end(gesture);pass(1000);assert.deepEqual(drops,[],name);assert.equal(gesture.swallowsClick(),false,name);
  }
  const other=held();other.gesture.down(finger(),'here');other.gesture.up(finger({pointerId:9}));other.gesture.move(finger({pointerId:9,clientX:500}));other.pass(500);assert.deepEqual(other.drops,['here']);
});
test('a held mouse button, another button or a press off the map starts nothing',()=>{
  for(const [name,pointer,where] of [['mouse',finger({pointerType:'mouse'}),'here'],['barrel button',finger({pointerType:'pen',button:2}),'here'],['elsewhere',finger(),null]]){
    const {gesture,pass,drops}=held();gesture.down(pointer,where);pass(1000);assert.deepEqual(drops,[],name);
  }
});
test('the context menu and the long press of one gesture make one pin, whichever comes first',()=>{
  const late=held();late.gesture.down(finger(),'press');late.pass(500);late.gesture.contextmenu('menu');late.gesture.up(finger());late.gesture.contextmenu('again');assert.deepEqual(late.drops,['press']);
  const early=held();early.gesture.down(finger(),'press');early.pass(300);early.gesture.contextmenu('menu');early.pass(1000);assert.deepEqual(early.drops,['menu']);assert.equal(early.gesture.swallowsClick(),true);
  // A right-click, twice, then the keyboard's own menu key.
  const mouse=held(),right=finger({pointerType:'mouse',button:2});
  mouse.gesture.down(right,'x');mouse.gesture.contextmenu('one');mouse.gesture.down(right,'x');mouse.gesture.contextmenu('two');mouse.gesture.key();assert.equal(mouse.gesture.swallowsClick(),false);mouse.gesture.contextmenu('three');
  assert.deepEqual(mouse.drops,['one','two','three']);
});
test('where no pin is wanted a press stays a tap',()=>{
  const {gesture,pass,drops,allow}=held();allow(false);
  gesture.down(finger(),'here');pass(1000);gesture.contextmenu('menu');assert.deepEqual(drops,[]);assert.equal(gesture.swallowsClick(),false);
  // Asked again when the time is up: a panel may have started waiting while the finger was down.
  allow(true);gesture.down(finger(),'here');allow(false);pass(500);assert.deepEqual(drops,[]);assert.equal(gesture.swallowsClick(),false);
});
test('a dropped pin is rounded and numbered',()=>{
  assert.deepEqual(droppedPin(77.60800049,12.97499951,3),{point:[77.608,12.975],sequence:3});
});
test('a fix outside the coverage is refused; on its edge, or on a map without limits, it is shown',()=>{
  for(const point of [[66.9,20],[99.1,20],[80,4.9],[80,38.1]])assert.match(outsideCoverage(point,true),/India basemap/);
  for(const point of [[67,5],[99,38]])assert.equal(outsideCoverage(point,true),null);
  assert.match(outsideCoverage([80,20],false,{contains:()=>false}),/Bengaluru/);
  assert.equal(outsideCoverage([80,20],false,{contains:()=>true}),null);
  for(const none of [null,undefined])assert.equal(outsideCoverage([0,0],false,none),null);
});
test('filters narrow the style\'s own, never replace them, and can be undone',()=>{
  const own=['==',['get','kind'],'x'],layers=[{id:'road','source-layer':'roads'},{id:'state','source-layer':'boundaries'},{id:'pois','source-layer':'pois'},{id:'paper'}];
  const filters=new Map([['road',own]]),visibility={},originals=new Map();
  const map={getStyle:()=>({layers}),getFilter:id=>filters.get(id),getLayer:id=>layers.find(l=>l.id===id),setFilter:(id,f)=>filters.set(id,f),setLayoutProperty:(id,name,value)=>{visibility[id]=value;}};
  const apply=(f,state='')=>applyFilters(map,{...DEFAULT_FILTERS,...f},state,originals);
  apply({highways:['primary']},'osm:relation:5');
  assert.deepEqual(filters.get('road'),['all',own,['in',['get','class'],['literal',['primary']]]]);
  assert.deepEqual(filters.get('state'),['any',['!',stateBoundary],['==',['get','feature_ref'],'osm:relation:5']]);
  assert.deepEqual(visibility,{road:'visible'});
  apply({highways:['path'],roads:false},'hidden');
  assert.deepEqual(filters.get('road'),['all',own,['in',['get','class'],['literal',['path']]]]);
  assert.deepEqual(filters.get('state'),['!',stateBoundary]);assert.deepEqual(visibility,{road:'none'});
  apply({});assert.equal(filters.get('state'),undefined);
});
test('states are listed by name, and the chosen one stays after the map has left it',()=>{
  const state=(id,name)=>feature(id,{name},'relation'),kept={id:'osm:relation:9',name:'Goa'};
  assert.deepEqual(listedStates([state(2,'Kerala'),state(1,'Assam'),state(2,'Kerala')],[kept,{id:'osm:relation:8',name:'Bihar'}],kept.id).map(s=>s.name),['Assam','Goa','Kerala']);
  assert.deepEqual(listedStates([state(3,'')],[],'').map(s=>s.name),['osm:relation:3']);
});
test('the map may ask only for files of the checked release',()=>{
  const tiles='https://tiles.example/public/'+release+'/',assets='https://tiles.example/assets/'+release+'/',elevation='https://maps.example/terrain/';
  const from={tilePrefix:tiles,assetPrefix:assets,elevationPrefix:elevation,resource:raw=>raw};
  for(const good of [tiles+'tiles/1/2/3.mvt',assets+'styles/streets.json',elevation+'1.png'])assert.equal(approvedResource(good,from),good);
  for(const bad of ['https://evil.example/a',tiles+'../'+'b'.repeat(64)+'/tiles/1.mvt',tiles+'a?x=1',tiles+'a#x','https://user@tiles.example/public/'+release+'/a'])assert.throws(()=>approvedResource(bad,from),/Unapproved/,bad);
  assert.throws(()=>approvedResource(elevation+'1.png',{...from,elevationPrefix:undefined}),/Unapproved/);
  // Inside a release set every address goes through the pin, except the elevation service, which is not part of it.
  const pinned={...from,resource:()=>{throw Error('outside the set');}};
  assert.throws(()=>approvedResource(tiles+'a',pinned),/outside the set/);assert.equal(approvedResource(elevation+'1.png',pinned),elevation+'1.png');
});
const browserStore=value=>Object.defineProperty(globalThis,'localStorage',{configurable:true,value});
const memory=()=>{const kept=new Map();return {getItem:key=>kept.get(key)??null,setItem:(key,value)=>{kept.set(key,String(value));}};};
test('Auto shows what the system prefers, and a chosen style ignores it',()=>{
  assert.deepEqual([false,true].map(dark=>shownStyle('auto',dark)),['streets','dark']);
  for(const choice of ['streets','dark'])for(const dark of [false,true])assert.equal(shownStyle(choice,dark),choice);
});
test('a style in the opened link wins over the remembered choice, which wins over Auto',()=>{
  browserStore(memory());
  assert.equal(startChoice('','dark'),'auto','a recalled view names a style but chooses none');
  assert.equal(startChoice('?lon=77.6&z=15','streets'),'auto');
  assert.equal(startChoice('?style=dark','dark'),'dark');
  keepChoice('dark');
  assert.equal(startChoice('','streets'),'dark');assert.equal(startChoice('?style=streets','streets'),'streets');assert.equal(storedChoice(),'dark','a link changes nothing kept');
  keepChoice('auto');assert.equal(startChoice('','dark'),'auto');
});
test('an unknown or unreadable remembered style is Auto, and a refused write is harmless',()=>{
  const store=memory();browserStore(store);store.setItem('maps.map-style.v1','satellite');assert.equal(storedChoice(),'auto');
  browserStore({getItem(){throw Error('denied');},setItem(){throw Error('denied');}});
  assert.equal(storedChoice(),'auto');assert.doesNotThrow(()=>keepChoice('dark'));
});
