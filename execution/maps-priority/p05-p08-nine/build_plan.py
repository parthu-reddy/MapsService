"""Write execution/CURRENT-BATCH.json for the nine P05/P08 original procedures.

Freezes the current ledger as this batch's baseline and maps every original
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
P08_SHARED = ('Same shared actors (approved editors A and B, MFA publisher distinct from both) on the owned stack whose area '
              'coverage release 91000000-0000-4000-8000-000000000108 is the self-authored hole/island coverage from '
              'tests/fixtures/areas/geometry.json; areas use its multipart_hole_island case and are checked against its '
              'independent GeographicLib area/perimeter oracle and recorded tolerance.')
TOOLING = 'Implemented product paths plus the recorded command in VERIFICATION.json; any missing prerequisite fails the run instead of passing.'

def test(name):
    return f'{SPEC}::{name}'

T = {
 'P05-T023': ('original P05-T023 concurrent revoke and edit serialise without unauthorised write', [
   SHARED, 'Grant B read+edit on an A area; an operator transaction holds the resource_authorities row lock (the lock grant, revoke and edit share in access.Store.authorize); B\'s PUT, admitted by Java session validation, the Gateway and Go actor resolution, waits at that lock while its grant is still committed (asserted).', TOOLING],
  ['Both orders forced with the database barrier: revoke queued before the edit, and edit queued before the revoke; waiter order asserted from pg_stat_activity before release.',
   'The edit transaction rechecks the current grant and epoch at authorize under FOR UPDATE; epochs, committed event order, revision/edit-event/edit-outbox/receipt counts and global table deltas recorded.'],
  ['Revoke-first: edit 404 identical to an unknown ID, no new revision, edit event, edit outbox row or B-attributed event; epoch +1.',
   'Write-first: edit commits revision 2 with B-attributed event and outbox row; the queued revoke with the pre-edit revision is refused 412; the current revoke succeeds and B\'s next edit is 404; history keeps revision 2.']),
 'P05-T031': ('original P05-T031 response authorisation has a defined revoke ordering', [
   SHARED, 'B granted read+edit on an A area whose attributes carry a private canary; the same row-lock barrier controls the order of the current-access check (access.Store.authorize) against revoke; bytes are buffered until commit.', TOOLING],
  ['Linearisation point declared as access.Store.authorize inside the read (FOR SHARE) or replay (FOR UPDATE) transaction, recorded in observations with epochs.',
   'Four forced orders: read revoke-first, read response-first, idempotent replay revoke-first, replay response-first; then a new read and replay after revoke.'],
  ['Revoke-first read and replay are non-disclosing 404s (read identical to an unknown ID) with no canary and no new mutation.',
   'Response-first read returns the canary under its captured epoch and replay returns the same committed revision/etag; every new read and replay after revoke is 404.',
   'Observations record the authorisation point, waiter order and epoch before/after each order.']),
 'P05-T024': ('original P05-T024 inactive account loses protected access without public outage', [
   SHARED, 'Editor C (approved) shows its private area on the rendered map; an operator sets users.is_active=false in the Java Identity database while C\'s Maps and Java sessions stay live (asserted authenticated immediately before); public tiles and the public map are healthy.', TOOLING],
  ['Protected read, write, overlay and create through Caddy/Gateway/edge, plus anonymous public map and tile reads.'],
  ['All four protected calls return 401 with no persisted change; the session reports unauthenticated; the rendered private layer and its pixels clear within the 9 s adopted client bound; the public map renders for anonymous and disabled users and the public tile bytes are unchanged; another editor is unaffected.']),
 'P05-T029': ('original P05-T029 and P08-T036 session expiry clears private UI and keeps the draft only for its editor', [
   SHARED, 'Editor D shows a private area layer, private search matches and an unsaved permitted draft; the Java/Go session then expires for real at the Go relay idle bound (no polling extends it).', TOOLING],
  ['After expiry the client\'s session refresh runs; the same editor re-authenticates through the rendered sign-in in a new tab.'],
  ['Private layer, pixels and search matches clear within 8 s of expiry; the expiry message explains same-account recovery in this tab; URL, localStorage, sessionStorage, IndexedDB, Cache Storage and cookies hold no draft content, and draft bytes only reach private area endpoints.']),
 'P08-T036': ('original P05-T029 and P08-T036 session expiry clears private UI and keeps the draft only for its editor', [
   P08_SHARED, 'Editor D enters an unsaved draft in two independent sessions, then both sessions expire at the real idle bound.', TOOLING],
  ['Save after expiry; re-authenticate as D in a new tab of session X and resume; re-authenticate as editor B in a new tab of session Y.'],
  ['Expired save is refused before any request and creates nothing; D resumes and saves the exact draft as its owner; B\'s tab discards the draft (message shown, save reports no draft), B owns nothing new and no draft request leaves Y; no draft content in URLs or browser storage.']),
 'P08-T026': ('original P08-T026 archive removes current discovery without deleting history', [
   P08_SHARED, 'Active hole/island area with revisions 1 and 2 and a granted reader (viewer).', TOOLING],
  ['Stale If-Match archive refused 412, then archive under the current If-Match; query list, overlay, at-point (inside, hole, island) and history for owner, granted reader and ungranted B.'],
  ['Archive gives revision 3 archived; list, overlay and at-point stop exposing it for owner and reader; owner and reader history keep revisions 1-3 with oracle-consistent summaries; current record readable as archived; B history 404 identical to an unknown ID; three revisions retained.']),
 'P08-T032': ('original P08-T032 edit read-your-write refreshes only permitted live overlays', [
   P08_SHARED, 'A-private hole/island area shown on A\'s rendered map; B ungranted (404 and absent from overlay before the edit); basemap archive identity and a public tile checksum recorded.', TOOLING],
  ['A loads, edits a vertex and saves in the rendered area studio; then the immediate detail/overlay for A and B are read.'],
  ['The save\'s own overlay refresh and A\'s API read show revision 2 with the edited coordinate, and the rendered list shows revision 2 without a TTL wait; B stays 404 (identical to unknown) and absent from overlay and at-point; basemap archive and public tile bytes unchanged.']),
 'P08-T033': ('original P08-T033 revocation during a pending overlay response cannot resurrect the area', [
   P08_SHARED, 'B granted read sees the area on the rendered map (positive control); in a fresh page B\'s first actual authorised overlay response is held while A revokes B\'s grant (epoch +1) and B\'s client refreshes authority.', TOOLING],
  ['Deliver the held response after the revoke and the authority refresh.'],
  ['The client never draws the area (DOM observer and pixels) and clears private content within the refresh bound; the next server overlay and item reads deny B.']),
 'P05-T030': ('original P05-T030 direct service access cannot bypass the trusted edge', [
   SHARED, 'An untrusted client container on the ingress network, outside the Caddy path, plus host port inspection.', TOOLING],
  ['Probe the Go edge, Java Gateway (forged identity headers), maps-public, Martin catalogue, domain/engine/data services and Gateway actuator directly, and catalogue/function/operator/SQL-parameter paths through the ingress.'],
  ['Edge refuses without the Gateway client certificate; Gateway forged requests 401 and the worker job does not run; no actuator or catalogue data; Martin, spatial, routing, Identity and databases have no ingress address; ingress operator paths 404 and nothing leaks the private canary; no host-published ports.']),
}

def main():
    ledger = json.loads((ROOT/LEDGER).read_text())
    tracker = json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
    baseline_path = HERE/'BASELINE-LEDGER.json'
    if not baseline_path.exists():
        shutil.copyfile(ROOT/LEDGER, baseline_path)
    baseline = json.loads(baseline_path.read_text())
    rows = {r['scenario_id']: r for r in ledger['rows']}
    previous = ROOT/'execution/maps-priority/p05-xc-nine/CURRENT-BATCH.json'
    if not previous.exists():
        shutil.copyfile(ROOT/'execution/CURRENT-BATCH.json', previous)
    targets = []
    for sid, (name, pre, steps, expected) in T.items():
        row = rows[sid]; o = row['original_procedure']
        assert [len(o['preconditions']), len(o['steps']), len(o['expected'])] == [len(pre), len(steps), len(expected)], sid
        mapping = {}
        for kind, texts in [('preconditions', pre), ('steps', steps), ('expected', expected)]:
            for i, text in enumerate(texts):
                mapping[f'{kind}:{i}'] = {'remaining_checks': [text, test(name)]}
        targets.append({'scenario_id': sid, 'owner': row['owner'], 'original_procedure': o,
            'original_procedure_sha256': hashlib.sha256(json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest(),
            'dependencies': row['dependencies'], 'implementation_scope': [test(name)],
            'acceptance_mapping': mapping,
            'remaining_work': ['Verify the original procedure on the owned Java/Go stack with the shared actors and record its receipt.'],
            'existing_evidence': {'existing_test_keys': row['existing_test_keys'], 'inherited_gap': row['inherited_gap'], 'transitive_external_gates': row['transitive_external_gates']}})
    plan = {'schema_version': 1, 'batch_id': 'maps-p05-p08-nine', 'status': 'unfinished', 'ledger_path': LEDGER,
            'tracker_path': 'docs/implementation-plan/PLAN-TRACKER.json',
            'baseline_ledger': {'path': str(baseline_path.relative_to(ROOT)), 'sha256': hashlib.sha256(baseline_path.read_bytes()).hexdigest()},
            'baseline_counts': {k: baseline[k] for k in ['current_passed', 'new_passed', 'remaining']},
            'baseline_main': '64e3c611543c4098226c9ab1bf979cb1a816e785',
            'previous_batch': {'plan': 'execution/maps-priority/p05-xc-nine/CURRENT-BATCH.json', 'checkpoint': 'execution/maps-priority/p05-xc-nine/CHECKPOINT.json'},
            'verification': {'heavy_concurrency': 1, 'shared_gates': 'once_after_related_changes'},
            'review': 'execution/maps-priority/p05-p08-nine/PREFLIGHT.md', 'targets': targets}
    (ROOT/'execution/CURRENT-BATCH.json').write_text(json.dumps(plan, indent=2, ensure_ascii=False)+'\n')

if __name__ == '__main__':
    main()
