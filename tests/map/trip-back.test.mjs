import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
// The levels hook without a page: state is kept between renders, and effects run after each one when what they read has changed.
const REACT='data:text/javascript,'+encodeURIComponent(`const h=()=>globalThis.hook,run=(f,d)=>{const c=h().cell(()=>({}));if(!c.d||!d||d.some((v,i)=>!Object.is(v,c.d[i])))h().later.push(()=>{c.end?.();c.d=d;c.end=f();});};
export const useRef=v=>h().cell(()=>({current:v})),useCallback=(f,d)=>{const c=h().cell(()=>({f}));return c.f;},useEffect=run,useLayoutEffect=run,
useState=v=>[h().cell(()=>({v:typeof v==='function'?v():v})).v,()=>{}],useReducer=(r,a,i)=>{const c=h().cell(()=>({v:i(a)}));return [c.v,e=>{c.v=r(c.v,e);}];};`);
registerHooks({resolve(s,c,next){
 if(s==='react'&&c.parentURL?.includes('/apps/web/src/'))return {url:REACT,shortCircuit:true};
 return next(/^\.\.?\/[\w/-]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);
}});
const {useNavigation}=await import('../../apps/web/src/shell/useNavigation.ts');

test('while a trip runs Back and Escape only ask, and the levels stay as they are, in the page and in the history',()=>{
 globalThis.HTMLElement=class{};
 const on={},entries=[{sheet:['home']}];let here=0;
 globalThis.window={addEventListener:(n,f)=>{on[n]=f;},removeEventListener(){}};globalThis.document={querySelector:()=>null,activeElement:null,body:null};
 globalThis.history={get state(){return entries[here];},replaceState(s){entries[here]=s;},pushState(s){entries.length=++here;entries.push(s);},go(n){here+=n;on.popstate({state:entries[here]});}};
 const cells=[];let at=0,later=[],asked=0;const held={current:null},heading={current:{focus(){}}},map={current:{focus(){}}};
 globalThis.hook={cell:make=>cells[at++]??=make(),get later(){return later;}};
 const page=()=>{at=0;later=[];const answer=useNavigation('home',heading,map,()=>{},held);for(const run of later)run();return answer;};
 page().open('directions');assert.equal(page().level,'directions');assert.deepEqual(entries.map(e=>e.sheet.length),[1,2]);
 const before=JSON.stringify(entries);held.current=()=>{asked++;};
 for(let i=1;i<=2;i++){history.go(-1);assert.equal(page().level,'directions');assert.equal(asked,i);assert.equal(here,1);assert.equal(JSON.stringify(entries),before);}
 on.keydown({key:'Escape',target:null});assert.equal(page().level,'directions');assert.equal(asked,3);
 // Once the trip is over Back closes the level again.
 held.current=null;history.go(-1);assert.equal(page().level,'home');assert.equal(asked,3);
});
