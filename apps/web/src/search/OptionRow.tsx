import {CalendarCheck,Clock,LocateFixed,Lock,Mail,MapPin,type LucideIcon} from 'lucide-react';
import {groupIcon,groupNamed} from './groups';
import {distanceText} from './results';
import {LABEL} from '../shell/copy';

/** The round mark of a row: a place wears its group's colour, as on the map. */
export function RowMark({mark,icon}:{mark?:string|null;icon?:LucideIcon}){
 const Icon=icon??groupIcon(mark);
 return <span className="row-mark" style={{background:groupNamed(mark)?.colour}}><Icon size={18} aria-hidden="true"/></span>;
}
export type Row={id:string;group?:string;label:string;secondary:string;mark:string|null;icon?:LucideIcon;metres?:number};
/** One row of a search field's list: what kind it is, its name, a second line and how far it is. `from` says from where. */
export function OptionRow({option,from}:{option:Row;from?:string}){
 const icon=option.icon??(option.id==='here'?LocateFixed:option.group===LABEL.yourStuff?Lock:option.group===LABEL.recent?Clock:option.group===LABEL.pinCodes?Mail:option.group===LABEL.bookHere?CalendarCheck:option.mark!==null?undefined:MapPin);
 return <><RowMark mark={option.mark} icon={icon}/><span className="search-line"><span>{option.label}</span>{option.secondary&&<span className="search-secondary">{option.secondary}</span>}</span>
  {option.metres!==undefined&&<span className="row-away">{distanceText(option.metres)}{from&&<span className="visually-hidden"> {from}</span>}</span>}</>;
}
