import {expect,type Page} from '@playwright/test';

/** How every spec of the product's own page moves around the shell: one sheet, one level of it shown at a time. */
export type Level='home'|'results'|'directions'|'layers'|'pin-code'|'studio'|'account';
const TITLES:Record<Level,string>={home:'Explore',results:'Search',directions:'Directions',layers:'Layers','pin-code':'PIN codes',studio:'Studio',account:'Your account'};
/** The accessible name of the control that opens each level. PIN codes and Studio are buttons on the home level. */
const OPENERS:Record<Exclude<Level,'home'>,string|RegExp>={results:'Search places or PIN codes',directions:'Directions',layers:'Layers','pin-code':'PIN codes',studio:'Studio',account:/^Account(, needs attention)?$/};
export const sheet=(p:Page)=>p.getByRole('region',{name:'Map panel'});
export const title=(p:Page)=>sheet(p).getByRole('heading',{level:1});
export const opener=(p:Page,level:Exclude<Level,'home'>)=>p.getByRole('button',{name:OPENERS[level],exact:typeof OPENERS[level]==='string'});
export const backButton=(p:Page)=>sheet(p).getByRole('button',{name:'Back',exact:true});
/** The sheet slides to its place; wait for it to rest before measuring or tapping the map. */
export const rest=(p:Page)=>p.waitForTimeout(600);

/** A phone's sheet may open as a strip; show what the level holds. A desktop card has no grip to wait for. */
export async function raise(p:Page){
 if(p.viewportSize()!.width>=768)return;
 // Waited for, not counted: just after a resize the card may not have become a bottom sheet yet.
 const grip=p.getByRole('button',{name:/^(Expand|Collapse) panel$/});await expect(grip).toBeVisible();
 if(await grip.getAttribute('aria-expanded')==='false'){await grip.click();await rest(p);}
}
export async function goHome(p:Page){
 await expect(title(p)).toBeVisible();
 while(await title(p).textContent()!==TITLES.home){
  const before=await title(p).textContent();await backButton(p).click();await expect(title(p)).not.toHaveText(before!);
 }
}
/** Shows a level by its own control, whatever level is showing now, and leaves its content in view. */
export async function openLevel(p:Page,level:Level){
 await expect(title(p)).toBeVisible();
 const now=await title(p).textContent();
 if(now!==TITLES[level]){
  // The home level holds two of the openers, and a full sheet covers the rest on a phone.
  if(level==='home'||level==='pin-code'||level==='studio'||now===TITLES.studio||now===TITLES.account)await goHome(p);
  if(level!=='home'){if(level==='pin-code'||level==='studio')await raise(p);await opener(p,level).click();}
  await expect(title(p)).toHaveText(TITLES[level]);await rest(p);
 }
 await raise(p);
}
/** The map style is a choice on the layers level; the caller says which level to come back to. */
export async function chooseStyle(p:Page,style:'Auto'|'Light'|'Dark',back?:Level){
 await openLevel(p,'layers');await p.getByRole('radio',{name:style,exact:true}).click();
 if(back)await openLevel(p,back);
}
/** A pin at the map's centre, and the card about it. */
export async function dropPinAt(p:Page,longitude:string|number,latitude:string|number){
 await openLevel(p,'home');
 await p.getByLabel('Longitude',{exact:true}).fill(String(longitude));await p.getByLabel('Latitude',{exact:true}).fill(String(latitude));
 await p.getByRole('button',{name:'Show coordinate',exact:true}).click();await p.getByRole('button',{name:'Drop pin at map centre',exact:true}).click();
 await expect(title(p)).toHaveText("What's here");await raise(p);
}
/** The middle of the map left free by the sheet: a tap or a click there reaches the map, not a panel. */
export async function freeCentre(p:Page){
 await rest(p);
 const size=p.viewportSize()!,card=(await sheet(p).boundingBox())!,wide=size.width>=768;
 return wide?{x:(card.x+card.width+size.width)/2,y:size.height/2}:{x:size.width/2,y:(84+card.y)/2};
}
/** One zoom step: a desktop has the button; a phone has none, so the focused map takes the key. */
export async function zoomIn(p:Page,timeout?:number){
 if(p.viewportSize()!.width>=768){await p.getByRole('button',{name:'Zoom in',exact:true}).click({timeout});return;}
 await p.locator('.map-canvas canvas').focus();await p.keyboard.press('+');
}
/** For a screenshot whose pixels are the oracle: the sheet and controls float over the map and are not part of it. */
export const MAP_ONLY='.shell>:not(.map-stage){visibility:hidden!important}';
/** Takes the canvas's graphics context away for real; `window.restoreTestGraphics()` gives it back. */
export async function contextLoss(p:Page,selector:string){return p.locator(selector).evaluate((canvas:HTMLCanvasElement)=>{const gl=canvas.getContext('webgl2');const ext=gl?.getExtension('WEBGL_lose_context');if(!ext)throw Error('WEBGL_lose_context unsupported in this pinned browser');(window as any).restoreTestGraphics=()=>ext.restoreContext();ext.loseContext();});}
/** Retry is offered only while the map has failed, so a healthy map is rebuilt by really losing its graphics first.
 * `beforeRetry` runs between the failure and the press, for a measurement that starts at the press. */
export async function rebuildMap(p:Page,beforeRetry?:()=>Promise<unknown>){
 await contextLoss(p,'.map-canvas canvas');await expect(p.getByRole('status',{name:'Map status'})).toContainText('Map graphics were interrupted');
 await beforeRetry?.();await p.getByRole('button',{name:'Retry map',exact:true}).click();
}
