import {Button,surfaceStyle} from '@labouffe/ui';
import {ControlCluster} from './ControlCluster';
import {Levels} from './Levels';
import {BarFrame} from '../search/BarFrame';
export function Shell({failed,help,retry}:{failed:boolean;help:boolean;retry:()=>void}){
 return <div className="shell">
  <nav aria-label="Skip links"><a href="#map">Skip to map</a><a href="#search">Skip to search</a><a href="#panel">Skip to panel</a></nav>
  <a href="/" aria-label="labouffe Maps home">labouffe Maps</a>
  <BarFrame/>
  <ControlCluster/>
  <div className={failed?'map-toast':'sr-only'} style={failed?surfaceStyle({variant:help?'solid':'glass-float'}):undefined}>
   <span role="status" aria-label="Map status">ready</span><Button onClick={retry}>Retry map</Button></div>
  <Levels/>
 </div>;
}
