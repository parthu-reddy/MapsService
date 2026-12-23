import {ArrowUp,ArrowUpDown,ArrowUpLeft,ArrowUpRight,Bus,CircleDot,CornerDownLeft,CornerDownRight,CornerUpLeft,CornerUpRight,DoorOpen,Flag,Footprints,Merge,Redo2,RotateCw,Ship,Split,SquareParking,Undo2,type LucideIcon} from 'lucide-react';
import type {Maneuver,ManeuverType} from '../map/directions';

// Roundabouts turn clockwise: India drives on the left.
export const TURN_ICONS:Record<ManeuverType,LucideIcon>={
 none:ArrowUp,start:CircleDot,start_right:CircleDot,start_left:CircleDot,destination:Flag,destination_right:Flag,destination_left:Flag,
 becomes:ArrowUp,continue:ArrowUp,slight_right:ArrowUpRight,right:CornerUpRight,sharp_right:CornerDownRight,u_turn_right:Redo2,
 u_turn_left:Undo2,sharp_left:CornerDownLeft,left:CornerUpLeft,slight_left:ArrowUpLeft,
 ramp_straight:Split,ramp_right:Split,ramp_left:Split,exit_right:Split,exit_left:Split,stay_straight:Split,stay_right:Split,stay_left:Split,
 merge:Merge,merge_right:Merge,merge_left:Merge,roundabout_enter:RotateCw,roundabout_exit:RotateCw,ferry_enter:Ship,ferry_exit:Ship,
 transit:Bus,transit_transfer:Bus,transit_remain_on:Bus,transit_connection_start:Bus,transit_connection_transfer:Bus,transit_connection_destination:Bus,post_transit_connection_destination:Bus,
 elevator_enter:ArrowUpDown,steps_enter:Footprints,escalator_enter:Footprints,building_enter:DoorOpen,building_exit:DoorOpen,level_change:ArrowUpDown,park_vehicle:SquareParking,
};
export const stepText=(maneuver:Maneuver,profile:string,travelMode:string)=>(profile==='bicycle'&&travelMode==='pedestrian'?'Dismount and walk your bicycle. ':'')+maneuver.instruction;
