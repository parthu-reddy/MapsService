import https from 'node:https';
import http from 'node:http';
import {readFile,stat,writeFile} from 'node:fs/promises';
import {resolve,extname,sep} from 'node:path';
const [directory,readyFile,upstream,base,port,cert,key]=process.argv.slice(2),root=resolve(directory);
if(!/^\/(?:[A-Za-z0-9_-]+\/)*$/.test(base))throw Error('Invalid base');
const handler=async(req,res)=>{
 try{
  const url=new URL(req.url,'https://fixture.invalid');
  res.setHeader('Referrer-Policy','same-origin');res.setHeader('Cache-Control','no-store');
  if(!url.pathname.startsWith(base)){res.writeHead(404);res.end();return;}
  const path=url.pathname.slice(base.length);
  if(path.startsWith('api/v1/')){
   if(upstream==='none'){res.writeHead(503);res.end('{}');return;}
   const proxy=https.request(upstream+'/'+path+url.search,{method:req.method,headers:req.headers,rejectUnauthorized:false},response=>{res.writeHead(response.statusCode,response.headers);response.pipe(res);});
   proxy.setTimeout(8000,()=>proxy.destroy());proxy.on('error',()=>{if(!res.headersSent)res.writeHead(503);res.end('{}');});req.pipe(proxy);return;
  }
  if(req.method!=='GET'){res.writeHead(405);res.end();return;}
  const file=resolve(root,decodeURIComponent(path||'index.html'));
  if(!file.startsWith(root+sep)||!(await stat(file)).isFile()){res.writeHead(404);res.end();return;}
  const data=await readFile(file);res.writeHead(200,{'Content-Type':{'.html':'text/html','.js':'text/javascript','.css':'text/css'}[extname(file)]??'application/octet-stream'});res.end(data);
 }catch{res.writeHead(404);res.end();}
};
const loopback=cert==='http-loopback';
const server=loopback?http.createServer(handler):https.createServer({cert:await readFile(cert),key:await readFile(key)},handler);
server.listen(Number(port),'127.0.0.1',()=>writeFile(readyFile,JSON.stringify({origin:(loopback?'http':'https')+'://127.0.0.1:'+port,base})));
for(const signal of ['SIGINT','SIGTERM'])process.on(signal,()=>server.close(()=>process.exit(0)));
