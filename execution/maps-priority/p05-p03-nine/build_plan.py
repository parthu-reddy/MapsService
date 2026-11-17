"""Write execution/CURRENT-BATCH.json for the nine P05/P03 original procedures.

Freezes the post-PR-24 ledger as this batch's baseline and maps every original
precondition, step and assertion to the live test that checks it.
"""
import hashlib, json, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
LEDGER = 'execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json'
SPEC = 'tests/e2e/maps-live/p05-authorization.spec.ts'
SHARED = ('Shared actor fixture (anonymous, viewer, editor A, editor B, MFA publisher with OTP+password, revoked user, '
          'scoped jobs:execute worker) created and exercised in the beforeAll of "original P05 shared actors" on one owned '
          'Caddy/Java Identity/Java Gateway/Go edge/PostGIS review stack; the publisher publishes and the worker executes a job there.')
P03 = ('Fresh clean checkout of the batch commit on the owned review stack; the test records Docker platform and every service image digest, '
       'and an independent labelled sentinel volume (64 KiB random bytes plus recorded SHA-256) outside every service mount is digested before and after.')
TOOLING = 'Implemented product paths plus the recorded command in VERIFICATION.json; any missing prerequisite fails the run instead of passing.'
FORGE = ('The owned-fixture tool internal/identity/fixture_credential_test.go re-signs a live relay\'s own Java claims with exactly one change '
         'and replaces the server-held credential, so the forged token reaches the real Java MapsSessionTokens verifier through Caddy, Gateway and edge.')

def test(name):
    return f'{SPEC}::{name}'

T = {
 'P05-T005': ('original P05-T005 incorrect JWT issuer is rejected', [
   SHARED, FORGE + ' Variant issuer: correctly signed by the trusted key with iss https://untrusted-issuer.maps-review.test/maps; a re-signed valid control passes first.', TOOLING],
  ['Present the forged credential to a protected read and write and the session endpoint.'],
  ['Read and write 401 SIGN_IN_REQUIRED with no-store and no table delta; Java logs stage=issuer for each refusal with no token text; responses carry no JWT-shaped text.']),
 'P05-T006': ('original P05-T006 incorrect JWT audience is rejected', [
   SHARED, FORGE + ' Variant audience: trusted issuer and key, aud food-delivery.', TOOLING],
  ['Present it to the first-party protected read and write.'],
  ['401 SIGN_IN_REQUIRED, no table delta, Java stage=audience on every refusal.']),
 'P05-T007': ('original P05-T007 expired or not-yet-valid session cannot mutate', [
   SHARED, FORGE + ' Zero-skew policy: iat inclusive, exp exclusive (asserted by the Java unit test at equality); variants exp=now-1 and iat=now+30.', TOOLING],
  ['Send read, write, refresh and activity requests with each credential.'],
  ['Each returns 401 with Java stage=expired or premature; refresh/activity do not extend (relay credential unchanged); no table delta.']),
 'P05-T008': ('original P05-T008 unknown signing key and algorithm substitution fail closed', [
   SHARED, FORGE + ' Variants unknown_kid, untrusted_key, alg none, HS256 keyed by the public key, and jku/x5u/jwk headers naming a canary key server reachable from Identity (reachability control asserted).', TOOLING],
  ['Call protected endpoints with each variant.'],
  ['All 401 with the expected Java stage (key_id, signature, algorithm, header); the canary records no KEY_FETCH; no table delta.']),
 'P05-T009': ('original P05-T009 signing-key rotation preserves valid session policy', [
   SHARED, 'Owned rotation volume supplies Java Identity application-maps.yml: local-2 signs with local-1 still trusted (overlap), then local-1 removed (revoked); restart is the documented reload.', TOOLING],
  ['Rotate keys; test the old-key session, a new-key session and the old session after revocation, then restore.'],
  ['Overlap: both sessions read 200 and grants stay enforced, new logins carry kid local-2; revoked: the old session gets 401 with stage key_id and no change while the new one works; no credential text in evidence.']),
 'P05-T013': ('original P05-T013 credentialed CORS allows only configured origins', [
   SHARED, 'Approved origin https://maps-review.test plus unapproved, suffix, null and http origins.', TOOLING],
  ['Inspect preflight and credentialed responses for private, session and public paths.'],
  ['Never * and never Access-Control-Allow-Credentials on private paths; unapproved origins get no ACAO, refused preflight and 403 foreign mutations with no delta; legitimate public preflight gets only GET,HEAD.']),
 'P05-T027': ('original P05-T027 rate limits cover identity network and expensive operations', [
   SHARED, 'Declared budgets: Go relay export 60/min per actor (fixed DB minute), Gateway 30/s per client on private routes.', TOOLING],
  ['Exceed them across three connections and forged X-Forwarded-For/X-Real-IP variants; wait for the hinted reset.'],
  ['429 ADMISSION_EXCEEDED at request 61 with Retry-After equal to the DB window reset (+-1 s); spoofed headers still 429; another actor and a bystander client unaffected; recovery after the hint.']),
 'P03-T008': ('original P03-T008 transient dependency outage recovers without permission bypass', [
   P03, 'Ready stack; stop identity, identity-database and database in turn inside the owned project.', TOOLING],
  ['Observe edge readiness, health and owner/ungranted/anonymous/public requests during each outage; restart and observe recovery.'],
  ['Protected work 503 AUTHORITY_UNAVAILABLE no-store, no write, no downgrade; grants enforced after recovery; readiness returns 200 without data deletion; row state and sentinel digest unchanged.']),
 'P03-T010': ('original P03-T010 untrusted forwarded headers cannot select external origin', [
   P03, 'Untrusted ingress container sends forged Host, X-Forwarded-Host/Proto/Port, Forwarded and related headers to Caddy and directly to the Gateway.', TOOLING],
  ['Request generated asset URLs (tilejson, style, config, capabilities) and authentication endpoints, and render sign-in with hostile return parameters.'],
  ['No response or header reflects the attacker origin; no redirect leaves the configured origin; generated URLs name https://maps-review.test; rendered sign-in stays on origin with no foreign request; sentinel unchanged.']),
}

def main():
    tracker_path = 'docs/implementation-plan/PLAN-TRACKER.json'
    baseline_path = HERE/'BASELINE-LEDGER.json'
    if not baseline_path.exists():
        shutil.copyfile(ROOT/LEDGER, baseline_path)
    baseline = json.loads(baseline_path.read_text())
    rows = {r['scenario_id']: r for r in json.loads((ROOT/LEDGER).read_text())['rows']}
    previous = ROOT/'execution/maps-priority/p05-p08-nine/CURRENT-BATCH.json'
    if not previous.exists():
        shutil.copyfile(ROOT/'execution/CURRENT-BATCH.json', previous)
    targets = []
    for sid, (name, pre, steps, expected) in T.items():
        row = rows[sid]; o = row['original_procedure']
        assert [len(o['preconditions']), len(o['steps']), len(o['expected'])] == [len(pre), len(steps), len(expected)], sid
        mapping = {f'{k}:{i}': {'remaining_checks': [t, test(name)]} for k, ts in [('preconditions', pre), ('steps', steps), ('expected', expected)] for i, t in enumerate(ts)}
        targets.append({'scenario_id': sid, 'owner': row['owner'], 'original_procedure': o,
            'original_procedure_sha256': hashlib.sha256(json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest(),
            'dependencies': row['dependencies'], 'implementation_scope': [test(name)], 'acceptance_mapping': mapping,
            'remaining_work': ['Verify the original procedure on the owned Java/Go stack and record its receipt.'],
            'existing_evidence': {'existing_test_keys': row['existing_test_keys'], 'inherited_gap': row['inherited_gap'], 'transitive_external_gates': row['transitive_external_gates']}})
    plan = {'schema_version': 1, 'batch_id': 'maps-p05-p03-nine', 'status': 'unfinished', 'ledger_path': LEDGER, 'tracker_path': tracker_path,
            'baseline_ledger': {'path': str(baseline_path.relative_to(ROOT)), 'sha256': hashlib.sha256(baseline_path.read_bytes()).hexdigest()},
            'baseline_counts': {k: baseline[k] for k in ['current_passed', 'new_passed', 'remaining']},
            'baseline_main': 'b9d0fb2',
            'previous_batch': {'plan': 'execution/maps-priority/p05-p08-nine/CURRENT-BATCH.json', 'checkpoint': 'execution/maps-priority/p05-p08-nine/CHECKPOINT.json'},
            'verification': {'heavy_concurrency': 1, 'shared_gates': 'once_after_related_changes'},
            'review': 'execution/maps-priority/p05-p03-nine/PREFLIGHT.md', 'targets': targets}
    (ROOT/'execution/CURRENT-BATCH.json').write_text(json.dumps(plan, indent=2, ensure_ascii=False)+'\n')

if __name__ == '__main__':
    main()
