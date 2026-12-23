import assert from 'node:assert/strict';
import test from 'node:test';
import {gone,parts,rowsOf,selected,withWords} from '../../scripts/testing/ui_receipts.mjs';
import {inventoryUi} from '../../scripts/testing/ui_inventory.mjs';

const page=(...names)=>inventoryUi('apps/web/src/Page.tsx',`export function Page(){return <main>${names.map(n=>`<button aria-label=${n}/>`).join('')}</main>;}`);
const files=new Map([
 ['tests/e2e/a.spec.ts',`import {find} from './help';
test('uses the helper',async({page})=>{await find(page);});
test('asks the service only',async({request})=>{await request.get('/x');});
test('presses what stayed',async({page})=>{await page.getByRole('button',{name:'Zoom in',exact:true}).click();});`],
 ['tests/e2e/help.ts',`export const find=async page=>{await press(page);};
function press(page){return page.getByRole('button',{name:'Search PIN',exact:true}).click();}`],
].map(([name,source])=>[name,parts(name,source)]));

test('a control that is gone is found through the helpers a test calls, and only there',()=>{
 const before=page('"Search PIN"','"Zoom in"'),now=page('"Zoom in"');
 const found=files.get('tests/e2e/a.spec.ts').tests.map(t=>gone(rowsOf(t,'tests/e2e/a.spec.ts',files),before,now));
 assert.deepEqual(found,[["getByRole(button 'Search PIN')"],[],[]]);
});
test('a name that moved to the wording file is still on the page',()=>{
 const words={LABEL:{zoomIn:'Zoom in'}},source='export function Page(){return <button aria-label={LABEL.zoomIn}/>;}';
 const rows=rowsOf(files.get('tests/e2e/a.spec.ts').tests[2],'tests/e2e/a.spec.ts',files);
 assert.deepEqual(gone(rows,page('"Zoom in"'),inventoryUi('Page.tsx',withWords(source,words))),[]);
 assert.equal(gone(rows,page('"Zoom in"'),inventoryUi('Page.tsx',source.replace('LABEL.zoomIn','"Bigger"'))).length,1);
});
test('the tests a recorded command chose are read from its --grep',()=>{
 const titles=[{title:'original P01-T001 first'},{title:'original P01-T002 second'}];
 assert.deepEqual(selected(['run','--grep','original P01-T002'],titles),[titles[1]]);
 assert.deepEqual(selected(["X=1 python3 run.py --project a --grep 'original P01-T001'"],titles),[titles[0]]);
 assert.deepEqual(selected(['python3','probe.py'],titles),[]);
});
