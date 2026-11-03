import {test,expect} from '@playwright/test';
test('durable failed scheduled update retains old source age and last success',async({page},info)=>{
 const origin=process.env.MAPS_WORK_DASHBOARD_ORIGIN!;await page.goto(origin+'/freshness');await expect(page.getByRole('heading',{name:'Source freshness'})).toBeVisible();await expect(page.getByRole('status')).toHaveText('Source age: stale');
 for(const label of ['Source effective time','Source publication time','Acquisition time','Activation time','Last successful scheduled update','Latest scheduled attempt'])await expect(page.getByRole('rowheader',{name:label,exact:true})).toBeVisible();
 await expect(page.getByRole('row').filter({has:page.getByRole('rowheader',{name:'Source effective time',exact:true})})).toContainText('2020-01-02');await expect(page.getByRole('row').filter({has:page.getByRole('rowheader',{name:'Latest scheduled attempt',exact:true})})).toContainText('failed');
 const response=await page.request.get(origin+'/api/freshness'),body=await response.json();expect(response.status()).toBe(200);expect(body.source_age_state).toBe('stale');expect(Date.parse(body.last_success_at)).toBeLessThan(Date.parse(body.latest_attempt_at));expect(Date.parse(body.source_effective_at)).toBeLessThan(Date.parse(body.acquired_at));expect(body.production_admitted).toBe(false);
 await info.attach('current-freshness',{body:Buffer.from(JSON.stringify(body,null,2)),contentType:'application/json'});await page.screenshot({path:info.outputPath('freshness-after-failure.png'),fullPage:true});
});
