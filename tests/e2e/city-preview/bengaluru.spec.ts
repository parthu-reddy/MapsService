import {test,expect} from '../specs/fixtures';
import fs from 'node:fs/promises';
import {PNG} from 'pngjs';

test('Bengaluru city preview supports neighbourhood browsing, visible buildings and actual camera controls',async({page,audit},info)=>{
 await page.goto(process.env.MAPS_E2E_ACTUAL_URL!);
 await expect(page.getByRole('heading',{name:'Bengaluru & surroundings'})).toBeVisible();
 await expect(page.locator('#map-status')).toContainText('Map ready');
 const initial=await page.getByLabel('Map position').innerText();
 const select=page.getByLabel('Jump to a place');
 for(const name of ['Whitefield','Electronic City','Kengeri','Yelahanka']){
  const option=select.locator('option').filter({hasText:new RegExp('^'+name+'$')});
  await expect(option).toHaveCount(1);
  await select.selectOption(await option.getAttribute('value') as string);
  const coordinates=JSON.parse(await option.getAttribute('value') as string);
  await expect(page.getByLabel('Map position')).toHaveText(coordinates[0].toFixed(5)+', '+coordinates[1].toFixed(5)+' · Zoom 14.0');
  await expect(page.locator('#map-status')).toContainText(/Map ready · [1-9]\d* building footprints/);
  await expect(page.getByLabel('Map position')).not.toHaveText(initial);
  await expect(page.getByLabel('Map position')).toContainText('Zoom 14.0');
 }
 await page.getByRole('button',{name:'City centre',exact:true}).click();
 await expect(page.getByLabel('Map position')).toHaveText('77.59460, 12.97160 · Zoom 14.0');
 await page.getByRole('button',{name:'Zoom in',exact:true}).click();
 await expect(page.getByLabel('Map position')).toContainText('Zoom 15.0');
 const beforeDrag=await page.getByLabel('Map position').innerText();
 const box=await page.locator('#map').boundingBox();expect(box).not.toBeNull();
 const x=box!.x+box!.width*.68,y=box!.y+box!.height*.5;
 await page.mouse.move(x,y);await page.mouse.down();await page.mouse.move(x+140,y+50,{steps:12});await page.mouse.up();
 await expect(page.getByLabel('Map position')).not.toHaveText(beforeDrag);
 await page.getByText('Coordinates and coverage',{exact:true}).click();
 const checkpoint=JSON.parse(await fs.readFile(process.env.MAPS_CITY_BUILDING_CHECKPOINT!,'utf8'));
 await page.getByRole('spinbutton',{name:'Longitude',exact:true}).fill(String(checkpoint.lon));
 await page.getByRole('spinbutton',{name:'Latitude',exact:true}).fill(String(checkpoint.lat));
 await page.getByRole('button',{name:'Go to coordinates',exact:true}).click();
 await expect(page.getByLabel('Map position')).toContainText('Zoom 16.5');
 await expect(page.locator('#map-status')).toHaveText(/Map ready · [1-9]\d* building footprints · [1-9]\d* building labels/);
 await page.mouse.click(box!.x+box!.width/2,box!.y+box!.height/2);
 await expect(page.locator('.maplibregl-popup-content')).toContainText('State Central Library');
 await page.screenshot({path:info.outputPath('bengaluru-buildings-and-name.png')});
 const image=PNG.sync.read(await page.screenshot({clip:{x:Math.floor(box!.width*.45),y:150,width:Math.floor(box!.width*.5),height:Math.min(650,Math.floor(box!.height)-200)}}));
 const colours=new Set<string>();for(let i=0;i<image.data.length;i+=16){colours.add(image.data.subarray(i,i+3).toString('hex'));}
 expect(colours.size,'Canvas contains rendered map/label colours').toBeGreaterThan(30);
 if(process.env.MAPS_CITY_ADDRESS_CHECKPOINTS){
  const source=JSON.parse(await fs.readFile(process.env.MAPS_CITY_ADDRESS_CHECKPOINTS,'utf8'));
  const details=page.getByRole('region',{name:'Map feature details',exact:true});
  await expect(details).toContainText('No address recorded for this feature.');
  await expect(details.locator('.address-fields')).toHaveCount(0);
  const labels:Record<string,string>={'addr:housename':'Building name','addr:housenumber':'House / building number','addr:street':'Street','addr:city':'City','addr:postcode':'PIN / postal code','addr:full':'Full address','addr:state':'State','addr:district':'District'};
  for(const key of ['building','address_point']){
   const point=source.checkpoints[key];
   await page.locator('.maplibregl-popup-close-button').click();
   await page.getByRole('spinbutton',{name:'Longitude',exact:true}).fill(String(point.lon));
   await page.getByRole('spinbutton',{name:'Latitude',exact:true}).fill(String(point.lat));
   await page.getByRole('button',{name:'Go to coordinates',exact:true}).click();
   await expect(page.getByLabel('Map position')).toHaveText(point.lon.toFixed(5)+', '+point.lat.toFixed(5)+' · Zoom 16.5');
   await expect(page.locator('#map-status')).toContainText('Map ready');
   await page.mouse.click(box!.x+box!.width/2,box!.y+box!.height/2);
   await expect(details.getByRole('heading',{level:2})).toHaveText(point.name);
   for(const [tag,value] of Object.entries(point.address)){
    const term=details.locator('dt').filter({hasText:new RegExp('^'+labels[tag]+'$')});
    await expect(term).toHaveCount(1);
    await expect(term.locator('xpath=following-sibling::dd[1]')).toHaveText(value as string);
   }
   await expect(details.locator('dd')).toHaveCount(Object.keys(point.address).length);
   await expect(details).not.toContainText('No address recorded');
   await page.screenshot({path:info.outputPath('bengaluru-address-'+key+'.png')});
  }
 }
 await page.getByRole('button',{name:'Whole city',exact:true}).click();
 await expect(page.locator('#map-status')).toContainText('Map ready');
 await expect(page.getByLabel('Map position')).not.toContainText('Zoom 16.5');
 expect(audit.requests.filter(r=>/\/bengaluru\/14\//.test(r.url)).length).toBeGreaterThan(8);
 expect(audit.unexpected).toEqual([]);
});
