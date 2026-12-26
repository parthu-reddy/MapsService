import {Coffee,GraduationCap,Hospital,Landmark,Library,MapPin,Pill,ShoppingCart,Trees,type LucideIcon} from 'lucide-react';
import {LABEL} from '../shell/copy';
export type Category={value:string;label:string;one:string;icon:LucideIcon};
const of=(value:string,label:string,one:string,icon:LucideIcon):Category=>({value,label,one,icon});
/** The categories the nearby search offers. `label` names the chip, `one` a single place of the kind. */
export const CATEGORIES:readonly Category[]=[
 of('amenity:cafe',LABEL.cafes,LABEL.cafe,Coffee),of('amenity:library',LABEL.libraries,LABEL.library,Library),of('amenity:hospital',LABEL.hospitals,LABEL.hospital,Hospital),
 of('amenity:school',LABEL.schools,LABEL.school,GraduationCap),of('amenity:pharmacy',LABEL.pharmacies,LABEL.pharmacy,Pill),of('shop:supermarket',LABEL.supermarkets,LABEL.supermarket,ShoppingCart),
 of('tourism:museum',LABEL.museums,LABEL.museum,Landmark),of('leisure:park',LABEL.parks,LABEL.park,Trees),
];
const known=(category:string|null)=>CATEGORIES.find(c=>c.value===category);
export const categoryIcon=(category:string|null):LucideIcon=>known(category)?.icon??MapPin;
/** A source category such as `amenity:fast_food`, in words; empty where the source has none. */
export function categoryWords(category:string|null):string{
 // Overture's `historic_site` holds monuments, but also many housing societies, so it is not said.
 if(!category||category==='overture:historic_site')return '';
 return known(category)?.one??category.slice(category.indexOf(':')+1).replace(/_/g,' ');
}
