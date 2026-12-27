import {expect,type Page,type Route} from '@playwright/test';
import {PNG} from 'pngjs';
import {COPY} from '../../apps/web/src/shell/copy';

/** How every spec of the product's own page moves around the shell: the map with its one search bar, and one sheet that
 * shows one level at a time. At home, and while the bar is open, there is no sheet. */
export type Level='home'|'search'|'directions'|'layers'|'pin-code'|'studio'|'account';
type OnSheet=Exclude<Level,'home'|'search'>;
const TITLES:Record<OnSheet,string>={directions:'Directions',layers:'Layers','pin-code':'PIN codes',studio:'Studio',account:'Your account'};
/** The accessible name of the control that opens each level. Studio is a button of the account level, for a signed-in
 * account; the PIN level has no opener of its own, see openPIN. */
const OPENERS:Record<Exclude<OnSheet,'pin-code'>,string|RegExp>={directions:'Directions',layers:'Layers',studio:'Open Studio',account:/^Account(, needs attention)?$/};
/** Only there while a level is on it. */
export const sheet=(p:Page)=>p.getByRole('region',{name:'Map panel'});
/** What the sheet shows: a level's title, or on a card the name of its place. */
export const title=(p:Page)=>sheet(p).getByRole('heading',{level:1});
export const opener=(p:Page,level:Exclude<OnSheet,'pin-code'>)=>p.getByRole('button',{name:OPENERS[level],exact:typeof OPENERS[level]==='string'});
export const backButton=(p:Page)=>sheet(p).getByRole('button',{name:'Back',exact:true});
export const searchField=(p:Page)=>p.getByRole('combobox',{name:'Search places, addresses, PIN codes',exact:true});
/** Ends the open search and gives the map back; it is there only while the bar is open. */
export const leaveSearch=(p:Page)=>p.getByRole('button',{name:'Back to the map',exact:true});
/** What closes the card on screen: its own cross, or beside a desktop's search bar the bar's. */
export const closeCard=(p:Page)=>sheet(p).getByRole('button',{name:'Close',exact:true}).or(p.locator('.shell[data-shape=card]:has(.card-close) .search-bar').getByRole('button',{name:'Clear search',exact:true})).filter({visible:true});
/** The sheet slides to its place; wait for it to rest before measuring or tapping the map. */
export const rest=(p:Page)=>p.waitForTimeout(600);
/** Only the map and what floats over it. */
export async function expectHome(p:Page){await expect(sheet(p)).toHaveCount(0);await expect(leaveSearch(p)).toHaveCount(0);await expect(searchField(p)).toBeVisible();}

/** A phone's sheet may open as a strip; show what the level holds. A desktop card has no grip to wait for. */
export async function raise(p:Page){
 if(p.viewportSize()!.width>=768)return;
 // Waited for, not counted: just after a resize the card may not have become a bottom sheet yet.
 const grip=p.getByRole('button',{name:/^(Expand|Collapse) panel$/});await expect(grip).toBeVisible();
 if(await grip.getAttribute('aria-expanded')==='false'){await grip.click();await rest(p);}
}
/** Closes whatever is open, by the sheet's own buttons: a card closes at once, a level goes back to the one before. */
export async function goHome(p:Page){
 await expect(searchField(p).or(sheet(p)).first()).toBeAttached();
 for(let steps=0;steps<12;steps++){
  if(await leaveSearch(p).isVisible()){await leaveSearch(p).click();await expect(leaveSearch(p)).toHaveCount(0);continue;}
  if(!await title(p).isVisible())break;
  const before=await title(p).textContent(),close=closeCard(p);
  await (await close.isVisible()?close:backButton(p)).click();await expect(title(p).filter({hasText:before!})).toHaveCount(0);
 }
 await expectHome(p);
}
/** Shows a level by its own control, whatever is showing now, and leaves its content in view. */
export async function openLevel(p:Page,level:Level){
 if(level==='home')return goHome(p);
 if(level==='search'){
  if(await leaveSearch(p).isVisible())return;
  // A full sheet covers the bar on a phone.
  if(p.viewportSize()!.width<768)await goHome(p);
  await searchField(p).click();await expect(leaveSearch(p)).toBeVisible();return;
 }
 const now=await title(p).isVisible()?await title(p).textContent():null;
 if(now!==TITLES[level]){
  // The PIN level is only ever returned to, over the levels opened from it.
  if(level==='pin-code')while(await title(p).textContent()!==TITLES[level]){const before=await title(p).textContent();await backButton(p).click();await expect(title(p)).not.toHaveText(before!);}
  else{
   if(now===null||now===TITLES.studio||now===TITLES.account)await goHome(p);
   if(level==='studio')await openLevel(p,'account');
   await opener(p,level).click();
  }
  await expect(title(p)).toHaveText(TITLES[level]);await rest(p);
 }
 await raise(p);
}
/** Types into the search field and presses Enter, as a visitor does. */
export async function searchFor(p:Page,text:string){await openLevel(p,'search');await searchField(p).fill(text);await searchField(p).press('Enter');}
/** The PIN level, by the search a visitor makes for the code. */
export async function openPIN(p:Page,code:string){
 await searchFor(p,code);await p.getByRole('button',{name:'Show boundary',exact:true}).click();
 await expect(title(p)).toHaveText(TITLES['pin-code']);await rest(p);await raise(p);
}
/** Stop fields are named by their place in the route: Start, Stop 2, …, Destination. */
export const stopField=(p:Page,n:number)=>p.locator('.route-stops').getByRole('combobox').nth(n-1);
/** Sets a stop to an exact coordinate. The prefix leaves no doubt about the order of the numbers. */
export async function typeStop(p:Page,n:number,longitude:string|number,latitude:string|number){
 await openLevel(p,'directions');await stopField(p,n).fill(`lonlat:${longitude},${latitude}`);await stopField(p,n).press('Enter');
}
/** The map style is a choice on the layers level; the caller says which level to come back to. */
export async function chooseStyle(p:Page,style:'Auto'|'Light'|'Dark',back?:Level){
 await openLevel(p,'layers');await p.getByRole('radio',{name:style,exact:true}).click();
 if(back)await openLevel(p,back);
}
/** A pin at an exact point, by the search a visitor makes for a coordinate, and the card about it. */
export async function dropPinAt(p:Page,longitude:string|number,latitude:string|number){
 await searchFor(p,`lonlat:${longitude},${latitude}`);await p.getByRole('button',{name:"What's here",exact:true}).click();
 await expect(title(p)).toHaveText("What's here");await raise(p);
}
/** The dialog that lists the keys, and with them what a pointer can reach on the map: "In this view" and a pin at the centre. */
export async function openHelp(p:Page){
 await openLevel(p,'layers');await p.getByRole('button',{name:'Keyboard shortcuts',exact:true}).click();
 const help=p.getByRole('dialog',{name:'Keyboard shortcuts'});await expect(help).toBeVisible();return help;
}
/** The middle of the map left free by the sheet: a tap or a click there reaches the map, not a panel. */
export async function freeCentre(p:Page){
 await rest(p);
 const size=p.viewportSize()!,wide=size.width>=768,card=await sheet(p).isVisible()?await sheet(p).boundingBox():null;
 if(!card)return {x:size.width/2,y:size.height/2};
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
 await contextLoss(p,'.map-canvas canvas');await expect(p.getByRole('status',{name:'Map status'})).toHaveText(COPY.map.lostGraphics);
 await beforeRetry?.();await p.getByRole('button',{name:'Retry map',exact:true}).click();
}
/** Pixels of the map in the colour the page marks a found place or a chosen route with, which the theme decides.
 * Stop pins are left out: they share the colour. */
export const markedPixels=async(p:Page)=>pixels(p,await themeColour(p,'--color-maps-accent-ink'));
/** A colour of the theme now shown, as the canvas paints it. */
export const themeColour=(p:Page,token:string)=>p.evaluate(name=>{const c=document.createElement('canvas').getContext('2d')!;c.fillStyle=getComputedStyle(document.documentElement).getPropertyValue(name).trim();c.fillRect(0,0,1,1);return [...c.getImageData(0,0,1,1).data].slice(0,3);},token);
export async function pixels(p:Page,[r,g,b]:number[]){
 const png=PNG.sync.read(await p.locator('.map-canvas').screenshot({style:MAP_ONLY+'.maplibregl-marker{visibility:hidden!important}'}));
 let n=0;for(let i=0;i<png.data.length;i+=4)if(Math.abs(png.data[i]-r)<4&&Math.abs(png.data[i+1]-g)<4&&Math.abs(png.data[i+2]-b)<4)n++;return n;
}
/** The headers every real answer of a pinned release carries; without them the page refuses an answer unread. */
export const pinned=(route:Route)=>({'X-Maps-Release':/\/sets\/([0-9a-f]{64})\//.exec(route.request().url())![1],'X-Maps-Contract':'1'});
