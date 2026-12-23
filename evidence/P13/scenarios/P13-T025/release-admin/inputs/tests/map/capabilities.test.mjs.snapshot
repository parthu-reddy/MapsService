import {test} from 'node:test';
import assert from 'node:assert/strict';
import {isCapabilities} from '../../apps/web/src/api.ts';
// P13-T025: the client accepts the map only as the active release's immutable URLs.
const names=['map','postal','routing','editing','search','terrain'];
const off=Object.fromEntries(names.map(n=>[n,{available:false,reason:'DATA_RELEASE_UNAVAILABLE'}]));
const none={api_version:'v1',country_iso:'IN',release:null,release_revision:0,features:off,map:null};
const active={...none,release:'b'.repeat(64),release_revision:3,features:{...off,map:{available:true,reason:'RELEASE_ACTIVE'}},
 map:{tilejson:'https://maps.example/public/'+'c'.repeat(64)+'/basemap.json',styles:{streets:'https://maps.example/assets/'+'d'.repeat(64)+'/styles/streets.json',dark:'https://maps.example/assets/'+'d'.repeat(64)+'/styles/dark.json'}}};
test('capabilities accept no release, an unbound release and an active release map',()=>{
 assert.equal(isCapabilities(none),true);
 assert.equal(isCapabilities(active),true);
 assert.equal(isCapabilities({...active,features:{...off,map:{available:false,reason:'PUBLIC_MAP_UNBOUND'}},map:null}),true);
});
test('capabilities refuse a map without its release, mutable URLs and inconsistent states',()=>{
 const bad=[
  {...none,release_revision:-1},{...none,release_revision:1.5},{...none,release:'B'.repeat(64)},{...none,release:'sha256:'+'b'.repeat(64)},
  {...active,release:null},{...active,map:null},{...none,map:active.map},
  {...active,map:{...active.map,tilejson:'https://maps.example/public/latest/basemap.json'}},
  {...active,map:{...active.map,tilejson:active.map.tilejson+'?release=x'}},
  {...active,map:{...active.map,styles:{...active.map.styles,dark:active.map.styles.streets}}},
  {...active,features:{...active.features,map:{available:true,reason:'DATA_RELEASE_UNAVAILABLE'}}},
  {...active,features:{...active.features,routing:{available:true,reason:'RELEASE_ACTIVE'}}},
  {...none,features:{...off,map:{available:false,reason:'RELEASE_ACTIVE'}}},
  {api_version:'v1',country_iso:'IN',release:null,features:{map:{available:true}}},
 ];
 for(const value of bad)assert.equal(isCapabilities(value),false,JSON.stringify(value));
});
