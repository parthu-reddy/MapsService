import type {ComponentProps} from 'react';
import {lazyLoad} from '../lazy-panel';
import {COPY,LABEL} from '../shell/copy';
import {BarButtons,BarFrame,homeLink,passing} from './BarFrame';
import type {SearchBar as Loaded} from './SearchBar';

type Props=ComponentProps<typeof Loaded>;
/** The bar until its search code is here: it looks the same, and a press on its field opens it, for the real one to take
 * the caret. It takes no text, because it could not keep it. */
export function WaitingBar({open,covered,onOpen,shown,directions,account}:Props){
 return <BarFrame open={open} covered={covered}><div id="search-field" data-search-field><div data-lb-ui="" className="search-box"><div className="flex items-center gap-2">{homeLink}
  <input type="text" role="combobox" readOnly aria-expanded={false} aria-label={LABEL.searchPlacesAddressesPin} placeholder={LABEL.searchPlacesOrPin} value={shown?.text??''} onFocus={()=>{if(!passing())onOpen();}}
   className="flex-1 min-w-0 bg-transparent placeholder:text-[var(--color-ink-2)]" style={{minHeight:44,border:0,outline:'none',fontSize:16,color:'var(--color-ink)'}}/>
  {!open&&<BarButtons directions={directions} account={account}/>}</div></div></div></BarFrame>;
}
export const SearchBar=lazyLoad<Props>(()=>import('./SearchBar').then(m=>m.SearchBar),
 retry=><BarFrame open covered={false}><div className="search-answer"><p role="alert">{COPY.search.notLoaded}</p><button type="button" onClick={retry}>{LABEL.retryLoading}</button></div></BarFrame>,WaitingBar);
