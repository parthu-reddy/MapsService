// The page errors of a visit, without the one that the visit itself causes. When a check loads the page again, WebKit can report a request of
// the page it leaves as "<address> due to access control checks." (39 of 74 reloads of a small local page, 26 December 2026). Only that text, and
// only between the start of the load and the moment the new page takes over, is set aside and counted. Everything else is an error, also then.
const CUT=/ due to access control checks\.$/;
export function watchPageErrors(page){
 const watch={errors:[],cut:0};let leaving=false;
 page.on('pageerror',e=>{if(leaving&&CUT.test(e.message))watch.cut++;else watch.errors.push(e.message);});
 page.on('framenavigated',frame=>{if(frame===page.mainFrame())leaving=false;});
 watch.goto=async url=>{leaving=page.url()!=='about:blank';try{return await page.goto(url);}finally{leaving=false;}};
 return watch;
}
