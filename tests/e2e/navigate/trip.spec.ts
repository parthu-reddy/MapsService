import {test,expect,type Page} from '@playwright/test';
import {COPY,LABEL} from '../../../apps/web/src/shell/copy';
import {drive,offset} from '../../map/drive.mjs';
import {device,directions,give,held,ROUTE,serve} from './fixture';

// One trip on the recorded route through central Bengaluru, with the positions of a made-up drive. No real person's trip.
const steps=drive(ROUTE as never),at=(metres:number)=>steps.find(s=>s.along>=metres)!.reading;
/** Along the road, no more than 100 m at a time: a car does not jump, and the page does not believe one that does. */
const go=async(p:Page,from:number,to:number)=>{for(let metres=from;metres<to;metres+=100)await give(p,at(metres));await give(p,at(to));};
const view=(p:Page)=>p.getByRole('region',{name:LABEL.drivingView}),button=(p:Page,name:string)=>p.getByRole('button',{name,exact:true});
const picture=async(p:Page,path:string)=>{await p.waitForTimeout(1300);await p.screenshot({path});};
const smallest=async(p:Page,name:string)=>{const box=(await button(p,name).boundingBox())!;return Math.min(box.width,box.height);};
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
 const start=page.getByRole('button',{name:/^Start/});await start.scrollIntoViewIfNeeded();expect(await contrast(page,'.route-start small')).toBeGreaterThanOrEqual(4.5);expect((await start.boundingBox())!.height).toBeGreaterThanOrEqual(48);await shot('1-start');
 await start.click();const words=page.getByRole('dialog',{name:LABEL.beforeYouStart});await expect(words).toContainText(COPY.trip.safety);await expect(words).toContainText(COPY.trip.leaves);await shot('2-first-words');expect(await held(page)).toEqual({watches:0,locks:0});
 await words.getByRole('button',{name:LABEL.startTrip,exact:true}).click();await expect.poll(async()=>(await held(page)).watches).toBe(1);
 await give(page,steps[0].reading);await expect(view(page)).toBeVisible();await expect.poll(()=>held(page)).toEqual({watches:1,locks:1});
 await expect(button(page,'Locate me')).toBeHidden();await expect(page.getByRole('region',{name:'Map panel'})).toBeHidden();
 // The turns change as the car goes.
 for(const metres of [20,40,60])await give(page,at(metres));await expect(view(page)).toContainText('Kasturba Road');
 for(const metres of [320,340,600,900,1000])await give(page,at(metres));await expect(view(page)).toContainText('Rajaram Mohan Roy Road');await expect(view(page)).toContainText(COPY.trip.estimate);await expect(view(page)).toContainText('About');await shot('3-following');
 for(const selector of ['.drive-far','.drive-street','.drive-bar strong'])expect(await contrast(page,selector),selector).toBeGreaterThanOrEqual(7);
 for(const name of [LABEL.endTrip,LABEL.wholeRoute])expect(await smallest(page,name),name).toBeGreaterThanOrEqual(52);
 // The list of turns, the whole route, and back to the car.
 await view(page).getByRole('button',{name:/Show all turns/}).click();await expect(page.getByRole('list',{name:LABEL.turnsAhead}).getByRole('listitem')).not.toHaveCount(0);await shot('4-turns');await view(page).getByRole('button',{name:/Show all turns/}).click();
 await button(page,LABEL.wholeRoute).click();await expect(button(page,LABEL.recentre)).toBeVisible();expect(await smallest(page,LABEL.recentre)).toBeGreaterThanOrEqual(52);await shot('5-whole-route');{const [banner,side,car]=await Promise.all(['.drive-banner','.drive-side','.trip-car'].map(async part=>(await page.locator(part).boundingBox())!));expect(car.y).toBeGreaterThan(banner.y+banner.height);expect(car.y+car.height,'the car is above the buttons and the scale').toBeLessThanOrEqual(side.y);}await button(page,LABEL.recentre).click();await expect(button(page,LABEL.recentre)).toHaveCount(0);
 // Back only asks.
 await page.goBack();const question=page.getByRole('alertdialog',{name:LABEL.leaveTrip});await expect(question).toBeVisible();await expect(question.getByRole('button',{name:LABEL.goOn})).toBeFocused();await shot('6-back');await question.getByRole('button',{name:LABEL.goOn}).click();await expect(question).toHaveCount(0);await expect(view(page)).toBeVisible();
 // Off the route a new one comes by itself: asked for once, with the place and the direction, and the old one stays until it is here.
 const point=at(1000).point as [number,number],aside=offset(point,150,150) as [number,number],off={point:aside,speed:9,heading:45};expect(asked).toHaveLength(1);
 for(let i=0;i<4;i++){await give(page,off);if(i<3)await page.waitForTimeout(1900);}
 await expect(view(page)).toContainText(COPY.trip.offRoute);await expect(button(page,LABEL.tryAgain)).toHaveCount(0);await shot('7-off-route');
 await expect.poll(async()=>{await give(page,off);return asked.length;},{intervals:[500],timeout:9000}).toBe(2);
 expect(asked[1].locations).toEqual([{lon:aside[0],lat:aside[1],heading:45},asked[0].locations[1]]);expect(asked[1].alternatives).toBe(false);
 await expect(view(page)).toHaveAttribute('data-phase','following');await expect(page.locator('.drive-new')).toHaveText(COPY.trip.newRoute);await expect(page.locator('.driving [aria-live=polite]')).toContainText(COPY.trip.newRoute);await shot('7b-new-route-told');
 await go(page,1400,2600);await shot('8-new-route');
 await go(page,2700,2890);for(const {reading} of steps.slice(-6))await give(page,reading);await expect(view(page)).toContainText(COPY.trip.arrived);await expect.poll(()=>held(page)).toEqual({watches:0,locks:0});await shot('9-arrived');
 await button(page,LABEL.done).click();await expect(view(page)).toHaveCount(0);await expect(page.getByRole('region',{name:'Map panel'})).toBeVisible();await expect(page.getByRole('button',{name:/^Start/})).toBeFocused();
 // Nothing of where the car was is in the address, the history or the storage.
 const kept=await page.evaluate(()=>location.href+JSON.stringify(history.state)+JSON.stringify({...localStorage})+JSON.stringify({...sessionStorage}));for(const value of [aside,point].flat())expect(kept).not.toContain(value.toFixed(4));
 expect(errors).toEqual([]);expect(unknown).toEqual([]);
});
test('End stops the reading at once, a second trip needs no words, and with larger text and less motion it still fits',async({page},info)=>{
 await page.emulateMedia({reducedMotion:'reduce'});await device(page);await serve(page);await page.addInitScript(()=>localStorage.setItem('maps.hints-seen.v1','["trip-words"]'));await directions(page);
 await page.addStyleTag({content:'html{font-size:200%}'});await page.getByRole('button',{name:/^Start/}).click();await expect.poll(async()=>(await held(page)).watches).toBe(1);await give(page,steps[0].reading);await give(page,at(100));
 await expect(view(page)).toBeVisible();await expect(page.getByLabel('Map view')).toContainText('bearing 0.0');await picture(page,info.outputPath('large-text.png'));
 // The car stands between the banner and the bar, however high they are.
 const [banner,bar,car]=await Promise.all(['.drive-banner','.drive-bar','.trip-car'].map(async part=>(await page.locator(part).boundingBox())!));expect(car.y).toBeGreaterThanOrEqual(banner.y+banner.height);expect(car.y+car.height).toBeLessThanOrEqual(bar.y);
 for(const part of [view(page).getByText('Kasturba Road').first(),button(page,LABEL.endTrip)])await expect(part).toBeInViewport({ratio:1});
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
 await button(page,LABEL.endTrip).click();expect(await held(page)).toEqual({watches:0,locks:0});await expect(view(page)).toHaveCount(0);
});
test('far from the route the page says how far and gets a route from there',async({page},info)=>{
 await device(page);const {asked}=await serve(page);await page.addInitScript(()=>localStorage.setItem('maps.hints-seen.v1','["trip-words"]'));await directions(page);
 const here=offset(at(1000).point as [number,number],300,300) as [number,number];await page.getByRole('button',{name:/^Start/}).click();await expect.poll(async()=>(await held(page)).watches).toBe(1);await give(page,{point:here});
 const from=button(page,LABEL.routeFromHere);await expect(from).toBeVisible();await expect(page.getByRole('alert').filter({hasText:'from this route'})).toBeVisible();expect(await held(page)).toEqual({watches:0,locks:0});await from.scrollIntoViewIfNeeded();await picture(page,info.outputPath('far-away.png'));
 await from.click();await expect.poll(()=>asked.at(-1)!.locations[0]).toEqual({lon:here[0],lat:here[1]});await expect(from).toHaveCount(0);await expect(view(page)).toHaveCount(0);
 await page.getByRole('button',{name:/^Start/}).click();await expect.poll(async()=>(await held(page)).watches).toBe(1);await give(page,{point:here});await expect(view(page)).toBeVisible();
});
for(const theme of ['light','dark'] as const)test('when no route comes the page says so, stops after three requests, and Try again asks once more, '+theme,async({page},info)=>{
 test.setTimeout(150000);await page.emulateMedia({colorScheme:theme});await device(page);const {asked,state}=await serve(page);await page.addInitScript(()=>localStorage.setItem('maps.hints-seen.v1','["trip-words"]'));await directions(page);
 if(theme==='dark')await page.evaluate(()=>document.documentElement.classList.add('dark'));
 const off={point:offset(at(1000).point as [number,number],150,150),speed:9,heading:45},until=(text:string)=>expect.poll(async()=>{await give(page,off);return view(page).textContent();},{intervals:[700],timeout:50000}).toContain(text);
 await page.getByRole('button',{name:/^Start/}).click();await expect.poll(async()=>(await held(page)).watches).toBe(1);await give(page,at(100));await expect(view(page)).toBeVisible();await go(page,200,1000);
 state.busy=true;await until(COPY.trip.notYet);expect(asked).toHaveLength(2);await picture(page,info.outputPath('no-route-yet-'+theme+'.png'));
 await until(COPY.trip.noRoute);expect(asked).toHaveLength(4);expect(await smallest(page,LABEL.tryAgain)).toBeGreaterThanOrEqual(52);await picture(page,info.outputPath('no-route-'+theme+'.png'));
 state.busy=false;await button(page,LABEL.tryAgain).click();await expect.poll(async()=>{await give(page,off);return asked.length;},{intervals:[700],timeout:20000}).toBe(5);await expect(view(page)).toHaveAttribute('data-phase','following');
});
