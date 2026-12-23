/** Whether leaving Studio returns the map to the public view. Only a private focus that began inside Studio is
 * Studio's to end: one the visitor brought along, such as a saved place, stays. */
export type StudioFocus={inStudio:boolean;focused:boolean;ours:boolean};
export const NO_STUDIO_FOCUS:StudioFocus={inStudio:false,focused:false,ours:false};
export function watchStudioFocus(was:StudioFocus,now:{inStudio:boolean;focused:boolean}):{next:StudioFocus;restore:boolean}{
 const ours=now.focused&&(was.ours||!was.focused&&now.inStudio);
 return {next:{...now,ours},restore:was.inStudio&&!now.inStudio&&ours};
}
