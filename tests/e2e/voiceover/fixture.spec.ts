// The fixture and page text that the VoiceOver journeys rely on, checked in headless engines without VoiceOver. It says
// nothing about speech: a step can hold here and still be read badly, or not at all.
import {expect,test} from '@playwright/test';
import {readFile,rm,writeFile} from 'node:fs/promises';
import {COPY,LABEL} from '../../../apps/web/src/shell/copy';
const area=await readFile(new URL('./area.json',import.meta.url),'utf8').then(text=>JSON.stringify(JSON.parse(text)));
const url=process.env.MAPS_ASSET_CLIENT!,flag=process.env.MAPS_VOICEOVER_OFFLINE_FLAG!;
const recorded=JSON.parse(await readFile(new URL('../../fixtures/savedroutes/native-directions.json',import.meta.url),'utf8')).find((p:any)=>p.status===200&&p.request.profile==='car'&&p.request.locations.length===2);
test.afterEach(async()=>{await rm(flag,{force:true});});

test('the plain-HTTP fixture gives each journey the text it listens for',async({page})=>{
 expect(new URL(url).protocol).toBe('http:');
 await page.goto(url);await expect(page).toHaveTitle('labouffe Maps');await expect(page.getByRole('status',{name:'Map status'})).toHaveText('Streets map ready.',{timeout:25000});
 await expect(page.getByRole('link',{name:'Skip to map',exact:true})).toHaveAttribute('href','#map-viewport');
 /** The journeys reach a control by going forward from the page's start, or from the heading that opening a level focuses. */
 const forward=async(name:string|RegExp,limit:number,role:'button'|'combobox'='button')=>{
  const target=page.getByRole(role,{name,exact:true});
  const steps=await target.evaluate(b=>{const all=[...document.querySelectorAll<HTMLElement>('a[href],h1,button,input,select,textarea,summary')].filter(e=>e.checkVisibility()),from=document.activeElement===document.body?-1:all.indexOf(document.activeElement as HTMLElement);return all.indexOf(b as HTMLElement)-from;});
  expect(steps).toBeGreaterThan(0);expect(steps).toBeLessThanOrEqual(limit);return target;
 };
 const field=page.getByRole('combobox',{name:LABEL.searchPlacesAddressesPin,exact:true}),status=page.getByRole('status',{name:LABEL.searchStatus,exact:true});
 await (await forward(LABEL.searchPlacesAddressesPin,15,'combobox')).click();await expect(field).toBeFocused();
 const search=async(text:string,...said:string[])=>{await field.fill(text);await field.press('Enter');await expect.poll(async()=>said.includes((await status.textContent())!)).toBe(true);await expect(field).toBeFocused();};
 await search('Twin Stop',COPY.search.pick);await search('123456',COPY.search.pinFound,COPY.search.pinNoBoundary,COPY.search.pinObserved);
 await writeFile(flag,'');await search('Twin Stop',COPY.search.unavailable);
 await rm(flag);await search('Twin Stop',COPY.search.pick);
 await page.reload();await expect(page.getByRole('status',{name:'Map status'})).toHaveText('Streets map ready.',{timeout:25000});
 await (await forward(LABEL.directions,15)).click();
 for(const [i,name] of [LABEL.from,LABEL.to].entries()){const {lon,lat}=recorded.request.locations[i],stop=page.getByRole('combobox',{name,exact:true});await stop.fill(`lonlat:${lon},${lat}`);await stop.press('Enter');}
 await expect(page.getByRole('status',{name:LABEL.directionsStatus})).toHaveText(LABEL.directionsReady);
 const route=page.getByRole('radio',{name:/^Route 1\b/});await expect(route).toBeChecked();await expect(route).toHaveAccessibleDescription(new RegExp(LABEL.typicalTimeNoLive.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')));
 await page.getByRole('button',{name:LABEL.steps,exact:true}).click();
 const steps=page.getByLabel(LABEL.selectedRouteInstructions,{exact:true}).getByRole('button');
 for(const [i,m] of recorded.body.routes[0].legs[0].maneuvers.entries())await expect(steps.nth(i)).toContainText(m.instruction);
 await page.reload();await expect(page.getByRole('status',{name:'Map status'})).toHaveText('Streets map ready.',{timeout:25000});
 await (await forward(new RegExp(`^${LABEL.account}\\b`),15)).click();await (await forward(LABEL.openStudio,40)).click();const opener=await forward('Open area studio',40);
 await opener.click();const dialog=page.getByRole('dialog',{name:'Area studio'});await expect(dialog).toBeVisible();
 await dialog.getByText('Import area',{exact:true}).click();await dialog.getByLabel('Area import JSON',{exact:true}).fill(area);
 await dialog.getByRole('button',{name:'Preview import',exact:true}).click();await expect(dialog.getByRole('status',{name:'Area status'})).toHaveText(/Review the import preview/);
 await dialog.getByRole('button',{name:'Use imported draft',exact:true}).click();
 const longitude=dialog.getByLabel('Area longitude',{exact:true});await longitude.fill('181');await longitude.press('Enter');await expect(dialog.getByRole('status',{name:'Area status'})).toHaveText(/refused.*longitude/i);
 await dialog.getByRole('button',{name:'Close area studio',exact:true}).click();await expect(opener).toBeFocused();
});
