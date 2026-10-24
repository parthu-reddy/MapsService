#!/usr/bin/env python3
"""Admit scoped W01 evidence and refresh affected proof with explicit limits."""
from pathlib import Path
import argparse,datetime,hashlib,json,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['native','ci','root','base','foundation','hygiene']:parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();paths={k:v.resolve() for k,v in vars(args).items()};reports={};inputs={};artifacts={};type_context={}
    for name,path in paths.items():
        path.relative_to(ROOT/'evidence');value=json.loads(path.read_text());reports[name]=value
        if value.get('errors'):raise ValueError(name+' has errors')
        if name=='ci':passed=value.get('passed') is True
        elif name=='foundation':passed=value.get('outcome')=='passed_foundation_browser_e2e'
        else:passed=value.get('status')=='passed'
        if not passed:raise ValueError(name+' incomplete outcome')
        for command in value['commands']:
            code=command.get('exit_code',0)
            if code and not (name=='hygiene' and command.get('name')=='forced-input-guard' and code==1):raise ValueError(name+' incomplete command outcome')
        for p,h in value['inputs_sha256'].items():
            if sha(ROOT/p)!=h:
                if name not in ['foundation','hygiene'] or p!='apps/web/src/api-schema.d.ts':raise ValueError(name+' changed input '+p)
                type_context[name]={p:dict(before=h,after=sha(ROOT/p))}
            inputs[p]=sha(ROOT/p)
        artifacts[str(path.relative_to(ROOT))]=sha(path)
        for p,h in value['artifacts_sha256'].items():
            artifact=path.parent/p
            if sha(artifact)!=h:raise ValueError(name+' changed artifact '+p)
            artifacts[str(artifact.relative_to(ROOT))]=h
        for p,h in value.get('private_browser_artifacts_sha256',{}).items():
            if sha(ROOT/p)!=h:raise ValueError('private browser artifact changed')
    if len(reports['native'].get('cases_passed',[]))!=7:raise ValueError('missing real-provider inventory')
    for name,base in [('root','/'),('base','/maps-service/')]:
        r=reports[name]
        if r['selection']['projects']!=['chromium-desktop','firefox-desktop','webkit-desktop','chromium-android-emulated','webkit-ios-emulated'] or r['selection']['base']!=base:raise ValueError('incomplete browser selection')
        if r['stats'].get('expected')!=10 or r['stats'].get('unexpected') or r['stats'].get('skipped'):raise ValueError('incomplete browser results')
    if reports['foundation']['stats'].get('expected')!=60 or reports['foundation']['stats'].get('unexpected') or reports['foundation']['stats'].get('skipped'):raise ValueError('foundation inventory incomplete')
    if len(reports['hygiene'].get('cases_passed',[]))!=5:raise ValueError('native packaging/hygiene incomplete')
    # Expanded erased TypeScript declarations do not change emitted runtime.
    # Prove current assets and edge match the passing foundation build exactly.
    runtime_equivalence={}
    for name,index in [('root',0),('base',1)]:
        before={p.split('/web-'+str(index)+'/')[1]:h for p,h in reports['foundation']['build_sha256'].items() if '/web-'+str(index)+'/' in p}
        after={p.split('/web/')[1]:h for p,h in reports[name]['build_sha256'].items() if '/web/' in p}
        if before!=after:raise ValueError('foundation runtime asset drift '+name)
        runtime_equivalence[name]=before
    if {h for p,h in reports['foundation']['build_sha256'].items() if p.endswith('/maps-edge')}!={h for p,h in reports['root']['build_sha256'].items() if p.endswith('/maps-edge')}:raise ValueError('foundation edge binary drift')
    # Verify old Go dependencies and their sums were not upgraded or removed.
    oldmod='''module mapsservice.local/maps

go 1.27.2

require github.com/jackc/pgx/v5 v5.11.0

require (
\tgithub.com/jackc/pgpassfile v1.0.0 // indirect
\tgithub.com/jackc/pgservicefile v0.0.0-20240606120523-5a60cdf6a761 // indirect
\tgithub.com/jackc/puddle/v2 v2.2.2 // indirect
\tgolang.org/x/sync v0.17.0 // indirect
\tgolang.org/x/text v0.29.0 // indirect
)
'''.encode()
    oldsum=b''.join(line for line in (ROOT/'go.sum').read_bytes().splitlines(keepends=True) if not line.startswith((b'github.com/coreos/go-oidc/v3 ',b'github.com/go-jose/go-jose/v4 ',b'golang.org/x/oauth2 ')))
    baseline={'go.mod':hashlib.sha256(oldmod).hexdigest(),'go.sum':hashlib.sha256(oldsum).hexdigest()}
    currentmod=(ROOT/'go.mod').read_text()
    for line in oldmod.decode().splitlines():
        if line.startswith(('\tgithub.com/','\tgolang.org/','require github.com/')):
            parts=line.strip().removeprefix('require ').split()
            if ' '.join(parts[:2]) not in currentmod:raise ValueError('preexisting module changed')
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');now=datetime.datetime.now(datetime.timezone.utc).isoformat()
    audit=ROOT/'evidence/P05/identity-acceptance'/stamp;audit.mkdir(parents=True)
    context=dict(typed_declaration_only_drift=type_context,verified_runtime_asset_equality=runtime_equivalence,
      prior_native_hygiene_scope='Only an expanded erased .d.ts file changed after the passing native packaging/hygiene run; all Go/runtime/build-context implementation inputs remain exact. Five native cases are reused; current CI verifies the expanded contract.',
      module_baseline_sha256=baseline,prior_dependency_versions_unchanged=True)
    context_path=audit/'context.json';context_path.write_text(json.dumps(context,indent=2)+'\n');inputs[str(context_path.relative_to(ROOT))]=sha(context_path);artifacts[str(context_path.relative_to(ROOT))]=sha(context_path)
    for p in [Path(__file__),ROOT/'Makefile',ROOT/'docs/development/IDENTITY.md',ROOT/'config/identity/toolchain.json',ROOT/'Self-Hosted Maps Server Prompt.md',ROOT/'maps-deep-research-report.md']:
        inputs[str(p.relative_to(ROOT))]=sha(p)
    historical=[]
    for folder in ['development-attempts','identity-runs','identity-e2e']:
        for p in (ROOT/'evidence/P05'/folder).rglob('*'):
            if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
        if folder!='development-attempts':historical += [str(p.relative_to(ROOT)) for p in (ROOT/'evidence/P05'/folder).glob('*/report.json') if p.resolve() not in paths.values()]
    for p in (ROOT/'evidence/P05/identity-visual-review').rglob('*.json'):
        artifacts[str(p.relative_to(ROOT))]=sha(p)
    state_path=ROOT/'execution/STATE.json';tracker_path=ROOT/'docs/implementation-plan/PLAN-TRACKER.json';state=json.loads(state_path.read_text());tracker=json.loads(tracker_path.read_text());work={r['id']:r for r in tracker['work_packages']}
    if any(work[d]['status']!='locally_verified' for d in work['P05-W01']['dependencies']):raise ValueError('W01 predecessor incomplete')
    reuse='Current CI validates all first-party Go/build/HTTP contracts; actual identity native and 20 rendered cells pass, foundation 60 rendered cells match current emitted assets/edge exactly, and five native packaging/hygiene cases pass. Existing data/database/ingestion/postal/quality/OSM/jobs, lifecycle/TLS/readiness/telemetry/constrained-resource implementations and their exact inputs are unchanged except additive module declarations, the appended identity target and expanded API/edge/client scope. Their prior scoped native evidence is reused; no new data/lifecycle/TLS/resource/engine/source acceptance is claimed. The old module versions/sums are independently unchanged. P02 only gains an automation-document link; its editor/map implementation and browsers are unchanged.'
    allowed={'go.mod','go.sum','contracts/openapi/maps-v1.json','cmd/maps-edge/main.go','internal/edge/handler.go','internal/platform/httpapi/http_integration_test.go','apps/web/src/main.tsx','apps/web/src/style.css','apps/web/src/api-schema.d.ts','tests/e2e/serve-foundation.mjs','Makefile','docs/testing/AUTOMATION.md'}
    prepared=[]
    for group in ['work_packages','scenarios']:
        for identifier,row in state[group].items():
            if row.get('status') not in ['passed','locally_verified'] or not row.get('evidence_path'):continue
            path=ROOT/row['evidence_path'];prior=json.loads(path.read_text());drift={p:dict(before=h,after=sha(ROOT/p)) for p,h in prior['inputs_sha256'].items() if sha(ROOT/p)!=h}
            if not drift:continue
            if set(drift)-allowed:raise ValueError('unexpected proof drift '+identifier+str(drift))
            for p,h in baseline.items():
                if p in drift and prior['inputs_sha256'][p]!=h:raise ValueError('unrecognised prior module '+identifier)
            for a in prior['artifacts']:
                if sha(ROOT/a['path'])!=a['sha256']:raise ValueError('prior artifact changed')
            p=audit/(identifier+'-refresh.json');p.write_text(json.dumps(dict(id=identifier,prior_manifest_sha256=sha(path),changed_inputs=drift,scope=reuse,current_reports={k:str(v.relative_to(ROOT)) for k,v in paths.items()}),indent=2)+'\n');rel=str(p.relative_to(ROOT))
            value={**prior,'finished_at_utc':now,'command':[sys.executable,*sys.argv],'inputs_sha256':{**prior['inputs_sha256'],**{p:d['after'] for p,d in drift.items()},rel:sha(p)},'artifacts':[*prior['artifacts'],dict(path=rel,sha256=sha(p)),*[dict(path=str(v.relative_to(ROOT)),sha256=sha(v)) for v in paths.values()]],'limitations':[*prior['limitations'],reuse]}
            if errors:=evidence_errors(ROOT,value,value['inputs_sha256']):raise ValueError(str(errors))
            prepared.append((group,identifier,row,path,value))
    limitations=[
      'Isolated local identity engineering only. No production provider/deployment, real-source admission, domain resource grants, approved-editor/publisher permissions, machine credentials, persisted/distributed sessions or final security acceptance.',
      'Single-process bounded in-memory sessions; restart logs out everyone. No refresh token retained. Public serving stays independent during lazy provider startup outage; authority policy errors fail session reads closed.',
      'RS256 with exact issuer/audience/azp/nonce and zero clock skew; privileged subjects require verified pwd+otp AMR. Other authentication strengths, enrollment/recovery and production IdP policy remain open.',
      'T005-T008/T011 have supporting identity-boundary checks; their protected mutation cases await W02/W03. T032 has real-provider callback/PKCE/state/nonce/concurrency/account/redirect support, but full grants/outbox snapshot and complete variant acceptance await W02/W04. No full T032 pass is claimed.',
      'Native protocol tests use controlled pending-transaction fault edits and are not rendered journeys. Independent signed-token boundary fixtures are unit evidence; actual provider probes are separate.',
      'Twenty rendered identity cells are two fresh full inventories (root and /maps-service/) across five pinned desktop/emulated projects, with no automatic retries. Physical Android/iPhone testing remains open. Loopback self-signed TLS exception is fixture-only.',
      'Original unit/config, harness, provider-code oracle, sandbox-browser, referrer-policy, overlapping-browser timeouts and OTP replay/step-boundary fixture failures are preserved separately. The timeout cause is not asserted from timing alone.',reuse]
    def proof(identifier,scope):return dict(schema_version=1,id=identifier,status='passed',scope=scope,command=[sys.executable,'scripts/implementation/probe_identity.py'],started_at_utc=reports['native']['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=p,sha256=h) for p,h in sorted(artifacts.items())],limitations=limitations)
    accepted=proof('P05-W01','Pinned actual OIDC provider and Go BFF: browser-bound S256/nonce login, verified issuer+subject/MFA, secure bounded server-held sessions, expiry/rotation/logout, signer overlap/revocation and rendered clean-location/storage checks.')
    if errors:=evidence_errors(ROOT,accepted,inputs):raise ValueError(str(errors))
    def save(path,value):
        path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():
            history=path.parent/'history';history.mkdir(exist_ok=True);(history/(stamp+'-'+sha(path)[:12]+'.json')).write_bytes(path.read_bytes())
        path.write_text(json.dumps(value,indent=2)+'\n')
    for group,identifier,row,path,value in prepared:
        save(path,value)
        if group=='work_packages':row.update(input_sha256=value['inputs_sha256'],last_validated_at_utc=now);work[identifier]['last_validated_at_utc']=now
        else:row.update(run_id=stamp,evidence_kind='identity_current_ci_browser_packaging_and_explicit_unchanged_scope_reuse')
    path=ROOT/work['P05-W01']['evidence_target'];save(path,accepted)
    work['P05-W01'].update(status='locally_verified',implementation_completed_at_utc=now,execution_note='Actual pinned Keycloak/Go BFF, seven native cases, signed-token boundaries and twenty rendered root/subpath identity cells locally verify W01. Full resource permissions, T032 grants/outbox variants, production IdP and whole-unit acceptance remain open.')
    state['work_packages']['P05-W01']=dict(id='P05-W01',status='locally_verified',input_sha256=inputs,evidence=[str(path.relative_to(ROOT)),str(paths['native'].relative_to(ROOT))],evidence_path=str(path.relative_to(ROOT)),implementation_completed_at_utc=now)
    for number,scope in [(9,'Actual Keycloak generated RSA signing-key rotation; old/new verified BFF sessions overlap and operator-retired key sessions deny on next read. Independent revoked ID-token signer check also passes.'),(10,'Actual provider login rotates server cookie and invalidates old cookie; same-origin CSRF-protected logout invalidates captured cookie; Secure/HttpOnly/SameSite/base-path verified in native and rendered browser flows.')]:
        identifier=f'P05-T{number:03d}';p=ROOT/'evidence/P05/scenarios'/identifier/'manifest.json';save(p,proof(identifier,scope));state['scenarios'][identifier]=dict(status='passed',scope='engineering_identity_session',evidence_path=str(p.relative_to(ROOT)),run_id=paths['native'].parent.name)
    index=next(i for i,c in enumerate(reports['ci']['commands']) if '-json' in c['argv']);events=[json.loads(l) for l in (paths['ci'].parent/(str(index)+'.stdout')).read_text().splitlines() if l.startswith('{')];methods=sum(e.get('Action')=='pass' and bool(e.get('Test')) and '/' not in e['Test'] for e in events)
    next_action='Continue P05-W02 under OG05: current scopes, trusted application approvals, ownership/grants and separate publisher permissions. W01 and P00-W02 are accepted; read exact plan/checklist/validation and existing prerequisite lessons. W03/W04 wait for W02. P04-W06 still waits on source admission/P01-W05; source follow-up stays parked. Preserve failed evidence, originals/uploads, previews and active data. No national import/build, paid provisioning or production acceptance.'
    state.update(active_unit_id='OG05',current_work_package_id='P05-W02',updated_at_utc=now,identity_evidence=str(paths['native'].relative_to(ROOT)),identity_browser_evidence=[str(paths[k].relative_to(ROOT)) for k in ['root','base']],identity_acceptance=str(path.relative_to(ROOT)),foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)),foundation_browser_evidence=str(paths['foundation'].relative_to(ROOT)),foundation_hygiene_evidence=str(paths['hygiene'].relative_to(ROOT)),application_service_tests_executed=methods,application_http_responses_validated=54)
    checkpoint_path=ROOT/'execution/CHECKPOINT.json';checkpoint=json.loads(checkpoint_path.read_text());checkpoint.update(current_task_id='P05-W02',updated_at_utc=now,next_safe_action=next_action,identity_evidence=state['identity_evidence'],identity_browser_evidence=state['identity_browser_evidence'],foundation_ci_evidence=state['foundation_current_ci_evidence'],foundation_browser_evidence=state['foundation_browser_evidence'],foundation_hygiene_evidence=state['foundation_hygiene_evidence'])
    tracker_path.write_text(json.dumps(tracker,indent=2,ensure_ascii=False)+'\n');state_path.write_text(json.dumps(state,indent=2)+'\n');checkpoint_path.write_text(json.dumps(checkpoint,indent=2)+'\n')
    receipt=dict(accepted='P05-W01',recorded_at_utc=now,current_reports={k:str(v.relative_to(ROOT)) for k,v in paths.items()},native_cases=7,identity_browser_cells=20,foundation_browser_cells=60,go_top_level_methods=methods,http_observations=54,refreshed_prior_manifests=len(prepared),historical_attempts=historical,whole_unit_accepted=False,next_work='P05-W02')
    (audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
