import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {joinConjuncts,repairContextCleanup,maplibreAssets} from '../../scripts/dev/maplibre-assets.mjs';
const path=new URL('../../apps/web/node_modules/maplibre-gl/dist/maplibre-gl.mjs',import.meta.url),original=readFileSync(path,'utf8');
test('pinned context destroy releases its RTL listener while retaining exactly one existing cleanup flow',()=>{
 const patched=repairContextCleanup(original,'6.15.0');
 const start=patched.indexOf('destroy(){TE().off(SE,this._rtlPluginLoaded);'),end=patched.indexOf('};const Wk=',start);
 assert.ok(start>0&&end>start);
 const calls=[],listener=()=>{},dispatcher={unregisterMessageHandler:n=>calls.push(n),remove:force=>calls.push(['dispatcher',force])};
 const Style=Function('TE','SE','return class {'+patched.slice(start,end)+'}')(()=>({off:(name,fn)=>{assert.equal(name,'rtl');assert.equal(fn,listener);calls.push('off');}}),'rtl');
 const style=new Style();Object.assign(style,{_rtlPluginLoaded:listener,tileManagers:{one:{setEventedParent:v=>assert.equal(v,null),onRemove:()=>calls.push('source')}},_layers:{one:{setEventedParent:v=>assert.equal(v,null),onRemove:()=>calls.push('layer')}},dispatcher,_setInitialValues:()=>calls.push('reset'),setEventedParent:v=>assert.equal(v,null)});
 style.destroy();assert.deepEqual(calls,['off','source','layer','reset','GG','GI','GDA',['dispatcher',true]]);assert.deepEqual(style._listeners,{});assert.deepEqual(style._oneTimeListeners,{});
});
test('a removed map leaves no tile expiry timer, not even one that a late tile would set',()=>{
 const left=code=>{
  const start=code.indexOf('onRemove(e){',code.indexOf('this._maxTileCacheZoomLevels=e?')),remove=code.slice(start,code.indexOf('loaded(){',start)),from=code.indexOf('_setTileReloadTimer(e,t){'),timers=code.slice(from,code.indexOf('_resetTileReloadTimers(){',from));
  let next=0;const live=new Set();
  const Manager=Function('eD','setTimeout','clearTimeout','return class {'+remove+timers+'}')(class{},()=>{live.add(++next);return next;},id=>live.delete(id));
  const manager=new Manager(),tile={getExpiryTimeout:()=>1000};Object.assign(manager,{_timers:{},_inViewTiles:{getAllTiles:()=>[]},clearTiles(){}});
  // One for a tile that left the view while it loaded, which clearTiles no longer knows, and one that arrives too late.
  manager._setTileReloadTimer('left the view',tile);assert.equal(live.size,1);manager.onRemove({});const kept=live.size;manager._setTileReloadTimer('late',tile);return [kept,live.size];
 };
 assert.deepEqual(left(original),[1,2]);// The defect, in the installed file.
 assert.deepEqual(left(repairContextCleanup(original,'6.15.0')),[0,0]);
});
test('version or package drift refuses the compatibility fix and unrelated modules remain unchanged',()=>{
 for(const [code,version] of [[original,'6.16.0'],[original+'\n','6.15.0'],[repairContextCleanup(original,'6.15.0'),'6.15.0']])assert.throws(()=>repairContextCleanup(code,version),{message:'MAPLIBRE_CONTEXT_CLEANUP_PIN_MISMATCH'});
 assert.equal(maplibreAssets().transform('unrelated','/other/module.mjs'),null);
 const result=maplibreAssets().transform(original,path.pathname);assert.equal(result.code,repairContextCleanup(original,'6.15.0').replace('n.searchParams.set(`v`,l),n.href','n.searchParams.set(`v`,l+`-joined`),n.href'));assert.ok(result.code.includes('l+`-joined`'));assert.equal(result.map,null);
 assert.equal(readFileSync(path,'utf8'),original);
});
const worker=readFileSync(new URL('../../apps/web/node_modules/maplibre-gl/dist/maplibre-gl-worker.mjs',import.meta.url),'utf8');
/** Words cut the way MapLibre's worker cuts them: the browser's clusters, joined again where its rule says so. */
const cut=(code,word)=>{
 const at=code.indexOf('/^\\p{gc=Mc}/u.test(t)'),start=code.lastIndexOf('function ',at),joined=Function('return '+code.slice(start,code.indexOf('}const ',at)+1))();
 return [...new Intl.Segmenter(undefined,{granularity:'grapheme'}).segment(word)].map(s=>s.segment).reduce((out,next)=>{if(out.length&&joined(out.at(-1),next))out[out.length-1]+=next;else out.push(next);return out;},[]);
};
test('letters that join are drawn as one, and a mark that is meant to show still does',()=>{
 const repaired=joinConjuncts(worker,'6.15.0');
 for(const [word,pieces] of Object.entries({'ರಸ್ತೆ':['ರ','ಸ್ತೆ'],'ಮಹಾತ್ಮ':['ಮ','ಹಾ','ತ್ಮ'],'ಚರ್ಚ್ ಬೀದಿ':['ಚ','ರ್ಚ್',' ','ಬೀ','ದಿ'],'ಸೆಂಟ್ರಲ್':['ಸೆಂ','ಟ್ರ','ಲ್'],
  'ਸ੍ਰੀ':['ਸ੍ਰੀ'],'ਕਿਲ੍ਹਾ':['ਕਿ','ਲ੍ਹਾ'],'ஸ்ரீ':['ஸ்ரீ'],'க்ஷ':['க்ஷ'],'பட்டேல்':['ப','ட்','டே','ல்'],'रास्ता':['रा','स्ता'],'Main road':[...'Main road']}))assert.deepEqual(cut(repaired,word),pieces,word);
 assert.deepEqual(cut(worker,'ರಸ್ತೆ'),['ರ','ಸ್','ತೆ']);// The defect, in the installed file.
 for(const [code,version] of [[worker,'6.16.0'],[worker+'\n','6.15.0'],[repaired,'6.15.0']])assert.throws(()=>joinConjuncts(code,version),{message:'MAPLIBRE_CONJUNCT_PIN_MISMATCH'});
 const emitted={};maplibreAssets().generateBundle.call({emitFile:file=>{emitted[file.fileName]=file.source;}});
 assert.equal(emitted['assets/maplibre-gl-worker.mjs'],repaired);assert.deepEqual(Object.keys(emitted),['assets/maplibre-gl-worker.mjs','assets/maplibre-gl-shared.mjs']);
});
