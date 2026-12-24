#!/usr/bin/env python3
"""The administrator's approval when the security history is lost (P15-T031 step 5, DECISIONS R4).

Without the security journal nobody can know which revokes and withdrawals a restored database is missing, so the private
features stay closed. Only the user may reopen them, with a list signed by their own SSH key:

  python3 scripts/recovery/reapprove.py plan RUN              # read what the restored database would open to other people
  # edit "decision" in the plan: "close" (the default for everything) or "keep"
  python3 scripts/recovery/reapprove.py sign PLAN --key KEY   # KEY: the user's private key; ssh-keygen asks for its passphrase
  python3 scripts/recovery/staging_restore.py edge approved variant-b RUN --approval FILE

`plan` needs the edge stopped or fenced, after one fenced start that began the journal. The plan holds names and account numbers, so it is a private file under .tools.
It lists every approved account too: signing confirms their roles. An account that should not have its role is corrected by
the operator first, then the plan is made again. `sign` checks its own signature against the approver's public key in
config/operator/recovery-approver.pub, which the user provides; this tool never makes, copies or stores a private key.

The edge does the deciding (internal/securityrecovery/reapprove.go): it accepts the list only with that signature, for
LIFE after signing, only when it covers every open grant, publication and account of that exact database, and only until
history is lost again: it names the journal it was made for.
"""
import argparse
import base64
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'scripts/recovery'), str(ROOT/'scripts/deploy')]
import staging_restore  # noqa: E402

APPROVER = ROOT/'config/operator/recovery-approver.pub'
PLANS = ROOT/'.tools/recovery-approval'
NAMESPACE = 'maps-recovery-approval'
LIFE = timedelta(hours=4)  # the recovery time objective; the edge refuses more than a day
SCOPES = ('areas', 'roads', 'controls', 'jobs')
FIELDS = ('schema', 'id', 'kind', 'revision', 'grantee', 'permissions', 'by', 'decision')

NAMES = {
    'spatial': """COALESCE((SELECT v.document->>'name' FROM spatial.area_records o JOIN spatial.area_revisions v ON (v.area_id,v.revision)=(o.id,o.current_revision) WHERE o.id=a.id),
      (SELECT v.document->'attributes'->>'title' FROM spatial.metadata_objects o JOIN spatial.metadata_record_revisions v ON (v.object_id,v.revision)=(o.id,o.current_revision) WHERE o.id=a.id))""",
    'routing': """COALESCE((SELECT v.name FROM routing.saved_routes o JOIN routing.saved_route_revisions v ON (v.route_id,v.revision)=(o.id,o.current_revision) WHERE o.id=a.id),
      (SELECT convert_from(v.canonical_document,'UTF8')::jsonb->'attributes'->>'title' FROM routing.metadata_records o JOIN routing.metadata_revisions v ON (v.record_id,v.revision)=(o.id,o.current_revision) WHERE o.id=a.id))""",
}
# A publisher closes an area note only while they can read its area (internal/metadata validateArea).
READS_SUBJECT = """ AND EXISTS(SELECT FROM spatial.metadata_objects o JOIN spatial.metadata_record_revisions v ON (v.object_id,v.revision)=(o.id,o.current_revision)
        JOIN spatial.area_records r ON r.id=v.subject_id AND r.lifecycle='active' JOIN spatial.resource_authorities t ON t.id=r.id
        WHERE o.id=a.id AND (t.publication='published' OR (t.owner_issuer,t.owner_subject)=(p.issuer,p.subject)
          OR EXISTS(SELECT FROM spatial.resource_grants g WHERE g.resource_id=t.id AND (g.issuer,g.subject)=(p.issuer,p.subject) AND 'read'=ANY(g.permissions))))"""


def ledger_sql(schema):
    """One ledger as JSON. "by" is the account whose current authority the edge uses to close the item, by the rules of
    internal/access allowed(); null when nobody has it. Only notes have a withdrawal the deployed edge can apply."""
    return f"""json_build_object(
  'ledger',(SELECT json_build_object('events',count(*),'sha256',encode(sha256(convert_to(COALESCE(string_agg(id::text,',' ORDER BY recorded_at,id),''),'UTF8')),'hex')) FROM {schema}.permission_events),
  'accounts',(SELECT COALESCE(json_agg(json_build_object('schema','{schema}','issuer',issuer,'subject',subject,'role',role) ORDER BY issuer,subject),'[]') FROM {schema}.actor_authorities WHERE approved AND active),
  'items',(SELECT COALESCE(json_agg(i.item ORDER BY i.id,i.grantee),'[]') FROM (
    SELECT a.id,'' AS grantee,json_build_object('schema','{schema}','id',a.id,'kind',a.kind,'revision',a.revision,'name',{NAMES[schema]},
      'by',(SELECT json_build_object('issuer',p.issuer,'subject',p.subject) FROM {schema}.actor_authorities p
        WHERE a.kind='metadata' AND p.active AND p.approved AND p.role='publisher' AND ((p.issuer,p.subject)=(a.owner_issuer,a.owner_subject)
          OR EXISTS(SELECT FROM {schema}.resource_grants g WHERE g.resource_id=a.id AND (g.issuer,g.subject)=(p.issuer,p.subject) AND g.permissions @> ARRAY['read','publish'])){READS_SUBJECT if schema == 'spatial' else ''}
        ORDER BY (p.issuer,p.subject)=(a.owner_issuer,a.owner_subject) DESC,p.issuer,p.subject LIMIT 1)) AS item
      FROM {schema}.resource_authorities a WHERE a.publication='published' OR a.visibility='public'
    UNION ALL
    SELECT a.id,g.issuer||' '||g.subject,json_build_object('schema','{schema}','id',a.id,'kind',a.kind,'revision',a.revision,'name',{NAMES[schema]},
      'grantee',json_build_object('issuer',g.issuer,'subject',g.subject),'permissions',g.permissions,
      'by',(SELECT json_build_object('issuer',p.issuer,'subject',p.subject) FROM {schema}.actor_authorities p
        WHERE (p.issuer,p.subject)=(a.owner_issuer,a.owner_subject) AND p.active AND p.approved AND p.role IN ('editor','publisher')))
      FROM {schema}.resource_grants g JOIN {schema}.resource_authorities a ON a.id=g.resource_id) i))"""


PLAN_SQL = f"SELECT json_build_object('spatial',{ledger_sql('spatial')},'routing',{ledger_sql('routing')});"

PLAN_SCRIPT = r"""set -uo pipefail
C="__COMPOSE__"
fail() { echo "failed:$1"; exit 0; }
# An edge that serves normally would change what is being reviewed.
for e in $($C ps -q --status running edge); do
  docker inspect --format '{{range .Config.Env}}{{println .}}{{end}}' "$e" | grep -x MAPS_RECOVERY_MODE=fenced >/dev/null || fail edge_not_fenced
done
# The journal of the lost history is the one the fenced edge has begun. The approval holds for this one only.
register=$(docker run --rm --network none --user 0:0 --entrypoint sh -v __VOLUME__:/j:ro "$(docker inspect --format '{{.Config.Image}}' $($C ps -q database))" \
  -c 'cat /j/register.jsonl' 2>/dev/null | base64 | tr -d '\n') || fail journal_missing
files=$(docker run --rm --network none --user 0:0 --entrypoint sh -v __VOLUME__:/j:ro "$(docker inspect --format '{{.Config.Image}}' $($C ps -q database))" -c 'ls /j' | base64 | tr -d '\n') || fail journal_missing
plan=$($C exec -T database psql -X -q -At -v ON_ERROR_STOP=1 -U maps_bootstrap -d maps 2>/dev/null <<'SQL' | base64 | tr -d '\n'
__PLAN_SQL__
SQL
) || fail query
echo "plan=$plan"
echo "register=$register"
echo "files=$files"
"""


class Refused(Exception):
    pass


def read_journal(register, files):
    """Which journal the approval is for, and which of its files are missing. The edge checks both, with the journal's key."""
    rows = [json.loads(line) for line in register.splitlines()]
    members = set()
    for row in rows:
        members = set(row.get('members', ())) | (set() if row['kind'] == 'gap' else members)
    return dict(register=rows[0]['mac'], missing=sorted(members - {name.removesuffix('.jsonl') for name in files.split()}))


def read_plan(text):
    """The plan from the script's output: the journal, the two ledgers, every account, and every item set to close."""
    values, failed, _ = staging_restore.lines(text)
    if failed or not all(values.get(k) for k in ('plan', 'register', 'files')):
        raise Refused('the ledgers and the journal were not read: ' + (','.join(failed) or 'no answer'))
    read, register, files = json.loads(base64.b64decode(values['plan'])), *(base64.b64decode(values[k]).decode() for k in ('register', 'files'))
    plan = dict(journal=read_journal(register, files), ledgers={s: v['ledger'] for s, v in read.items()}, accounts=[a for v in read.values() for a in v['accounts']], items=[])
    for ledger in read.values():
        for item in ledger['items']:
            plan['items'].append(dict(decision='close', name=item.pop('name'), closable=item['by'] is not None, **item))
    return plan


def statement(plan, now):
    """The exact text that is signed. Names stay out of it: the server knows them, and the edge refuses unknown fields."""
    items = []
    for item in plan['items']:
        what = f"{item['kind']} {item['id']}"
        if item['decision'] not in ('keep', 'close'):
            raise Refused(f'{what}: "decision" must be "keep" or "close"')
        if item['decision'] == 'close' and item['by'] is None:
            raise Refused(f'{what} cannot be closed: no current account may do it. Correct its owner\'s account and plan again, or keep it')
        out = {k: item[k] for k in FIELDS if item.get(k) is not None}
        items.append(dict(out, by=item['by'] or {'issuer': '', 'subject': ''}))
    stamp = lambda t: t.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')  # noqa: E731
    return json.dumps(dict(schema_version=1, created_at=stamp(now), expires_at=stamp(now+LIFE), scopes=SCOPES, journal=plan['journal'], ledgers=plan['ledgers'],
                           accounts=plan['accounts'], items=items), separators=(',', ':'), ensure_ascii=False)


def public_key(path):
    """The approver's key without its comment, as the edge gets it."""
    if not path.is_file():
        raise Refused(f'{path.name} is missing: the user provides the public half of their approval key')
    found = re.fullmatch(r'(ssh-ed25519 [A-Za-z0-9+/]+=*)( .*)?', path.read_text().strip())
    if not found:
        raise Refused(f'{path.name} is not one ssh-ed25519 public key')
    return found.group(1)


def sign(text, key, approver):
    """The file for the edge. A signature by any other key is refused here, before the server sees it."""
    signed = subprocess.run(['ssh-keygen', '-q', '-Y', 'sign', '-f', str(key), '-n', NAMESPACE], input=text.encode(), stdout=subprocess.PIPE)
    if signed.returncode:
        raise Refused('ssh-keygen did not sign')
    with tempfile.TemporaryDirectory() as folder:
        allowed, signature = Path(folder, 'allowed'), Path(folder, 'signature')
        allowed.write_text(f'approver {approver}\n')
        signature.write_bytes(signed.stdout)
        checked = subprocess.run(['ssh-keygen', '-Y', 'verify', '-f', str(allowed), '-I', 'approver', '-n', NAMESPACE, '-s', str(signature)],
                                 input=text.encode(), capture_output=True)
    if checked.returncode:
        raise Refused('this key is not the approver\'s key')
    return json.dumps(dict(statement=text, signature=signed.stdout.decode()))+'\n'


def summary(approval):
    """What may go into a receipt: the approval's own checksum, as the edge logs it, and counts."""
    text = json.loads(approval)['statement']
    decisions = [i['decision'] for i in json.loads(text)['items']]
    return dict(approval_sha256=hashlib.sha256(text.encode()).hexdigest(), kept=decisions.count('keep'), closed=decisions.count('close'))


def private(path, text):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    path.touch(mode=0o600)
    path.chmod(0o600)
    path.write_text(text)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='action', required=True)
    p = sub.add_parser('plan')
    p.add_argument('run')
    s = sub.add_parser('sign')
    s.add_argument('plan', type=Path)
    s.add_argument('--key', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == 'plan':
            if not re.fullmatch(r'[0-9]{8}T[0-9]{6}Z', args.run):
                parser.error('RUN is a UTC stamp YYYYMMDDTHHMMSSZ')
            path = PLANS/args.run/'plan.json'
            if path.exists():
                raise Refused(f'{path.relative_to(ROOT)} exists and may hold decisions; use a new RUN or remove it')
            import remote
            import stack
            script = staging_restore.render(PLAN_SCRIPT, compose=stack.COMPOSE, volume=f'{stack.PROJECT}_security_journal', plan_sql=PLAN_SQL)
            text = remote.run(remote.load_target(), script, 'recovery_reapproval', 'plan', root=True, timeout=300, retain_stderr=False)
            plan = read_plan(text)
            private(path, json.dumps(plan, indent=1, ensure_ascii=False)+'\n')
            if plan['journal']['missing']:
                print(f"journal files missing: {', '.join(plan['journal']['missing'])}")
            print(f"{len(plan['items'])} open grants and publications, all set to close, and {len(plan['accounts'])} approved accounts: {path.relative_to(ROOT)}")
            return 0
        plan = json.loads(args.plan.read_text())
        text = statement(plan, datetime.now(timezone.utc))
        for decision in ('keep', 'close'):
            print(f'{decision}:')
            for i in (i for i in plan['items'] if i['decision'] == decision):
                who = f"{i['grantee']['subject']} ({', '.join(i['permissions'])})" if i.get('grantee') else 'everybody (published)'
                print(f"  {i['kind']} {i['name'] or i['id']}: {who}")
        print('accounts confirmed with their roles:')
        for a in plan['accounts']:
            print(f"  {a['schema']} {a['role']} {a['subject']}")
        approval = sign(text, args.key, public_key(APPROVER))
        path = args.plan.with_name('approval.json')
        private(path, approval)
        print(json.dumps(dict(summary(approval), file=str(path))))
        return 0
    except Refused as refusal:
        print(f'refused: {refusal}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
