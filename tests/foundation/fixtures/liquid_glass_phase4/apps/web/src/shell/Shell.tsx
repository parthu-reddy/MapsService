import {Button,IconButton,Surface,surfaceStyle} from '@labouffe/ui';
import {ControlCluster} from './ControlCluster';
import {Levels} from './Levels';
export function Shell({failed,help,retry}:{failed:boolean;help:boolean;retry:()=>void}){
 return <div className="shell">
  <nav aria-label="Skip links"><a href="#map">Skip to map</a><a href="#search">Skip to search</a><a href="#panel">Skip to panel</a></nav>
  <a href="/" aria-label="labouffe Maps home">labouffe Maps</a>
  <Surface as="nav" variant="glass-float" className="search-pill"><IconButton surface="none" label="Directions">D</IconButton></Surface>
  <ControlCluster/>
  <div className={failed?'map-toast':'sr-only'} style={failed?surfaceStyle({variant:help?'solid':'glass-float'}):undefined}>
   <span role="status" aria-label="Map status">ready</span><Button onClick={retry}>Retry map</Button></div>
  <Levels/>
 </div>;
}
