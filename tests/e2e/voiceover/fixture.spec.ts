// The fixture and page text that the VoiceOver journeys rely on, checked in headless engines without VoiceOver. It says
// nothing about speech: a step can hold here and still be read badly, or not at all.
import {expect,test} from '@playwright/test';
import {readFile,rm,writeFile} from 'node:fs/promises';
const area=await readFile(new URL('./area.json',import.meta.url),'utf8').then(text=>JSON.stringify(JSON.parse(text)));
const url=process.env.MAPS_ASSET_CLIENT!,flag=process.env.MAPS_VOICEOVER_OFFLINE_FLAG!;
const recorded=JSON.parse(await readFile(new URL('../../fixtures/savedroutes/native-directions.json',import.meta.url),'utf8')).find((p:any)=>p.status===200&&p.request.profile==='car'&&p.request.locations.length===2);
test.afterEach(async()=>{await rm(flag,{force:true});});

test('the plain-HTTP fixture gives each journey the text it listens for',{tag:['@map','@search','@postal','@routes','@areas']},async({page})=>{
 expect(new URL(url).protocol).toBe('http:');
 await page.goto(url);await expect(page).toHaveTitle('Atlas · Maps');await expect(page.getByRole('status',{name:'Map status'})).toHaveText('Streets map ready.',{timeout:25000});
 await expect(page.getByRole('link',{name:'Skip to map',exact:true})).toHaveAttribute('href','#map-viewport');
 const field=page.getByLabel('Place, address, PIN or coordinate',{exact:true}),status=page.getByRole('status',{name:'Search status',exact:true});
 const search=async(text:string,said:RegExp)=>{await field.fill(text);await field.press('Enter');await expect(status).toHaveText(said);await expect(field).toBeFocused();};
 await search('Twin Stop',/Choose a source result/);await search('123456',/\bPIN (found|is known)|This PIN is observed/);
 await writeFile(flag,'');await search('Twin Stop',/unavailable/i);
 await rm(flag);await search('Twin Stop',/Choose a source result/);
 for(const [i,stop] of recorded.request.locations.entries())for(const [key,label] of [['lon','longitude'],['lat','latitude']] as const)await page.getByLabel(`Stop ${i+1} ${label}`,{exact:true}).fill(String(stop[key]));
 await page.getByLabel('Stop 2 latitude',{exact:true}).press('Enter');await expect(page.getByRole('status',{name:'Directions status'})).toHaveText(/Directions ready/);
 const summary=page.getByLabel('Selected route summary',{exact:true}),steps=page.getByLabel('Selected route instructions',{exact:true}).getByRole('button');
 await expect(summary).toHaveText(/Route 1\b.*estimate/);
 for(const [i,m] of recorded.body.routes[0].legs[0].maneuvers.entries())await expect(steps.nth(i)).toContainText(m.instruction);
 // The journey reaches the opening button by going back from the search heading.
 const opener=page.getByRole('button',{name:'Open area studio',exact:true});
 const back=await opener.evaluate(b=>{const all=[...document.querySelectorAll<HTMLElement>('h2,button,input,select,textarea,summary')].filter(e=>e.getClientRects().length);return all.findIndex(e=>e.textContent==='Find a place.')-all.indexOf(b as HTMLElement);});
 expect(back).toBeGreaterThan(0);expect(back).toBeLessThanOrEqual(10);
 await opener.click();const dialog=page.getByRole('dialog',{name:'Area studio'});await expect(dialog).toBeVisible();
 await dialog.getByText('Import area',{exact:true}).click();await dialog.getByLabel('Area import JSON',{exact:true}).fill(area);
 await dialog.getByRole('button',{name:'Preview import',exact:true}).click();await expect(dialog.getByRole('status',{name:'Area status'})).toHaveText(/Review the import preview/);
 await dialog.getByRole('button',{name:'Use imported draft',exact:true}).click();
 const longitude=dialog.getByLabel('Area longitude',{exact:true});await longitude.fill('181');await longitude.press('Enter');await expect(dialog.getByRole('status',{name:'Area status'})).toHaveText(/refused.*longitude/i);
 await dialog.getByRole('button',{name:'Close area studio',exact:true}).click();await expect(opener).toBeFocused();
});
