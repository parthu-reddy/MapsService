import {readFileSync} from 'node:fs';
import {PbfReader} from 'pbf';
import assert from 'node:assert/strict';
// Mapbox glyph protobuf field numbers, independently read from actual bytes.
function glyph(tag,g,p){
  if(tag===1)g.id=p.readVarint();else if(tag===2)g.bitmap=p.readBytes();
  else if(tag===3)g.width=p.readVarint();else if(tag===4)g.height=p.readVarint();
  else if(tag===5)g.left=p.readSVarint();else if(tag===6)g.top=p.readSVarint();else if(tag===7)g.advance=p.readVarint();
}
function stack(tag,s,p){if(tag===1)s.name=p.readString();else if(tag===2)s.range=p.readString();else if(tag===3)s.glyphs.push(p.readMessage(glyph,{}));}
function root(tag,s,p){if(tag===1)s.push(p.readMessage(stack,{glyphs:[]}));}
const files=JSON.parse(readFileSync(process.argv[2],'utf8')),ids=new Map(),observed=[];
for(const row of files){
  const stacks=new PbfReader(readFileSync(row.path)).readFields(root,[]);assert.ok(stacks.length);
  for(const s of stacks)for(const g of s.glyphs){
    assert.ok(Number.isInteger(g.id));assert.ok(g.advance>=0);
    assert.equal(g.bitmap.length,(g.width+6)*(g.height+6));ids.set(g.id,g);
  }
  observed.push({range:row.range,stacks:stacks.map(s=>({name:s.name,range:s.range,glyphs:s.glyphs.length}))});
}
const required=[...new Set([...'Low Corridor High Corridor Disconnected Parallel Disconnected Flyover Fixture Lake Fixture Building ಪರೀಕ್ಷೆ / परीक्षण'].map(c=>c.codePointAt(0)))];
for(const id of required)assert.ok(ids.has(id),`Required character U+${id.toString(16)} missing`);
console.log(JSON.stringify({passed:true,required_codepoints:required.length,ranges:observed,scope:'Actual native Martin glyph coverage and bitmap metrics only; visual grapheme shaping awaits the rendered browser.'},null,2));
