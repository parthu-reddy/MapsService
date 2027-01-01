import {readFile} from 'node:fs/promises';
import {component,require,web} from './compile.mjs';
/** Draws one of the page's own components on the server, as it is before any effect has run: no browser, no build. */
const React=require('react');
// The server draws once, so a store is read once; React asks for a second reader that the page never needs.
React.useSyncExternalStore=(_,read)=>read();
export const {createElement}=React;
const {renderToStaticMarkup}=require('react-dom/server');
export {component};
export const draw=(Component,props)=>renderToStaticMarkup(createElement(Component,props));
export const source=path=>readFile(new URL('src/'+path,web),'utf8');
