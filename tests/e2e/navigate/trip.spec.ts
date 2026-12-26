import {test,expect,type Page} from '@playwright/test';
import {COPY,LABEL} from '../../../apps/web/src/shell/copy';
import {drive,offset} from '../../map/drive.mjs';
import {device,directions,give,held,ROUTE,serve} from './fixture';

// One trip on the recorded route through central Bengaluru, with the positions of a made-up drive. No real person's trip.
const steps=drive(ROUTE as never),at=(metres:number)=>steps.find(s=>s.along>=metres)!.reading;
const view=(p:Page)=>p.getByRole('region',{name:LABEL.drivingView}),button=(p:Page,name:string)=>p.getByRole('button',{name,exact:true});
const picture=async(p:Page,path:string)=>{await p.waitForTimeout(1300);await p.screenshot({path});};
/** Text on its own ground: 7 to 1 or better for what is read while driving. */
const contrast=(p:Page,selector:string)=>p.locator(selector).first().evaluate(element=>{
 const canvas=document.createElement('canvas').getContext('2d',{willReadFrequently:true})!,rgb=(colour:string)=>{canvas.clearRect(0,0,1,1);canvas.fillStyle=colour;canvas.fillRect(0,0,1,1);return [...canvas.getImageData(0,0,1,1).data];};
 const light=([r,g,b]:number[])=>[r,g,b].reduce((sum,v,i)=>{const c=v/255;return sum+[.2126,.7152,.0722][i]*(c<=.04045?c/12.92:((c+.055)/1.055)**2.4);},0);
 let ground:Element|null=element;while(ground&&rgb(getComputedStyle(ground).backgroundColor)[3]<255)ground=ground.parentElement;
 const [a,b]=[light(rgb(getComputedStyle(element).color)),light(rgb(getComputedStyle(ground!).backgroundColor))].sort((x,y)=>y-x);return (a+.05)/(b+.05);
});

for(const theme of ['light','dark'] as const)test('a trip from Start to arrival, off the route and on a new one, '+theme,async({page},info)=>{
 const errors:string[]=[],loaded:string[]=[];page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>loaded.push(new URL(r.url()).pathname));
 const shot=(name:string)=>picture(page,info.outputPath(name+'-'+theme+'.png'));
 await page.emulateMedia({colorScheme:theme});await device(page);const {asked,unknown}=await serve(page);await directions(page);
 if(theme==='dark'){await button(page,'Layers').click();await page.getByRole('radio',{name:'Dark',exact:true}).click();await expect(page.getByRole('status',{name:'Map status'})).toHaveText('Dark map ready.',{timeout:25000});await button(page,'Back').click();}
 // Nothing of the driving view and nothing of the device before Start.
 expect(loaded.filter(path=>/DrivingView|driving\.css/.test(path))).toEqual([]);expect(await held(page)).toEqual({watches:0,locks:0});
 const start=page.getByRole('button',{name:/^Start/});await start.scrollIntoViewIfNeeded();expect((await start.boundingBox())!.height).toBeGreaterThanOrEqual(48);await shot('1-start');
 await start.click();const words=page.getByRole('dialog',{name:LABEL.beforeYouStart});await expect(words).toContainText(COPY.trip.safety);await shot('2-first-words');expect(await held(page)).toEqual({watches:0,locks:0});
 await words.getByRole('button',{name:LABEL.startTrip,exact:true}).click();await expect.poll(async()=>(await held(page)).watches).toBe(1);
 await give(page,steps[0].reading);await expect(view(page)).toBeVisible();await expect.poll(()=>held(page)).toEqual({watches:1,locks:1});
 await expect(button(page,'Locate me')).toBeHidden();await expect(page.getByRole('region',{name:'Map panel'})).toBeHidden();
 // The turns change as the car goes.
 for(const metres of [20,40,60])await give(page,at(metres));await expect(view(page)).toContainText('Kasturba Road');
 for(const metres of [320,340,600,900,1000])await give(page,at(metres));await expect(view(page)).toContainText('Rajaram Mohan Roy Road');await expect(view(page)).toContainText(COPY.trip.estimate);await expect(view(page)).toContainText('About');await shot('3-following');
 for(const selector of ['.drive-far','.drive-street','.drive-bar strong'])expect(await contrast(page,selector),selector).toBeGreaterThanOrEqual(7);
 for(const name of [LABEL.endTrip,LABEL.wholeRoute])expect(Math.min(...Object.values(await button(page,name).boundingBox().then(b=>({w:b!.width,h:b!.height}))))).toBeGreaterThanOrEqual(52);
 // The list of turns, the whole route, and back to the car.
 await view(page).getByRole('button',{name:/Show all turns/}).click();await expect(page.getByRole('list',{name:LABEL.turnsAhead}).getByRole('listitem')).not.toHaveCount(0);await shot('4-turns');await view(page).getByRole('button',{name:/Show all turns/}).click();
 await button(page,LABEL.wholeRoute).click();await expect(button(page,LABEL.recentre)).toBeVisible();await shot('5-whole-route');await button(page,LABEL.recentre).click();await expect(button(page,LABEL.recentre)).toHaveCount(0);
 // Back only asks.
 await page.goBack();const question=page.getByRole('alertdialog',{name:COPY.trip.leave});await expect(question).toBeVisible();await expect(question.getByRole('button',{name:LABEL.goOn})).toBeFocused();await shot('6-back');await question.getByRole('button',{name:LABEL.goOn}).click();await expect(question).toHaveCount(0);await expect(view(page)).toBeVisible();
 // Off the route, and the new route takes the place of the old one only when it is here.
 const point=at(1000).point as [number,number],aside=offset(point,150,150) as [number,number];
 for(let i=0;i<4;i++){await give(page,{point:aside});if(i<3)await page.waitForTimeout(1900);}
 await expect(view(page)).toContainText(COPY.trip.offRoute);await shot('7-off-route');expect(asked).toHaveLength(1);
 await button(page,LABEL.newRouteFromHere).click();await expect.poll(()=>asked.length).toBe(2);expect(asked[1].locations[0]).toEqual({lon:aside[0],lat:aside[1]});expect(asked[1].locations[1]).toEqual(asked[0].locations[1]);
 await expect(view(page)).toHaveAttribute('data-phase','waiting');await give(page,{point:aside});await expect(view(page)).toHaveAttribute('data-phase','following');
 for(const metres of [1300,1700,2200,2600]){await give(page,at(metres));await give(page,at(metres+20));}await shot('8-new-route');
 for(const metres of [2700,2800,2860,2890])await give(page,at(metres));await expect(view(page)).toContainText(COPY.trip.arrived);await expect.poll(()=>held(page)).toEqual({watches:0,locks:0});await shot('9-arrived');
 await button(page,LABEL.done).click();await expect(view(page)).toHaveCount(0);await expect(page.getByRole('region',{name:'Map panel'})).toBeVisible();await expect(page.getByRole('button',{name:/^Start/})).toBeFocused();
 // Nothing of where the car was is in the address, the history or the storage.
 const kept=await page.evaluate(()=>location.href+JSON.stringify(history.state)+JSON.stringify({...localStorage})+JSON.stringify({...sessionStorage}));for(const value of [aside,point].flat())expect(kept).not.toContain(value.toFixed(4));
 expect(errors).toEqual([]);expect(unknown).toEqual([]);
});
test('End stops the reading at once, a second trip needs no words, and with larger text and less motion it still fits',async({page},info)=>{
 await page.emulateMedia({reducedMotion:'reduce'});await device(page);await serve(page);await page.addInitScript(()=>localStorage.setItem('maps.hints-seen.v1','["first-trip"]'));await directions(page);
 await page.addStyleTag({content:'html{font-size:200%}'});await page.getByRole('button',{name:/^Start/}).click();await expect.poll(async()=>(await held(page)).watches).toBe(1);await give(page,steps[0].reading);await give(page,at(100));
 await expect(view(page)).toBeVisible();await expect(page.getByLabel('Map view')).toContainText('bearing 0.0');await picture(page,info.outputPath('large-text.png'));
 for(const part of [view(page).getByText('Kasturba Road').first(),button(page,LABEL.endTrip)])await expect(part).toBeInViewport({ratio:1});
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
 await button(page,LABEL.endTrip).click();expect(await held(page)).toEqual({watches:0,locks:0});await expect(view(page)).toHaveCount(0);
});
test('far from the route the page says how far and gets a route from there',async({page},info)=>{
 await device(page);const {asked}=await serve(page);await page.addInitScript(()=>localStorage.setItem('maps.hints-seen.v1','["first-trip"]'));await directions(page);
 const here=offset(at(1000).point as [number,number],300,300) as [number,number];await page.getByRole('button',{name:/^Start/}).click();await expect.poll(async()=>(await held(page)).watches).toBe(1);await give(page,{point:here});
 const from=button(page,LABEL.routeFromHere);await expect(from).toBeVisible();await expect(page.getByRole('alert').filter({hasText:'from this route'})).toBeVisible();expect(await held(page)).toEqual({watches:0,locks:0});await from.scrollIntoViewIfNeeded();await picture(page,info.outputPath('far-away.png'));
 await from.click();await expect.poll(()=>asked.at(-1)!.locations[0]).toEqual({lon:here[0],lat:here[1]});await expect(from).toHaveCount(0);await expect(view(page)).toHaveCount(0);
 await page.getByRole('button',{name:/^Start/}).click();await expect.poll(async()=>(await held(page)).watches).toBe(1);await give(page,{point:here});await expect(view(page)).toBeVisible();
});
