import {test} from 'node:test';
import assert from 'node:assert/strict';
import {railStep,studioAccess,studioTools} from '../../apps/web/src/studio/tools.ts';
import {NO_STUDIO_FOCUS,watchStudioFocus} from '../../apps/web/src/studio/focus.ts';
import {drawStyles} from '../../apps/web/src/areas/draw-styles.ts';
const names=state=>studioTools(state).map(tool=>tool.id);

test('each state has its own tools',()=>{
  assert.deepEqual(names({signedIn:false,release:false}),[]);
  assert.deepEqual(names({signedIn:false,release:true}),[]);
  assert.deepEqual(names({signedIn:true,release:true}),['areas','roads','compare']);
  assert.deepEqual(names({signedIn:true,release:false}),['areas','roads','compare','analyses']);
});
test('only a definite answer signs a Studio user out',()=>{
  assert.equal(studioAccess({authenticated:true},false),'in');
  assert.equal(studioAccess({authenticated:false},true),'out');
  assert.equal(studioAccess(null,true),'in');
  assert.equal(studioAccess(null,false),'checking');
});
test('the arrows walk the rail along its own direction and wrap; other keys pass',()=>{
  assert.deepEqual(['ArrowDown','ArrowUp','Home','End'].map(key=>railStep(key,0,4,true)),[1,3,0,3]);
  assert.deepEqual(['ArrowRight','ArrowLeft'].map(key=>railStep(key,3,4,false)),[0,2]);
  for(const key of ['ArrowRight','Enter',' ','Escape','Tab'])assert.equal(railStep(key,1,4,true),null,key);
  assert.equal(railStep('ArrowDown',1,4,false),null);
});
/** The states the sheet goes through, as [inStudio, focused]; the answers are whether each asks for the public view. */
const walk=(...states)=>{let watch=NO_STUDIO_FOCUS;return states.map(([inStudio,focused])=>{const step=watchStudioFocus(watch,{inStudio,focused});watch=step.next;return step.restore;});};
test('leaving Studio returns to the public view only when the private focus began inside it',()=>{
  assert.deepEqual(walk([false,false],[true,false],[true,true],[false,true],[false,false]),[false,false,false,true,false]);
  // Never private: the map is not moved.
  assert.deepEqual(walk([true,false],[false,false]),[false,false]);
  // Brought along from outside, such as a saved place: it stays, also after a tool moved the map again.
  assert.deepEqual(walk([false,true],[true,true],[true,true],[false,true]),[false,false,false,false]);
  // Ended by the visitor inside Studio: nothing is left to return from.
  assert.deepEqual(walk([true,false],[true,true],[true,false],[false,false]),[false,false,false,false]);
  // Refused once (a location is shown): asked again on the next leaving of Studio.
  assert.deepEqual(walk([true,false],[true,true],[false,true],[true,true],[false,true]),[false,false,true,false,true]);
});
test('the drawing colours come from hex tokens, and another value leaves terra-draw’s own',()=>{
  const styles=drawStyles(token=>token==='--color-maps-accent'?' #245d50':'#fffcf8');
  assert.equal(styles.polygon.outlineColor,'#245d50');assert.equal(styles.select.midPointOutlineColor,'#fffcf8');
  assert.deepEqual(drawStyles(()=>''),{polygon:{},select:{}});
});
