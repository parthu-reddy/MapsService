import {useEffect,useRef,useState} from 'react';
import type {Map as MapGL} from 'maplibre-gl';
import type {EndpointChoice} from '../map/discovery';
import type {Pin} from '../map/gestures';
import type {MapScope,PublicSelection} from '../map/model';
import type {ReleaseClient} from '../map/release';
import type {useCamera} from '../map/useCamera';
import type {useLocation} from '../map/useLocation';
import type {useSelection} from '../map/useSelection';
import type {Place} from '../places/api';
import {kept} from '../places/forget';
import {usePlaces} from '../places/usePlaces';
import {usePrivateScope} from '../Session';
import {useFoundPlace,type How,type Wanted} from '../search/useFoundPlace';
import type {Origin} from './PlaceFace';
import type {useNavigation} from './useNavigation';
import {LABEL} from './copy';

/** What the search bar, the map and the panels can open, and what each opened thing needs to keep. */
export function useTasks({release,start,scope,instance,location,selected,camera,navigation,pin,dropPinAt,removePin}:{release?:ReleaseClient;start:PublicSelection|undefined;scope:MapScope;instance:MapGL|null;
 location:ReturnType<typeof useLocation>;selected:ReturnType<typeof useSelection>;camera:ReturnType<typeof useCamera>;navigation:ReturnType<typeof useNavigation>;
 pin:Pin|null;dropPinAt:(point:[number,number],saved?:boolean)=>void;removePin:()=>void}){
 const {open}=navigation,{selection}=selected,places=usePlaces();
 const {found,open:load,drop,cancel}=useFoundPlace(release,selected.setSearch);
 const [endpointChoice,setEndpointChoice]=useState<EndpointChoice|null>(null),[requestedPIN,setRequestedPIN]=useState<{code:string;sequence:number}|null>(null);
 /** Where distances are counted from: the visitor, while they show where they are, or else the middle of the map. */
 function origin():Origin{
  const fix=location.at(),middle=instance?.getCenter().wrap();
  return fix?{point:fix,said:LABEL.fromYou,mine:true}:middle?{point:[middle.lng,middle.lat],said:LABEL.fromTheMiddle,mine:false}:null;
 }
 // Kept from the press: the map moves to the place it opens, and the distance would shrink to nothing.
 const [from,setFrom]=useState<Origin>(null),look=()=>setFrom(origin());
 function showPlace(wanted:Wanted,how:How,instead=false){look();selected.unchoose();void load(wanted,how);open('place',instead);}
 function showFeature(){look();open('place');}
 useEffect(()=>{if(selection)drop();},[selection]);
 const builtScope=useRef(scope);
 useEffect(()=>{if(builtScope.current!==scope){builtScope.current=scope;drop();}},[scope]);
 // A closed card takes its mark off the map; while directions lead from it, both stay.
 const carded=navigation.stack.includes('place'),wasCarded=useRef(carded);
 useEffect(()=>{if(wasCarded.current&&!carded){drop();selected.unchoose();}wasCarded.current=carded;},[carded]);
 // A link that also names a map feature shows that feature.
 useEffect(()=>{const wanted=start?.search;if(wanted&&!start?.tile)void load({id:wanted.id,ref:wanted},'restored');},[]);
 function directions(choice:EndpointChoice){
  // A private point, as a saved place or where a visit is: no link or remembered view takes its position.
  if(choice.endpoint.saved)camera.beginPrivateFocus();
  const fix=choice.destination?location.at():null;
  setEndpointChoice(fix?{...choice,from:{label:LABEL.yourLocation,id:'coordinate',point:fix}}:choice);open('directions');
 }
 const openPIN=!release||release.pin?.services.postal?(code:string)=>{setRequestedPIN(old=>({code,sequence:(old?.sequence??0)+1}));open('pin-code');}:undefined;
 // The directions clear their own stops.
 usePrivateScope({validate:async()=>{},clear:reason=>{
  if(endpointChoice&&!kept(reason,endpointChoice.endpoint))setEndpointChoice(null);
  if(found&&!kept(reason,found))drop();
  if(pin&&!kept(reason,pin))removePin();
 }},'saved_places');
 const trips=useRef(0);
 function directionsToPlace(to:Place){directions({endpoint:{label:to.label,id:'coordinate',point:[...to.point],saved:true},destination:true,sequence:++trips.current});}
 function openSaved(to:Place,instead=false){
  camera.beginPrivateFocus();
  if(to.feature_ref)showPlace({id:to.feature_ref,name:to.label},'saved',instead);else dropPinAt(to.point,true);
  // Three frames: the level has opened, the map knows what the sheet leaves free, and a new pin has made its own move,
  // which this one replaces.
  requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>instance?.easeTo({center:to.point,zoom:Math.max(instance.getZoom(),15),duration:800}))));
 }
 const [signInAsked,setSignInAsked]=useState(0);
 function signIn(){setSignInAsked(n=>n+1);open('account');}
 return {places,found,drop,cancel,from,origin,look,showPlace,showFeature,directions,endpointChoice,openPIN,requestedPIN,directionsToPlace,openSaved,signIn,signInAsked};
}
export type Tasks=ReturnType<typeof useTasks>;
