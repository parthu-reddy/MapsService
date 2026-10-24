import http from 'node:http';
import {readFile,stat,writeFile,rename} from 'node:fs/promises';
import {resolve,extname,sep} from 'node:path';

const [directory,readyFile,upstream,base]=process.argv.slice(2),root=resolve(directory);
if(!/^\/(?:[A-Za-z0-9_-]+\/)*$/.test(base))throw Error('Invalid fixture base');
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript','.css':'text/css'};
const server=http.createServer(async(req,res)=>{
  try{
    const url=new URL(req.url,'http://fixture.invalid');
    if(base!=='/' && url.pathname===base.slice(0,-1)){res.writeHead(308,{Location:base});res.end();return;}
    if(!url.pathname.startsWith(base)){res.writeHead(404);res.end();return;}
    const path=url.pathname.slice(base.length);
    if(path==='api/v1/capabilities'||path==='api/v1/auth/session'){
      const proxy=http.request(upstream+'/'+path+url.search,{method:req.method,headers:{Accept:'application/json'}},response=>{
        res.writeHead(response.statusCode,response.headers);response.pipe(res);
      });
      proxy.setTimeout(5000,()=>proxy.destroy());
      proxy.on('error',()=>{if(!res.headersSent)res.writeHead(503,{'Content-Type':'application/json'});res.end('{}');});
      req.pipe(proxy);return;
    }
    if(req.method!=='GET' && req.method!=='HEAD'){res.writeHead(405);res.end();return;}
    const file=resolve(root,decodeURIComponent(path||'index.html'));
    if(!file.startsWith(root+sep) || !(await stat(file)).isFile()){res.writeHead(404);res.end();return;}
    const data=await readFile(file);
    res.writeHead(200,{'Content-Type':mime[extname(file)]??'application/octet-stream','Content-Length':data.length,'Cache-Control':'no-store'});
    res.end(req.method==='HEAD'?undefined:data);
  }catch{res.writeHead(404);res.end();}
});
server.listen(0,'127.0.0.1',async()=>{
  await writeFile(readyFile+'.tmp',JSON.stringify({origin:'http://127.0.0.1:'+server.address().port,base,root,pid:process.pid}));
  await rename(readyFile+'.tmp',readyFile);
});
for(const signal of ['SIGTERM','SIGINT'])process.on(signal,()=>server.close(()=>process.exit(0)));
