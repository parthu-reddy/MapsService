import type {CDPSession,Page} from '@playwright/test';

// The counter includes listeners of objects not yet collected, which spiked by 40-58 in single samples while nodes,
// map listeners and key handlers stayed flat. The budget is about retained ones: the lowest of a few collected reads.
export async function retainedDOM(page:Page,cdp:CDPSession){
 let low=await cdp.send('Memory.getDOMCounters');
 for(let i=0;i<4;i++){
  await page.waitForTimeout(500);await cdp.send('HeapProfiler.collectGarbage');
  const next=await cdp.send('Memory.getDOMCounters');if(next.jsEventListeners<low.jsEventListeners)low=next;
 }
 return low;
}
