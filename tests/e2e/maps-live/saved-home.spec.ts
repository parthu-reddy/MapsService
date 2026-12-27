import {expect,test,type BrowserContext,type Page} from '@playwright/test';
import {fixtureOwner,logout,origin,signIn,uuid} from './fixtures';
import {expectHome,goHome,leaveSearch,openLevel,searchField,stopField,title} from '../shell';

// A crossing of Bengaluru's map; no real person's home.
const HOME={point:[77.5946,12.9716],name:'My first flat'} as const;
const RECENT='maps.recent-searches.v1';
type Kept={id:string;revision:number;kind:string;label:string;point:[number,number]};
const kept=async(context:BrowserContext):Promise<Kept[]>=>{
 const answer=await context.request.get(origin+'/api/v1/places');expect(answer.status()).toBe(200);
 return (await answer.json()).items;
};
const mapReady=(page:Page)=>expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText(/map ready\.$/,{timeout:25000});
/** What this browser itself still holds, of every kind a page can read. */
const held=(page:Page)=>page.evaluate(()=>JSON.stringify([{...localStorage},{...sessionStorage},history.state,location.href]));
const homeRow=(page:Page)=>page.getByRole('option').filter({hasText:/^Home/});

test('a signed-in visitor saves Home, finds it in the search bar, goes there and leaves no trace',async({page,context})=>{
 await fixtureOwner();
 // The link opens the map there, and P drops a pin in its middle: the way to a card that needs no search service.
 await page.goto(origin+`/?lon=${HOME.point[0]}&lat=${HOME.point[1]}&z=16`);await mapReady(page);
 await signIn(page);const before=await kept(context);expect(before.filter(p=>p.kind==='home'),'The synthetic account must start without a Home').toEqual([]);
 try{
  await goHome(page);await page.locator('.map-canvas canvas').focus();await page.keyboard.press('p');
  await expect(title(page)).toHaveText("What's here");
  await page.getByRole('button',{name:'Save',exact:true}).click();
  await page.getByLabel('Saved place name',{exact:true}).fill(HOME.name);
  await page.getByRole('button',{name:'Save as Home',exact:true}).click();
  await expect(page.getByText('Saved as Home',{exact:true})).toBeVisible();
  const saved=(await kept(context)).filter(p=>p.kind==='home');expect(saved).toHaveLength(1);expect(saved[0].id).toMatch(uuid);expect(saved[0].label).toBe(HOME.name);
  expect(saved[0].point[0]).toBeCloseTo(HOME.point[0],3);expect(saved[0].point[1]).toBeCloseTo(HOME.point[1],3);

  await page.reload();await mapReady(page);await goHome(page);
  await searchField(page).click();await expect(homeRow(page)).toContainText(HOME.name);
  await searchField(page).fill('first fl');await expect(homeRow(page)).toHaveCount(1);
  await homeRow(page).click();await expect(leaveSearch(page)).toHaveCount(0);
  await expect(page.getByText('Saved as Home',{exact:true})).toBeVisible();
  await page.getByRole('button',{name:'Directions to here',exact:true}).click();
  await expect(title(page)).toHaveText('Directions');await expect(stopField(page,2)).not.toHaveValue('');
  expect(await page.evaluate(key=>localStorage.getItem(key),RECENT)??'','Home must not join the recent searches').not.toContain(HOME.name);

  await goHome(page);await searchField(page).click();await homeRow(page).click();
  await page.getByRole('button',{name:'Remove from your places',exact:true}).click();
  await expect(page.getByRole('button',{name:'Save',exact:true})).toBeVisible();expect(await kept(context)).toEqual(before);
  await page.getByRole('button',{name:'Undo',exact:true}).click();await expect(page.getByText('Saved as Home',{exact:true})).toBeVisible();

  await openLevel(page,'account');await page.getByRole('button',{name:'Sign out',exact:true}).click();
  await expect(page.getByRole('button',{name:'Sign in',exact:true})).toBeVisible();
  await goHome(page);await expectHome(page);await searchField(page).click();
  await expect(page.getByRole('option').filter({hasText:'Add your home'})).toBeVisible();
  await expect(page.locator('body')).not.toContainText(HOME.name);expect(await held(page)).not.toContain(HOME.name);
  expect((await context.request.get(origin+'/api/v1/places')).status()).toBe(401);
 }finally{
  await logout(context);
  await page.goto(origin+'/');await mapReady(page);await signIn(page);
  for(const place of await kept(context))if(!before.some(p=>p.id===place.id)){
   const {csrf}=await (await context.request.get(origin+'/api/v1/maps-session/session')).json();
   const gone=await context.request.post(origin+'/api/v1/places/'+place.id+'/archive',{data:{},headers:{Origin:origin,'X-CSRF-Token':csrf,'If-Match':`"place:${place.id}:${place.revision}"`,'Idempotency-Key':crypto.randomUUID()}});
   expect(gone.status()).toBe(200);
  }
  expect(await kept(context)).toEqual(before);await logout(context);
 }
});
