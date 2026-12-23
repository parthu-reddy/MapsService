import {Coffee,GraduationCap,Hospital,Landmark,Library,MapPin,Pill,ShoppingCart,Trees,type LucideIcon} from 'lucide-react';
export type Category={value:string;label:string;one:string;icon:LucideIcon};
const of=(value:string,label:string,one:string,icon:LucideIcon):Category=>({value,label,one,icon});
/** The categories the nearby search offers. `label` names the chip, `one` a single place of the kind. */
export const CATEGORIES:readonly Category[]=[
 of('amenity:cafe','Cafés','Café',Coffee),of('amenity:library','Libraries','Library',Library),of('amenity:hospital','Hospitals','Hospital',Hospital),
 of('amenity:school','Schools','School',GraduationCap),of('amenity:pharmacy','Pharmacies','Pharmacy',Pill),of('shop:supermarket','Supermarkets','Supermarket',ShoppingCart),
 of('tourism:museum','Museums','Museum',Landmark),of('leisure:park','Parks','Park',Trees),
];
const known=(category:string|null)=>CATEGORIES.find(c=>c.value===category);
export const categoryIcon=(category:string|null):LucideIcon=>known(category)?.icon??MapPin;
/** A source category such as `amenity:fast_food`, in words; empty where the source has none. */
export function categoryWords(category:string|null):string{
 if(!category)return '';
 return known(category)?.one??category.slice(category.indexOf(':')+1).replace(/_/g,' ');
}
