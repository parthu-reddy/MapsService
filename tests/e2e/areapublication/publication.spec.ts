import {test,expect,url,status,open,loaded} from '../savedareas/fixtures';
import {chooseStyle,openLevel} from '../shell';

test('reviewed area publication previews only public records and withdrawal preserves the unsaved draft',async({page,audit},info)=>{
 await open(page);
 const fixture=await (await page.request.get(new URL('api/v1/areas/_publication-fixture',url).href)).json();
 await loaded(page,fixture.area_id);await expect(page.getByLabel('Area publication state',{exact:true})).toHaveText('draft');
 await page.getByLabel('Area name',{exact:true}).fill('Unsaved PRIVATE_DRAFT_CANARY');
 await page.getByRole('button',{name:'Publish saved area',exact:true}).click();await expect(status(page)).toContainText('Saved revision');await expect(page.getByLabel('Area publication state',{exact:true})).toHaveText('published');await expect(page.getByLabel('Area name',{exact:true})).toHaveValue('Unsaved PRIVATE_DRAFT_CANARY');
 const publicRequest=page.waitForRequest(r=>r.url().endsWith('/publication'));await page.getByRole('button',{name:'Preview published area',exact:true}).click();const request=await publicRequest;expect(request.headers()['cookie']).toBeUndefined();expect(request.headers()['authorization']).toBeUndefined();
 const preview=page.getByLabel('Public area preview',{exact:true});await expect(preview).toContainText('Browser complete approved area');await expect(preview).toContainText('BROWSER_PUBLIC_ORACLE');await expect(preview).toContainText('0.12345678901234567890123456789');await expect(preview).not.toContainText('BROWSER_PRIVATE_CANARY');await expect(preview).not.toContainText('PRIVATE_DRAFT_CANARY');
 await page.getByRole('button',{name:'Close area studio',exact:true}).click();await chooseStyle(page,'Dark');await expect(page.getByRole('status',{name:'Map status'})).toHaveText('Dark map ready.');await openLevel(page,'studio');await page.getByRole('button',{name:'Open area studio',exact:true}).click();await expect(preview).toContainText('BROWSER_PUBLIC_ORACLE');
 await page.screenshot({path:info.outputPath('publication-preview.png'),animations:'disabled'});
 await page.getByRole('button',{name:'Withdraw saved area',exact:true}).click();await expect(page.getByLabel('Area publication state',{exact:true})).toHaveText('draft');await expect(preview).toHaveCount(0);await expect(page.getByLabel('Area name',{exact:true})).toHaveValue('Unsaved PRIVATE_DRAFT_CANARY');
 const response=await page.request.get(new URL('api/v1/areas/'+fixture.area_id+'/publication',url).href);expect(response.status()).toBe(404);expect(response.headers()['cache-control']).toBe('no-store');
 await page.reload();await openLevel(page,'studio');await page.getByRole('button',{name:'Open area studio',exact:true}).click();await loaded(page,fixture.area_id);await expect(page.getByLabel('Area publication state',{exact:true})).toHaveText('draft');await expect(page.getByLabel('Area name',{exact:true})).toHaveValue('Browser complete approved area');
});
