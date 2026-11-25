#!/usr/bin/env python3
"""Reintroduce each residual-401 defect, run the tests that must catch it, restore.

Every mutation must make its tests fail; each file is restored byte-identical
(SHA-256 checked) whether or not the run fails. Output: one JSON line per mutation.
"""
import hashlib, json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
GOROOT = '/Users/parthureddy/Documents/MapsService.nosync/.tools/go/go1.27.3-darwin-arm64/go'
ENV = dict(os.environ, GOROOT=GOROOT, PATH=GOROOT + '/bin:' + os.environ['PATH'])

MUTATIONS = [
    ('M1-domain-raw-expiry', 'internal/areas/saved_http.go',
     '''		principal, err := access.Current(r.Context(), principal)
		if err != nil {
			fail(err)
			return
		}
		issuer, subject, _, _ := principal.Authority()
		if issuer == "" || subject == "" {''',
     '''		issuer, subject, _, expires := principal.Authority()
		if issuer == "" || subject == "" || !time.Now().Before(expires) {''',
     ['./internal/access/', '-run', 'TestDecisionExpiryIsCheckedOnlyThroughCurrent']),
    ('M2-commit-raw-expiry', 'internal/access/access.go',
     '''	if _, err := current(ctx, a); err != nil {
		return err
	}
	if tx.Commit(ctx) != nil {''',
     '''	if a.subject != "" && !time.Now().Before(a.expires) {
		return ErrUnauthenticated
	}
	if tx.Commit(ctx) != nil {''',
     ['./internal/access/', '-run', 'TestDecisionExpiryIsCheckedOnlyThroughCurrent']),
    ('M3-outage-as-signin', 'internal/identity/principal.go',
     '''	javaDiagnostic(ctx, "renew", stage, javaCause(err), started)
	if err != nil {
		return nil, err
	}''',
     '''	javaDiagnostic(ctx, "renew", stage, javaCause(err), started)
	if err != nil {
		return nil, access.ErrUnauthenticated
	}''',
     ['./internal/identity/', '-run', 'TestJavaDecisionRenewsThroughAccessCurrent|TestJavaGuardComposesSavedAreaTransportWithoutHeaderAuthority']),
    ('M4-no-renewal', 'internal/access/access.go',
     '''	renewer, ok := p.(Renewer)
	if !ok {''',
     '''	renewer, ok := p.(Renewer)
	if ok = false; !ok {''',
     ['./internal/access/', './internal/identity/', '-run', 'TestCurrentRenewsOnlyAnExpiredDecisionForTheSameActor|TestJavaDecisionRenewsThroughAccessCurrent|TestJavaGuardComposesSavedAreaTransportWithoutHeaderAuthority']),
    ('M5-begin-renews-before-lock-wait', 'internal/access/access.go',
     '''	// The actor row lock can wait past the decision, and allowed runs next.
	if a, err = current(ctx, a); err != nil {
		rollback(tx)
		return nil, a, err
	}
''', '',
     ['./internal/access/', '-run', 'TestAllowedRunsOnARenewedActor']),
]

failed = False
for name, rel, old, new, args in MUTATIONS:
    path = ROOT / rel
    original = path.read_bytes()
    digest = hashlib.sha256(original).hexdigest()
    text = original.decode()
    assert text.count(old) == 1, (name, 'anchor not unique')
    try:
        path.write_text(text.replace(old, new))
        run = subprocess.run(['go', 'test', '-count=1', *args], cwd=ROOT, env=ENV, capture_output=True, text=True, timeout=600)
        out = run.stdout + run.stderr
        fails = [l for l in out.splitlines() if l.startswith('--- FAIL') or '_test.go:' in l]
    finally:
        path.write_bytes(original)
    restored = hashlib.sha256(path.read_bytes()).hexdigest() == digest
    red = run.returncode != 0
    failed |= not red or not restored
    print(json.dumps({'mutation': name, 'file': rel, 'exit': run.returncode, 'red': red, 'restored_sha256': digest, 'restored': restored, 'failures': fails[:8]}))
sys.exit(1 if failed else 0)
