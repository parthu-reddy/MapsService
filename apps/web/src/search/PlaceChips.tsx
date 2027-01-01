import {useState} from 'react';
import {CalendarCheck,Ellipsis,X} from 'lucide-react';
import {Button,Chip,ChipRow,Surface} from '@labouffe/ui';
import type {Map as MapGL} from 'maplibre-gl';
import {askedBox,WIDEST,type Box} from '../map/places-in-view';
import type {PlacesShown} from '../map/usePlacesInView';
import {COPY,LABEL} from '../shell/copy';
import {countWords,FIRST_CHIPS,foundWords,GROUPS} from './groups';

/** The groups to show alone. Several can be pressed; pressing one again lets it go. */
export function PlaceChips({shown,onChange,services}:{shown:readonly string[];onChange:(groups:string[])=>void;/** What can be booked, first of all. Missing where this Maps has none. */services?:{on:boolean;press:()=>void}}){
 // A link can ask for a group that is not among the first ones.
 const [more,setMore]=useState(()=>GROUPS.slice(FIRST_CHIPS).some(group=>shown.includes(group.value)));
 return <div className="place-chips"><ChipRow label={LABEL.showOnly}>
  {services&&<Chip pressed={services.on} icon={<CalendarCheck size={17}/>} onClick={services.press}>{LABEL.services}{services.on&&<X size={15} aria-hidden="true"/>}</Chip>}
  {GROUPS.slice(0,more?undefined:FIRST_CHIPS).map(({value,label,icon:Icon})=>{const pressed=shown.includes(value);
   return <Chip key={value} pressed={pressed} icon={<Icon size={17}/>} onClick={()=>onChange(pressed?shown.filter(name=>name!==value):[...shown,value])}>{label}{pressed&&<X size={15} aria-hidden="true"/>}</Chip>;})}
  <Chip icon={more?undefined:<Ellipsis size={17}/>} aria-expanded={more} onClick={()=>setMore(!more)}>{more?LABEL.fewer:LABEL.more}</Chip>
 </ChipRow></div>;
}

const boxOf=(map:MapGL):Box=>{const b=map.getBounds();return [b.getWest(),b.getSouth(),b.getEast(),b.getNorth()];};
/** The next step out from a view with none of them, or null where a wider one could not be listed. */
function wider(map:MapGL):number|null{
 const [west,south,east,north]=boxOf(map),x=(east-west)/2,y=(north-south)/2;
 return askedBox([west-x,south-y,east+x,north+y])?map.getZoom()-1:null;
}
/** What the choice of groups finds here, and the way on from it: it never just ends at "none". */
export function PlacesCount({map,groups,places,onChange}:{map:MapGL|null;groups:readonly string[];places:PlacesShown;onChange:(groups:string[])=>void}){
 if(!map||!groups.length)return null;
 const {visible,problem,known,more,retry}=places,n=visible.length,names=countWords(groups),fill=(text:string)=>text.replace('{names}',names);
 const all:[string,()=>void]=[LABEL.showAll,()=>onChange([])];
 const out=known&&!n?wider(map):null;
 const [text,[label,act]]:[string,[string,()=>void]]=
  problem==='zoom'?[fill(COPY.places.zoomIn),[LABEL.zoomIn,()=>{const [west,south,east,north]=boxOf(map);map.easeTo({zoom:map.getZoom()+Math.log2(Math.max(east-west,north-south)/(WIDEST*.85)),duration:500});}]]:
  problem==='failed'?[COPY.places.failed,[LABEL.tryAgain,retry]]:
  !known&&!n?[fill(COPY.places.looking),all]:
  n?[foundWords(groups,n,more),all]:
  [foundWords(groups,0,false),out===null?all:[LABEL.lookWider,()=>map.easeTo({zoom:out,duration:500})]];
 return <Surface variant="solid" radius="full" elevation={3} className="places-count"><span role="status" aria-label={LABEL.placesShown}>{text}</span><Button variant="ghost" onClick={act}>{label}</Button></Surface>;
}
