// Owned HTTPS fixture ingress, with a separate client origin and explicit routes.
import https from 'node:https';
import http from 'node:http';
import {readFile,stat,writeFile} from 'node:fs/promises';
import {resolve,sep,extname} from 'node:path';
import {liveRelease} from './release-fixture.mjs';
const [directory,configPath,readyFile,cert,key]=process.argv.slice(2);
const config=JSON.parse(await readFile(configPath,'utf8')),root=resolve(directory);
const tls={cert:await readFile(cert),key:await readFile(key)};
const maps=https.createServer(tls,(req,res)=>{
  const route=req.url.startsWith('/maps/assets/')?config.assets:req.url.startsWith('/maps/public/')?config.tiles:null;
  if(!route){res.writeHead(404);res.end();return;}
  const target=http.request(route+req.url,{method:req.method,headers:{...req.headers,host:new URL(route).host}},up=>{res.writeHead(up.statusCode,up.headers);up.pipe(res);});
  target.setTimeout(10000,()=>target.destroy());target.on('error',()=>{res.writeHead(502);res.end();});req.pipe(target);
});
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json'};
const client=https.createServer(tls,async(req,res)=>{
  try{
    const pathname=new URL(req.url,'https://fixture.invalid').pathname;
    if(config.discovery&&await liveRelease({base:config.base,services:{search:config.discovery,routing:config.routing}},req,res))return;
    // The routing fixture serves one fixed principal; the page is told of it at the fixture session address.
    if(!config.discovery&&req.method==='GET'&&pathname===config.base+'api/v1/auth/session'){
      res.writeHead(200,{'Content-Type':'application/json','Cache-Control':'no-store'});
      res.end(JSON.stringify({available:true,authenticated:true,mfa:false,subject:'owned-fixture',csrf:'f'.repeat(43),expires_at:new Date(Date.now()+3600000).toISOString()}));return;
    }
    if(pathname.startsWith(config.base+'api/')){
      const relative=pathname.slice(config.base.length);
      const upstream=config.routing&&(relative.startsWith('api/v1/routes/')||relative.startsWith('api/v1/saved-routes')||relative.startsWith('api/v1/inspection/'))?config.routing:config.discovery&&/^api\/v1\/(?:search|reverse|features|pois)(?:[/-]|$)/.test(relative)?config.discovery:config.edge;
      const target=http.request(upstream+'/'+req.url.slice(config.base.length),{method:req.method,headers:{...req.headers,host:new URL(upstream).host}},up=>{res.writeHead(up.statusCode,up.headers);up.pipe(res);});
      res.on('close',()=>{if(!res.writableEnded)target.destroy();});target.setTimeout(5000,()=>target.destroy());target.on('error',()=>{res.writeHead(502);res.end();});req.pipe(target);return;
    }
    if(req.method!=='GET'&&req.method!=='HEAD'){res.writeHead(405);res.end();return;}
    let path=new URL(req.url,'https://fixture.invalid').pathname;
    if(!path.startsWith(config.base)){res.writeHead(404);res.end();return;}
    path=path.slice(config.base.length)||'index.html';
    const file=resolve(root,path);
    if(!file.startsWith(root+sep)||!(await stat(file)).isFile()){res.writeHead(404);res.end();return;}
    const b=await readFile(file);res.writeHead(200,{'Content-Type':mime[extname(file)]??'application/octet-stream','Content-Length':b.length,'Cache-Control':'no-store'});res.end(req.method==='HEAD'?undefined:b);
  }catch{res.writeHead(404);res.end();}
});
await Promise.all([new Promise(r=>maps.listen(config.mapsPort,'127.0.0.1',r)),new Promise(r=>client.listen(config.clientPort,'127.0.0.1',r))]);
await writeFile(readyFile,JSON.stringify({maps:'https://localhost:'+config.mapsPort,client:'https://localhost:'+config.clientPort+config.base}));
for(const signal of ['SIGTERM','SIGINT'])process.on(signal,()=>{maps.close();client.close(()=>process.exit(0));});
