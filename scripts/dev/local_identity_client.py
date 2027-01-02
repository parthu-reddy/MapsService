"""Contract-test client for the owned local Docker stack, never a product SDK.

Promotes the existing private-area observation client. Cookies/OTP/CSRF stay in
memory; TLS is always verified and only synthetic users are accepted.
"""
from pathlib import Path
import http.client
import json
import os
import re
import ssl
import subprocess
import sys
import uuid

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/performance'))
import app_sign_in  # noqa: E402

ORIGIN='https://localhost:8443'
PROJECT=os.environ.get('MAPS_LIVE_COMPOSE_PROJECT','maps-local-identity')
def docker(*args):
    result=subprocess.run(['docker',*args],capture_output=True,text=True,timeout=15)
    return result.stdout.strip() if result.returncode==0 else ''
def local_app(project=PROJECT):
    """The app's own IdentityService in the local stack (deploy/compose.local-identity.json), as app_sign_in.py wants it.
    labouffe.in stands in front of it on the server; the sign-in goes by the Origin that is sent, not by the address."""
    def send(method,path,headers=None,body=None):
        address=re.fullmatch(r'127\.0\.0\.1:([0-9]{2,5})',docker('port',f'{project}-identity-app-1','8086/tcp'))
        if not address:raise RuntimeError('The app of the local stack is not running')
        connection=http.client.HTTPConnection('127.0.0.1',int(address[1]),timeout=15)
        try:
            data=None if body is None else json.dumps(body).encode()
            connection.request(method,path,data,{**(headers or {}),**({} if data is None else {'Content-Type':'application/json'})})
            answer=connection.getresponse();return answer.status,answer.getheaders(),answer.read(65536)
        finally:connection.close()
    return send
def local_code(project=PROJECT):
    """phone -> the code that the local stack would have sent."""
    return lambda phone:docker('exec',f'{project}-identity-cache-1','redis-cli','--raw','GET',f'OTP:{phone}:LOGIN')
class LocalIdentityClient:
    def __init__(self,cafile=None,origin=ORIGIN,app=None,code=None):
        """origin: https://localhost:<port> of a local stack, verified against cafile (the proxy's root certificate)."""
        local=re.fullmatch(r'https://localhost:([0-9]{2,5})',origin)
        if not local:raise ValueError('Owned localhost origin required')
        self.cookies={};self.csrf='';self.headers={};self.origin=origin;self.app=app or local_app();self.code=code or local_code()
        self.host,self.port='localhost',int(local.group(1))
        self.transport=ssl.create_default_context(cafile=str(cafile or ROOT.parent/'private-area-live/caddy-root.pem'))
    def req(self,method,path,body=None,headers=None):
        if not path.startswith('/api/v1/') or path.startswith('//') or '#' in path:raise ValueError('Owned API path required')
        supplied=dict(headers or {})
        if self.cookies:supplied['Cookie']='; '.join(f'{key}={value}' for key,value in self.cookies.items())
        if body is not None:
            supplied['Content-Type']='application/json'
            body=(body if isinstance(body,str) else json.dumps(body)).encode()
        connection=http.client.HTTPSConnection(self.host,self.port,context=self.transport,timeout=8)
        try:
            connection.request(method,path,body,supplied);response=connection.getresponse();raw=response.read(524289)
            if len(raw)>524288:raise ValueError('Bounded contract response required')
            for name,line in response.getheaders():
                if name.lower()=='set-cookie':
                    key,value=line.split(';',1)[0].split('=',1)
                    if value:self.cookies[key]=value
                    else:self.cookies.pop(key,None)
            self.headers={key:response.getheader(key) for key in ['Cache-Control','Vary','Content-Type','ETag']}
            try:value=json.loads(raw)
            except ValueError:value={}
            return response.status,value
        finally:connection.close()
    def mutation(self,method,path,body=None,**headers):
        return self.req(method,path,body,{'Origin':self.origin,'X-CSRF-Token':self.csrf,**headers})
    def session(self):
        status,value=self.req('GET','/api/v1/maps-session/session')
        if status!=200:raise RuntimeError('Owned current session unavailable')
        return value
    def login(self,phone):
        if not re.fullmatch('9000[0-9]{6}',phone):raise ValueError('Synthetic phone required')
        current=self.session()
        if not current.get('available') or current.get('authenticated'):raise RuntimeError('Owned anonymous fixture required')
        self.csrf=current['csrf']
        cookie=app_sign_in.sign_in(self.app,phone,self.code,'Owned Maps contract')
        handed=app_sign_in.maps_pass(self.app,cookie,self.origin,current['challenge'])
        status,value=self.mutation('POST','/api/v1/maps-session/login',{'pass':handed})
        if status!=200 or not value.get('signed_in'):raise RuntimeError('Owned Java sign-in refused')
        current=self.session()
        if not current.get('authenticated') or current.get('authority')!='https://identity.local/maps':raise RuntimeError('Owned identity scope required')
        self.csrf=current['csrf'];return str(uuid.UUID(current['subject']))
    def logout(self):
        if not self.cookies:return
        current=self.session()
        if not current.get('authenticated'):return
        self.csrf=current['csrf'];status,value=self.mutation('POST','/api/v1/maps-session/logout')
        if status!=200 or not value.get('upstream_revoked'):raise RuntimeError('Owned sign-out cleanup refused')
