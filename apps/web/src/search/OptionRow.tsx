import {Clock,LocateFixed,Lock,Mail,MapPin} from 'lucide-react';
import {categoryIcon} from './categories';

/** One suggestion of a search field: what kind it is, its name and a second line. */
export function OptionRow({option}:{option:{id:string;group?:string;label:string;secondary:string;category:string|null}}){
 const Icon=option.id==='here'?LocateFixed:option.group==='Your stuff'?Lock:option.group==='Recent'?Clock:option.group==='PIN codes'?Mail:option.group==='Places'?categoryIcon(option.category):MapPin;
 return <><Icon size={18} aria-hidden="true"/><span className="search-line"><span>{option.label}</span>{option.secondary&&<span className="search-secondary">{option.secondary}</span>}</span></>;
}
