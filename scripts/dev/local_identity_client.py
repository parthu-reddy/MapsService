"""Contract-test client for the owned local Docker stack, never a product SDK.

Promotes the existing private-area observation client. Cookies/OTP/CSRF stay in
memory; fixed localhost TLS is verified and only synthetic users are accepted.
"""
from pathlib import Path
import http.client
import json
import re
import ssl
import subprocess
import uuid

ROOT=Path(__file__).resolve().parents[2]
ORIGIN='https://localhost:8443'
def local_otp(phone):
    result=subprocess.run(['python3','scripts/dev/local_identity_stack.py','otp','--phone',phone],cwd=ROOT,capture_output=True,text=True,timeout=15)
    return result.stdout.strip() if result.returncode==0 else ''
class LocalIdentityClient:
    def __init__(self,cafile=None,otp=local_otp,origin=ORIGIN):
        """cafile: the proxy's root certificate; otp: phone -> current sign-in code (the local stack's or a deployment's);
        origin: the https://localhost:<port> origin the stack is served at."""
        if not re.fullmatch(r'https://localhost:[0-9]{2,5}',origin):raise ValueError('Owned localhost origin required')
        self.cookies={};self.csrf='';self.headers={};self.otp=otp;self.origin=origin;self.port=int(origin.rsplit(':',1)[1])
        self.transport=ssl.create_default_context(cafile=str(cafile or ROOT.parent/'private-area-live/caddy-root.pem'))
    def req(self,method,path,body=None,headers=None):
        if not path.startswith('/api/v1/') or path.startswith('//') or '#' in path:raise ValueError('Owned API path required')
        supplied=dict(headers or {})
        if self.cookies:supplied['Cookie']='; '.join(f'{key}={value}' for key,value in self.cookies.items())
        if body is not None:
            supplied['Content-Type']='application/json'
            body=(body if isinstance(body,str) else json.dumps(body)).encode()
        connection=http.client.HTTPSConnection('localhost',self.port,context=self.transport,timeout=8)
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
        self.csrf=current['csrf'];status,value=self.mutation('POST','/api/v1/maps-session/otp',{'phone_number':phone})
        if status!=200 or not value.get('sent'):raise RuntimeError('Owned OTP request refused')
        secret=self.otp(phone)
        if not re.fullmatch('[0-9]{6}',secret or ''):raise RuntimeError('Owned synthetic OTP unavailable')
        try:status,value=self.mutation('POST','/api/v1/maps-session/login',{'phone_number':phone,'otp':secret,'device_info':'Owned Maps contract','os':'local fixture','browser':'contract client'})
        finally:secret=''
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
