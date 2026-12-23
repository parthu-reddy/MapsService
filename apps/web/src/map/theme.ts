import type {Theme} from './model';

/** What the visitor asked for. The map and its links only ever show a Theme. */
export type StyleChoice=Theme|'auto';
export const PREFERS_DARK='(prefers-color-scheme: dark)';
export const shownStyle=(choice:StyleChoice,dark:boolean):Theme=>choice==='auto'?dark?'dark':'streets':choice;

/** A choice about how the map looks in this browser, not about its visitor. */
const STORED='maps.map-style.v1';
export function storedChoice():StyleChoice{try{const kept=localStorage.getItem(STORED);return kept==='streets'||kept==='dark'?kept:'auto';}catch{return 'auto';}}
export function keepChoice(choice:StyleChoice){try{localStorage.setItem(STORED,choice);}catch{/* storage disabled: the choice lasts for this page */}}

/** At start: a style in the opened link, else the remembered choice, else Auto. `search` is the link's own query, never
 * the view this tab recalls, which always names the style that was shown and so would end Auto. */
export function startChoice(search:string,parsed:Theme):StyleChoice{return new URLSearchParams(search).has('style')?parsed:storedChoice();}

/** The style the page opens in, known before the first paint: what the link names, else the remembered choice, else the
 * system's. */
export function startTheme(search:string,systemDark:boolean):Theme{
 return shownStyle(startChoice(search,new URLSearchParams(search).get('style')==='dark'?'dark':'streets'),systemDark);
}
/** The whole page follows the shown style, by the package's own .dark mechanism: on the document element, so that
 * portalled dialogs follow too. The browser's own bar takes the colour of the ground. */
export function paintPage(theme:Theme){
 const root=document.documentElement;root.classList.toggle('dark',theme==='dark');
 const ground=getComputedStyle(root).getPropertyValue('--color-paper-sunken').trim();
 if(ground)document.querySelector('meta[name=theme-color]')?.setAttribute('content',ground);
}
