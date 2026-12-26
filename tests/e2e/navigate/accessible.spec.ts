import {test,expect} from '@playwright/test';
import axe from 'axe-core';
import {LABEL} from '../../../apps/web/src/shell/copy';
import {drive} from '../../map/drive.mjs';
import {device,directions,give,held,mouth,ROUTE,serve} from './fixture';

for(const theme of ['light','dark'] as const)test('axe finds nothing serious in the driving view, '+theme,async({page})=>{
 await device(page);await mouth(page);await serve(page);await page.addInitScript(()=>localStorage.setItem('maps.hints-seen.v1','["trip-and-voice"]'));await directions(page);
 if(theme==='dark')await page.evaluate(()=>document.documentElement.classList.add('dark'));
 const [first]=drive(ROUTE as never);await page.getByRole('button',{name:/^Start/}).click();await expect.poll(async()=>(await held(page)).watches).toBe(1);await give(page,first.reading);
 await expect(page.getByRole('region',{name:LABEL.drivingView})).toBeVisible();await page.evaluate(axe.source);
 const violations=await page.evaluate(async()=>(await (window as unknown as {axe:typeof axe}).axe.run(document,{resultTypes:['violations']})).violations.map(v=>({rule:v.id,impact:v.impact,targets:v.nodes.slice(0,3).map(n=>n.target.join(' '))})));
 expect(violations.filter(v=>v.impact==='serious'||v.impact==='critical')).toEqual([]);
});
