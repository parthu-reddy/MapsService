type Hex=`#${string}`;
/** terra-draw takes colours as hex values, so the page's tokens are read for it when the editor is made. A token that
 * is missing or not a hex colour leaves terra-draw's own. */
export function drawStyles(read:(token:string)=>string){
 const colour=(token:string)=>{const value=read(token).trim();return /^#[0-9a-f]{6}$/i.test(value)?value as Hex:undefined;};
 const line=colour('--color-maps-accent'),point=colour('--color-paper');
 const set=<K extends string>(keys:readonly K[],value:Hex|undefined)=>(value?Object.fromEntries(keys.map(key=>[key,value])):{}) as Partial<Record<K,Hex>>;
 return {
  polygon:{...set(['fillColor','outlineColor','closingPointColor','coordinatePointColor'],line),...set(['closingPointOutlineColor','coordinatePointOutlineColor'],point)},
  select:{...set(['selectedPolygonColor','selectedPolygonOutlineColor','selectionPointOutlineColor','midPointColor'],line),...set(['selectionPointColor','midPointOutlineColor'],point)},
 };
}
