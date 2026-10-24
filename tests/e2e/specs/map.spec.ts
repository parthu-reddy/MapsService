import {test,expect} from './fixtures';
test('P02-T002/T003 actual cartographic layers render using only local tile/font assets',async({page,audit})=>{
  await page.goto(process.env.MAPS_E2E_MAP_URL!);await page.locator('aside summary').click();
  await expect(page.getByRole('status')).toContainText('Roads, water, buildings and labels are visible');
  const observed=JSON.parse(await page.locator('#observed').innerText());
  for(const name of ['roads','water','buildings','place-labels','road-labels'])expect(observed[name].length,name).toBeGreaterThan(0);
  expect(observed['place-labels'].some((f:any)=>f.properties.name==='ಪರೀಕ್ಷೆ / परीक्षण')).toBe(true);
  expect(observed.roads.some((f:any)=>f.properties.name==='Low Corridor')).toBe(true);
  expect(audit.unexpected).toEqual([]);expect(audit.requests.some(r=>r.url.includes('/fixture/14/'))).toBe(true);
  expect(audit.requests.some(r=>r.url.includes('/fonts/') || r.url.includes('/font/'))).toBe(true);
  await page.getByRole('button',{name:'Zoom in',exact:true}).click();await expect(page.getByRole('status')).not.toContainText('Map error');
});

test('P01/P02 actual Bengaluru OSM streets and buildings render from the verified sample',async({page,audit})=>{
  await page.goto(process.env.MAPS_E2E_ACTUAL_URL!);await page.locator('aside summary').click();
  await expect(page.getByRole('status')).toHaveText('Actual Bengaluru streets, buildings and road labels are visible.');
  const observed=JSON.parse(await page.locator('#observed').innerText());
  expect(observed.roads.length).toBeGreaterThan(0);expect(observed.buildings.length).toBeGreaterThan(0);expect(observed['road-labels'].length).toBeGreaterThan(0);
  expect(observed.roads.some((f:any)=>['Kasturba Road','Vittal Mallya Road'].includes(f.properties.name))).toBe(true);
  await expect(page.getByText(/full India tiles have not been built/)).toBeVisible();
  expect(audit.requests.some(r=>r.url.includes('/bengaluru/14/'))).toBe(true);
  expect(audit.unexpected).toEqual([]);
});
