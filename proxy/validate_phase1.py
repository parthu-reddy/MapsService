#!/usr/bin/env python3
"""Phase 1 validation of the proxy admission module (front-door-admission/Phase1_ProxyAdmissionModule/validation.md).

    python3 proxy/validate_phase1.py --mutations <mutate.py out>/mutations.json [--image TAG]

One JSON line per check; exits 1 on the first failure. Parses tool output (go list -json, go test -json, the mutation
report) instead of grepping it."""
import argparse, json, os, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROXY = ROOT/'proxy'
CADDY = 'v2.11.8-0.20261106223313-31f9f0cb9949'
TESTS = {'TestBeyondTheQueueIsRefusedAtOnceAndByName', 'TestAQueuedRequestIsAdmittedWhenASlotFrees',
         'TestAQueuedRequestIsRefusedAfterItsWait', 'TestAClientThatLeavesIsNotARefusal',
         'TestSlotsReturnAfterTheAnswerEvenOnError', 'TestClassesAreIndependent', 'TestOneSummaryPerWindowWithRefusals',
         'TestCaddyfile', 'TestProvisionMakesTheConfiguredSlots',
         'TestATileTimeRecordPerWindowWithTraffic', 'TestATileTimeCountsTheQueueWaitAndNoRefusal'}
GO = shutil.which('go') or str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go')
ENV = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off', GOFLAGS='-mod=readonly')


def check(name, ok, **detail):
    print(json.dumps({'operation': 'proxy_phase1_validation', 'check': name, 'passed': bool(ok), **detail}), flush=True)
    if not ok:
        sys.exit(1)


def run(*argv, cwd=PROXY):
    return subprocess.run(argv, cwd=cwd, env=ENV, capture_output=True, text=True, timeout=600)


def modules():
    out = run(GO, 'list', '-m', '-json', 'all')
    dec, text, found = json.JSONDecoder(), out.stdout, {}
    i = 0
    while i < len(text):
        while i < len(text) and text[i].isspace():
            i += 1
        if i >= len(text):
            break
        obj, i = dec.raw_decode(text, i)
        found[obj['Path']] = obj.get('Version')
    return out.returncode, found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mutations', required=True)
    ap.add_argument('--image')
    args = ap.parse_args()
    code, mods = modules()
    check('module_graph', code == 0 and mods.get('github.com/caddyserver/caddy/v2') == CADDY
          and mods.get('golang.org/x/crypto') == 'v0.60.0' and mods.get('golang.org/x/net') == 'v0.64.0'
          and 'github.com/go-jose/go-jose/v3' not in mods,
          caddy=mods.get('github.com/caddyserver/caddy/v2'), crypto=mods.get('golang.org/x/crypto'), net=mods.get('golang.org/x/net'))
    out = run(GO, 'test', '-json', '-race', '-count=1', '-timeout', '120s', './...')
    events = [json.loads(l) for l in out.stdout.splitlines() if l.startswith('{')]
    top = {e['Test']: e['Action'] for e in events if e.get('Test') and '/' not in e['Test'] and e.get('Action') in ('pass', 'fail', 'skip')}
    check('unit_tests', out.returncode == 0 and top == {t: 'pass' for t in TESTS}, passed_tests=sorted(t for t, a in top.items() if a == 'pass'),
          missing=sorted(TESTS - set(top)), not_passed=sorted(t for t, a in top.items() if a != 'pass'))
    report = json.loads(Path(args.mutations).read_text())
    outcomes = {r['mutation']: r['outcome'] for r in report['results']}
    spec = json.loads((PROXY/'admission/admission_mutations.json').read_text())
    check('mutations', len(spec) >= 9 and set(outcomes) == {m['name'] for m in spec} and set(outcomes.values()) == {'killed'},
          total=len(outcomes), not_killed=sorted(n for n, o in outcomes.items() if o != 'killed'))
    fmt, vet = run(str(Path(GO).with_name('gofmt')), '-l', '.'), run(GO, 'vet', './...')
    check('static', fmt.returncode == 0 and not fmt.stdout.strip() and vet.returncode == 0 and not vet.stdout.strip(), gofmt=fmt.stdout.split())
    if args.image:
        listed = subprocess.run(['docker', 'run', '--rm', '--entrypoint', 'caddy', args.image, 'list-modules'], capture_output=True, text=True, timeout=120)
        check('image_module', listed.returncode == 0 and 'http.handlers.maps_admission' in listed.stdout.split())


if __name__ == '__main__':
    main()
