import {test} from 'node:test';
import assert from 'node:assert/strict';
import {shortcut} from '../../apps/web/src/shell/shortcuts.ts';
const press=(key,more={})=>({key,ctrlKey:false,metaKey:false,altKey:false,repeat:false,isComposing:false,defaultPrevented:false,target:{tagName:'CANVAS',isContentEditable:false},...more});
test('each single key asks for its action, in either case, and no other key asks for one',()=>{
 for(const [key,action] of [['/','search'],['l','layers'],['L','layers'],['g','locate'],['G','locate'],['p','pin'],['P','pin'],['?','help']])assert.equal(shortcut(press(key),true,false),action);
 for(const key of ['q','a','Escape','ArrowUp','+','-','Enter',' ','constructor'])assert.equal(shortcut(press(key),true,false),null);
 assert.equal(shortcut(press('?',{target:null}),true,false),'help');
});
test('nothing is asked for while switched off, under a dialog, with a modifier, held down, composing, taken or typing',()=>{
 for(const key of ['/','l','g','p','?']){
  assert.equal(shortcut(press(key),false,false),null);assert.equal(shortcut(press(key),true,true),null);
  for(const flag of ['ctrlKey','metaKey','altKey','repeat','isComposing','defaultPrevented'])assert.equal(shortcut(press(key,{[flag]:true}),true,false),null,flag);
  for(const target of [{tagName:'INPUT'},{tagName:'TEXTAREA'},{tagName:'SELECT'},{tagName:'DIV',isContentEditable:true}])assert.equal(shortcut(press(key,{target}),true,false),null,target.tagName);
 }
});
