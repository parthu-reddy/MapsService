"""Private, owned Keycloak fixture material. Never put credentials in evidence."""
from pathlib import Path
import json,secrets,uuid

def create(runtime,issuer_port,origin,base='/',extra_users=()):
    runtime.mkdir(parents=True,exist_ok=True);runtime.chmod(0o700)
    password=secrets.token_urlsafe(32);secret=secrets.token_urlsafe(32)
    names=['viewer','editor-a','editor-b','publisher','privileged-weak',*extra_users]
    projects=['chromium-desktop','firefox-desktop','webkit-desktop','chromium-android-emulated','webkit-ios-emulated']
    names += [kind+'-'+project for project in projects for kind in ['viewer','publisher']]
    users={name:str(uuid.uuid5(uuid.NAMESPACE_URL,'maps-fixture:'+name)) for name in names}
    browser_users={project:{kind:dict(username=kind+'-'+project,subject=users[kind+'-'+project],otp_secret=secrets.token_urlsafe(20)) for kind in ['viewer','publisher']} for project in projects}
    otp=secrets.token_urlsafe(20)
    admin_password=secrets.token_urlsafe(32)
    (runtime/'keycloak.env').write_text('KC_BOOTSTRAP_ADMIN_USERNAME=maps-fixture-admin\nKC_BOOTSTRAP_ADMIN_PASSWORD='+admin_password+'\n')
    def execution(auth,priority,config=None,flow=None,requirement='REQUIRED'):
        x=dict(authenticator=auth,priority=priority,requirement=requirement,authenticatorFlow=bool(flow),userSetupAllowed=False)
        if config:x['authenticatorConfig']=config
        if flow:x['flowAlias']=flow
        return x
    realm=dict(realm='maps-fixture',enabled=True,sslRequired='none',registrationAllowed=False,resetPasswordAllowed=False,loginWithEmailAllowed=False,duplicateEmailsAllowed=True,accessTokenLifespan=900,
      browserFlow='maps-browser',otpPolicyType='totp',otpPolicyAlgorithm='HmacSHA1',otpPolicyDigits=6,otpPolicyPeriod=30,
      authenticatorConfig=[dict(alias='password-amr',config={'default.reference.value':'pwd','default.reference.maxAge':'900'}),dict(alias='otp-amr',config={'default.reference.value':'otp','default.reference.maxAge':'900'})],
      authenticationFlows=[
        dict(alias='maps-browser',providerId='basic-flow',topLevel=True,builtIn=False,authenticationExecutions=[execution('auth-username-password-form',10,'password-amr'),execution(None,20,flow='maps-otp',requirement='CONDITIONAL')]),
        dict(alias='maps-otp',providerId='basic-flow',topLevel=False,builtIn=False,authenticationExecutions=[execution('conditional-user-configured',10),execution('auth-otp-form',20,'otp-amr')])],
      clients=[dict(clientId='maps-bff',enabled=True,protocol='openid-connect',publicClient=False,secret=secret,standardFlowEnabled=True,directAccessGrantsEnabled=False,implicitFlowEnabled=False,serviceAccountsEnabled=False,fullScopeAllowed=False,redirectUris=[origin+base+'api/v1/auth/callback'],webOrigins=[],attributes={'pkce.code.challenge.method':'S256'},protocolMappers=[dict(name='authentication-methods',protocol='openid-connect',protocolMapper='oidc-amr-mapper',consentRequired=False,config={'id.token.claim':'true','access.token.claim':'false'})])],users=[])
    for name,subject in users.items():
        credentials=[dict(type='password',value=password,temporary=False)]
        secret_otp=otp if name=='publisher' else next((browser_users[project]['publisher']['otp_secret'] for project in projects if name=='publisher-'+project),None)
        if secret_otp:credentials.append(dict(type='otp',secretData=json.dumps(dict(value=secret_otp)),credentialData=json.dumps(dict(subType='totp',digits=6,counter=0,period=30,algorithm='HmacSHA1'))))
        realm['users'].append(dict(id=subject,username=name,enabled=True,email='shared-fixture@example.invalid',emailVerified=True,firstName='Fixture',lastName=name,credentials=credentials,requiredActions=[]))
    uploads=runtime/'import';uploads.mkdir();(uploads/'maps-fixture-realm.json').write_text(json.dumps(realm))
    (runtime/'client-secret').write_text(secret)
    (runtime/'policy.json').write_text(json.dumps(dict(revoked_signing_keys=[],privileged_subjects=[users['publisher'],users['privileged-weak'],*[users['publisher-'+project] for project in projects]])))
    config=dict(issuer=f'http://127.0.0.1:{issuer_port}/realms/maps-fixture',client_id='maps-bff',client_secret_file=str(runtime/'client-secret'),public_origin=origin,base_path=base,key_policy_file=str(runtime/'policy.json'),allow_loopback_provider_http=True)
    (runtime/'identity.json').write_text(json.dumps(config))
    material=dict(browser_users=browser_users,admin_username='maps-fixture-admin',admin_password=admin_password,password=password,otp_secret=otp,subjects=users,config=str(runtime/'identity.json'),policy=str(runtime/'policy.json'),issuer=config['issuer'])
    (runtime/'fixture.json').write_text(json.dumps(material))
    for p in runtime.glob('*'):
        if p.is_file():p.chmod(0o600)
    return material
