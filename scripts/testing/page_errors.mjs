// The page errors of a visit, without the one that the visit itself causes. When a check loads the page again, WebKit can report a request of
// the page it leaves as "<address> due to access control checks." (39 of 74 reloads of a small local page, 26 December 2026). Only that text, and
// only between the start of the load and the moment the new page takes over, is set aside and counted. Everything else is an error, also then.
// What the page's own security policy refuses is a console line in every browser, never a page error, so those lines are errors here. WebKit
// words every refused style alike, so there the page's violation event says which it was. Two are not the page's and are counted apart: WebKit
// refuses a style of its own in every <select>, and the one with which Playwright hides the text cursor in a picture. Both also on an otherwise
// empty page, and the list looks the same with and without it (28 December 2026). It refuses the list's style when a script makes the list, so the
// event names no element when the list is not in the page yet. A style attribute that this page wrote there still fails in Chromium and Firefox. A refused style that no event explains is an error.
// Cloudflare adds its own statistics script to the live page, and the policy lets no outside script run. That one address is counted apart and
// named in the result, until the user switches the statistics off in Cloudflare or allows the script.
const EDGE=/(?:script|load) '?(?:\(script-src-elem\) at )?https:\/\/static\.cloudflareinsights\.com\/beacon\.min\.js\/v[0-9a-f]+\b/;
const CUT=/ due to access control checks\.$/;
const VAGUE=/^Refused to apply a stylesheet /,SAID='page-policy ';
const report=said=>document.addEventListener('securitypolicyviolation',e=>{
 if(e.effectiveDirective.startsWith('style-src'))console.debug(said+JSON.stringify({directive:e.effectiveDirective,blocked:e.blockedURI,on:e.target?.tagName??'',from:e.sourceFile}));
});
export function watchPageErrors(page){
 const errors=[],watch={cut:0,own:0,edge:0,get errors(){return vague>said?[...errors,`${vague-said} refused styles without a reason`]:errors;}};
 let leaving=false,taking=false,vague=0,said=0,ready;
 page.on('pageerror',e=>{if(leaving&&CUT.test(e.message))watch.cut++;else errors.push(e.message);});
 page.on('console',message=>{
  const text=message.text();
  if(VAGUE.test(text)){vague++;return;}
  if(text.startsWith(SAID)){
   said++;if(!vague)return; // Another browser: its console line has said it already.
   const {directive,on,from}=JSON.parse(text.slice(SAID.length));
   if(directive==='style-src-attr'&&(on==='SELECT'||!on)||taking&&directive==='style-src-elem'&&!from)watch.own++;else errors.push('Content Security Policy refused '+text.slice(SAID.length));
  }else if(/Content.Security.Policy/i.test(text)){if(EDGE.test(text))watch.edge++;else errors.push(text);}
 });
 page.on('framenavigated',frame=>{if(frame===page.mainFrame())leaving=false;});
 watch.goto=async url=>{await (ready??=page.addInitScript(report,SAID));leaving=page.url()!=='about:blank';try{return await page.goto(url);}finally{leaving=false;}};
 watch.picture=async options=>{taking=true;try{return await page.screenshot(options);}finally{taking=false;}};
 return watch;
}

/** The three headers of the page, as this Caddyfile sends them; `?` before a name is Caddy's "unless the answer has one". */
export function pageHeaders(caddyfile){
 const found=Object.fromEntries([...caddyfile.matchAll(/^ +header \??(Content-Security-Policy|Permissions-Policy|Referrer-Policy) (?:"([^"]+)"|(\S+))$/gm)].map(([,name,quoted,plain])=>[name.toLowerCase(),quoted??plain]));
 if(Object.keys(found).length!==3)throw new Error('the page headers are not in the Caddyfile');
 return found;
}
