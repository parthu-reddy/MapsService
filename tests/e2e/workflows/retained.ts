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

export type GraphicsReading={cycle:number;bytes:number};
/**
 * Memory a browser's graphics process keeps over a run: the median growth per cycle between every pair of readings, times
 * the cycles between the first and the last. Single readings swing by tens of MB and the first by hundreds, so no one
 * reading, high or low, may decide. A steady leak counts in full: L bytes per cycle over C cycles gives L*C.
 */
export function retainedGrowth(readings:GraphicsReading[]):number{
 if(readings.length<6)throw new Error(`Six graphics-memory readings needed, got ${readings.length}`);
 if(readings.some((r,i)=>!Number.isSafeInteger(r.bytes)||r.bytes<=0||!Number.isSafeInteger(r.cycle)||i>0&&r.cycle<=readings[i-1].cycle))throw new Error('Graphics-memory readings must be positive and in cycle order');
 const rates=readings.flatMap((a,i)=>readings.slice(i+1).map(b=>(b.bytes-a.bytes)/(b.cycle-a.cycle))).sort((a,b)=>a-b),half=rates.length>>1;
 return (rates.length%2?rates[half]:(rates[half-1]+rates[half])/2)*(readings.at(-1)!.cycle-readings[0].cycle);
}
