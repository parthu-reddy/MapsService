// Owned HTTPS fixture ingress, with a separate client origin and explicit routes.
import https from 'node:https';
import {appendFileSync} from 'node:fs';
import http from 'node:http';
import {readFile,stat,writeFile} from 'node:fs/promises';
import {resolve,sep,extname} from 'node:path';
const [directory,configPath,readyFile,cert,key]=process.argv.slice(2);
const config=JSON.parse(await readFile(configPath,'utf8')),root=resolve(directory);
const tls={cert:await readFile(cert),key:await readFile(key)};
const observe=(surface,req)=>appendFileSync(config.auditFile,JSON.stringify({surface,path:req.url,cookie:req.headers.cookie??null,authorization:req.headers.authorization??null,origin:req.headers.origin??null})+'\n');
const maps=https.createServer(tls,(req,res)=>{
  observe('public',req);
  const route=req.url.startsWith('/maps/assets/')?config.assets:req.url.startsWith('/maps/public/')?(req.url.startsWith('/maps/public/'+config.denseRevision+'/')?config.dense:config.tiles):null;
  if(!route){res.writeHead(404);res.end();return;}
  const target=http.request(route+req.url,{method:req.method,headers:{...req.headers,host:new URL(route).host}},up=>{res.writeHead(up.statusCode,up.headers);up.pipe(res);});
  target.setTimeout(10000,()=>target.destroy());target.on('error',()=>{res.writeHead(502);res.end();});req.pipe(target);
});
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json'};
const client=https.createServer(tls,async(req,res)=>{
  observe('client',req);
  if(config.privateOverlayOrigin&&['/api/v1/areas/overlay/0/0/0','/api/v1/areas/_overlay-fixture'].includes(new URL(req.url,'https://fixture.invalid').pathname)){
    const method=req.url.startsWith('/api/v1/areas/_overlay-fixture')?'POST':'GET';
    if(req.method!==method){res.writeHead(405,{'Cache-Control':'private, no-store'});res.end();return;}
    const target=http.request(config.privateOverlayOrigin+req.url,{method:req.method,headers:{'Content-Type':'application/json'}},up=>{res.writeHead(up.statusCode,up.headers);up.pipe(res);});
    target.setTimeout(6000,()=>target.destroy());target.on('error',()=>{if(!res.headersSent)res.writeHead(503,{'Cache-Control':'private, no-store'});res.end();});req.pipe(target);return;
  }
  try{
    if(req.method!=='GET'&&req.method!=='HEAD'){res.writeHead(405);res.end();return;}
    let path=new URL(req.url,'https://fixture.invalid').pathname;
    if(!path.startsWith(config.base)){res.writeHead(404);res.end();return;}
    path=path.slice(config.base.length)||'index.html';
    const file=resolve(root,path);
    if(!file.startsWith(root+sep)||!(await stat(file)).isFile()){res.writeHead(404);res.end();return;}
    const b=await readFile(file);res.writeHead(200,{'Content-Type':mime[extname(file)]??'application/octet-stream','Content-Length':b.length,'Cache-Control':'no-store',...(extname(file)==='.html'?{'Set-Cookie':'public_client_canary=owned_fixture; Path=/; HttpOnly; Secure; SameSite=Strict'}:{})});res.end(req.method==='HEAD'?undefined:b);
  }catch{res.writeHead(404);res.end();}
});
await Promise.all([new Promise(r=>maps.listen(config.mapsPort,'127.0.0.1',r)),new Promise(r=>client.listen(config.clientPort,'127.0.0.1',r))]);
await writeFile(readyFile,JSON.stringify({maps:'https://127.0.0.1:'+config.mapsPort,client:'https://127.0.0.1:'+config.clientPort+config.base}));
for(const signal of ['SIGTERM','SIGINT'])process.on(signal,()=>{maps.close();client.close(()=>process.exit(0));});
