import {createLucideIcon,MapPin,type LucideIcon} from 'lucide-react';
import {LABEL} from '../shell/copy';

/** The outline of an icon: SVG elements on a 24-unit grid. */
export type Glyph=[tag:'path'|'rect'|'circle',attributes:Record<string,string>][];
/** `label` names the chip, `one` a single place of the group, `counted` one and several of them after a number. The colour carries a white glyph: at least 4.5:1. */
export type Group={value:string;label:string;one:string;counted:[string,string];colour:string;glyph:Glyph;icon:LucideIcon};
const lines=(...paths:string[]):Glyph=>paths.map(d=>['path',{d}]),box=(x:string,y:string,width:string,height:string):Glyph=>[['rect',{x,y,width,height,rx:'2'}]];
const of=(value:string,label:string,one:string,counted:[string,string],colour:string,glyph:Glyph):Group=>({value,label,one,counted,colour,glyph,icon:createLucideIcon('group-'+value,glyph.map(([tag,attributes],i)=>[tag,{...attributes,key:String(i)}]))});
/** The groups of places a visitor can show alone, in the order of their chips; the first six are always there. The server
 * decides which kinds belong to each (internal/suggest/groups.json); a test holds the two lists together. Chips, rows,
 * cards and the map all draw a group from here. Shapes from Lucide (ISC licence). */
export const GROUPS:readonly Group[]=[
 of('homes',LABEL.homes,LABEL.oneHome,['home','homes'],'#7a5230',[...lines('M12 10h.01M12 14h.01M12 6h.01M16 10h.01M16 14h.01M16 6h.01M8 10h.01M8 14h.01M8 6h.01','M9 22v-3a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v3'),...box('4','2','16','20')]),
 of('food',LABEL.food,LABEL.oneFood,['place to eat','places to eat'],'#b4491c',lines('M3 2v7c0 1.1.9 2 2 2h4a2 2 0 0 0 2-2V2','M7 2v20','M21 15V2a5 5 0 0 0-5 5v6c0 1.1.9 2 2 2h3Zm0 0v7')),
 of('health',LABEL.health,LABEL.oneHealth,['health place','health places'],'#b3263e',lines('M4 9a2 2 0 0 0-2 2v2a2 2 0 0 0 2 2h4a1 1 0 0 1 1 1v4a2 2 0 0 0 2 2h2a2 2 0 0 0 2-2v-4a1 1 0 0 1 1-1h4a2 2 0 0 0 2-2v-2a2 2 0 0 0-2-2h-4a1 1 0 0 1-1-1V4a2 2 0 0 0-2-2h-2a2 2 0 0 0-2 2v4a1 1 0 0 1-1 1z')),
 of('shops',LABEL.shops,LABEL.oneShop,['shop','shops'],'#5b46a8',lines('M16 10a4 4 0 0 1-8 0','M3.103 6.034h17.794','M3.4 5.467a2 2 0 0 0-.4 1.2V20a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6.667a2 2 0 0 0-.4-1.2l-2-2.667A2 2 0 0 0 17 2H7a2 2 0 0 0-1.6.8z')),
 of('schools',LABEL.schools,LABEL.oneSchool,['school','schools'],'#8a6400',lines('M21.42 10.922a1 1 0 0 0-.019-1.838L12.83 5.18a2 2 0 0 0-1.66 0L2.6 9.08a1 1 0 0 0 0 1.832l8.57 3.908a2 2 0 0 0 1.66 0z','M22 10v6','M6 12.5V16a6 3 0 0 0 12 0v-3.5')),
 of('hotels',LABEL.hotels,LABEL.oneHotel,['hotel','hotels'],'#1e5f94',lines('M2 20v-8a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v8','M4 10V6a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v4','M12 4v6','M2 18h20')),
 of('fuel',LABEL.fuel,LABEL.oneFuel,['fuel station','fuel stations'],'#4a5a6a',lines('M14 13h2a2 2 0 0 1 2 2v2a2 2 0 0 0 4 0v-6.998a2 2 0 0 0-.59-1.42L18 5','M14 21V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v16','M2 21h13','M3 9h11')),
 of('money',LABEL.money,LABEL.oneBank,['bank or ATM','banks and ATMs'],'#2f6b3a',[...box('2','6','20','12'),['circle',{cx:'12',cy:'12',r:'2'}],...lines('M6 12h.01M18 12h.01')]),
 of('parks',LABEL.parks,LABEL.onePark,['park','parks'],'#4b6a1c',lines('M10 10v.2A3 3 0 0 1 8.9 16H5a3 3 0 0 1-1-5.8V10a3 3 0 0 1 6 0Z','M7 16v6','M13 19v3','M12 19h8.3a1 1 0 0 0 .7-1.7L18 14h.3a1 1 0 0 0 .7-1.7L16 9h.2a1 1 0 0 0 .8-1.7L13 3l-1.4 1.5')),
 of('transit',LABEL.transit,LABEL.oneStop,['stop or station','stops and stations'],'#1d5fa8',[...box('4','3','16','16'),...lines('M4 6 2 7','M10 6h4','m22 7-2-1','M4 11h16','M8 15h.01','M16 15h.01','M6 19v2','M18 21v-2')]),
 of('worship',LABEL.worship,LABEL.oneWorship,['place of worship','places of worship'],'#8f3f73',lines('M10 18v-7','M11.12 2.198a2 2 0 0 1 1.76.006l7.866 3.847c.476.233.31.949-.22.949H3.474c-.53 0-.695-.716-.22-.949z','M14 18v-7','M18 18v-7','M3 22h18','M6 18v-7')),
 of('offices',LABEL.offices,LABEL.oneOffice,['office','offices'],'#57616e',[...lines('M16 20V4a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16'),...box('2','6','20','14')]),
];
export const FIRST_CHIPS=6;
const byName=new Map(GROUPS.map(group=>[group.value,group]));
export const groupNamed=(name:string|null|undefined):Group|undefined=>byName.get(name??'');
export const groupIcon=(name:string|null|undefined):LucideIcon=>groupNamed(name)?.icon??MapPin;

/** "12 homes", or "12 places" for a choice of several groups. Without a number, only the word for many. */
export function countWords(groups:readonly string[],n?:number):string{
 const [one,many]=(groups.length===1?groupNamed(groups[0])?.counted:undefined)??['place','places'];
 return n===undefined?many:n.toLocaleString('en-IN')+' '+(n===1?one:many);
}
/** What a choice of groups finds in the view. */
export const foundWords=(groups:readonly string[],n:number,more:boolean):string=>n?(more?'More than ':'')+countWords(groups,n)+' here':'No '+countWords(groups)+' here';

/** Words for the kinds people know by a name of their own. Any other kind is called what its group is called. */
const WORDS:Record<string,string>={
 'overture:likely_home':LABEL.probablyHome,'building:house':'House','building:detached':'House','building:bungalow':'House','building:residential':'Homes','landuse:residential':'Residential area',
 'amenity:restaurant':'Restaurant','overture:restaurant':'Restaurant','amenity:cafe':LABEL.cafe,'amenity:fast_food':'Fast food','overture:fast_food_restaurant':'Fast food','amenity:bar':'Bar','overture:bar':'Bar','amenity:pub':'Pub','amenity:ice_cream':'Ice cream','amenity:food_court':'Food court',
 'amenity:hospital':LABEL.hospital,'building:hospital':LABEL.hospital,'healthcare:hospital':LABEL.hospital,'amenity:pharmacy':LABEL.pharmacy,'shop:chemist':LABEL.pharmacy,'amenity:clinic':'Clinic','healthcare:clinic':'Clinic','healthcare:centre':'Health centre','amenity:doctors':'Doctor','amenity:dentist':'Dentist','overture:dental_clinic':'Dentist',
 'overture:diagnostics_imaging_or_lab_service':'Lab or scan centre','healthcare:laboratory':'Lab','amenity:blood_bank':'Blood bank','shop:optician':'Optician','overture:vision_or_eye_care_clinic':'Eye clinic',
 'shop:supermarket':LABEL.supermarket,'shop:mall':'Shopping mall','overture:shopping_mall':'Shopping mall','shop:clothes':'Clothes shop','overture:fashion_and_apparel_store':'Clothes shop','overture:electronics_store':'Electronics shop','shop:electronics':'Electronics shop','shop:bakery':'Bakery','overture:food_and_beverage_store':'Food shop','overture:hardware_home_and_garden_store':'Hardware or home shop','amenity:marketplace':'Market','shop:hairdresser':'Hairdresser',
 'amenity:school':LABEL.school,'building:school':LABEL.school,'amenity:college':'College','building:college':'College','overture:college_university':'College or university','amenity:university':'University','building:university':'University','amenity:library':LABEL.library,'amenity:childcare':'Childcare','amenity:kindergarten':'Preschool','overture:preschool':'Preschool','overture:tutoring_service':'Coaching or tuition',
 'tourism:hostel':'Hostel','tourism:guest_house':'Guest house','overture:bed_and_breakfast':'Bed and breakfast','overture:resort':'Resort','leisure:resort':'Resort','tourism:camp_site':'Campsite','overture:campground':'Campsite',
 'amenity:fuel':'Fuel station','overture:gas_station':'Fuel station','overture:fueling_station':'Fuel station','amenity:charging_station':'Charging station','overture:ev_charging_station':'Charging station',
 'amenity:bank':'Bank','overture:bank_or_credit_union':'Bank','amenity:atm':'ATM','overture:atm':'ATM',
 'leisure:park':LABEL.park,'leisure:garden':'Garden','leisure:playground':'Playground','overture:playground':'Playground','overture:nature_reserve':'Nature reserve',
 'railway:station':'Railway station','overture:train_station':'Railway station','railway:halt':'Railway station','amenity:bus_station':'Bus station','highway:bus_stop':'Bus stop','overture:airport':'Airport','aeroway:aerodrome':'Airport','amenity:taxi':'Taxi stand',
 'overture:hindu_place_of_worship':'Temple','overture:christian_place_of_worship':'Church','overture:muslim_place_of_worship':'Mosque',
 'amenity:post_office':'Post office','amenity:police':'Police station','overture:police_station':'Police station','overture:government_office':'Government office','office:government':'Government office','overture:courthouse':'Court','overture:attorney_or_law_firm':'Lawyer',
 'place:city':LABEL.city,'place:town':'Town','place:village':'Village','place:hamlet':'Village','place:suburb':'Part of town','place:neighbourhood':'Neighbourhood','place:quarter':'Part of town','place:state':LABEL.state,'place:district':'District','place:locality':'Locality','boundary:administrative':'Administrative area',
 'tourism:museum':LABEL.museum,'overture:museum':LABEL.museum,'tourism:attraction':'Sight','overture:gym':'Gym','overture:movie_theater':'Cinema','amenity:cinema':'Cinema','overture:stadium_arena':'Stadium','leisure:stadium':'Stadium','overture:community_center':'Community centre','amenity:community_centre':'Community centre',
 'natural:water':'Lake or pond','natural:peak':'Peak','waterway:river':'River','waterway:stream':'Stream','waterway:canal':'Canal','railway:rail':'Railway line',
};
/** What a card and a row call a kind of place, or nothing where we have no plain word for it: a source's own kind is never
 * shown, since "historic site" or "real estate service" is what one source files many housing societies under. */
export function kindWords(category:string|null|undefined,group?:string|null):string{
 const kind=category??'';
 return (Object.hasOwn(WORDS,kind)?WORDS[kind]:'')||groupNamed(group)?.one||(kind.startsWith('highway:')?LABEL.road:'');
}
