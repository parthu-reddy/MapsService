#!/usr/bin/env python3
"""Prove each compressed-body refusal guard is protected by a test.

Each mutation reintroduces one defect (a guard removed, or the old leniency for
identity/empty encodings), runs the named tests and requires them to fail.
Then it restores the exact original bytes and requires the same tests to pass.
It writes mutate-report.json. Exit 1 if any mutation survives or the
restore does not pass.
"""
import hashlib, json, os, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
GO = '/Users/parthureddy/Documents/MapsService.nosync/.tools/go/go1.27.3-darwin-arm64/go/bin'
MUTATIONS = [
    ('boundbody-guard', 'internal/platform/httpapi/controls.go',
     '\tif HasContentEncoding(r) {\n\t\treturn fail(415, "UNSUPPORTED_MEDIA_TYPE")', '\tif false {\n\t\treturn fail(415, "UNSUPPORTED_MEDIA_TYPE")',
     ['./internal/platform/httpapi/', './internal/relations/'], 'TestControlsStreamingBodyBoundaries|TestEncodedRelationRequestsAreRefusedUnread'),
    ('identity-leniency', 'internal/platform/httpapi/controls.go',
     'return len(r.Header.Values("Content-Encoding")) != 0', 'e := r.Header.Get("Content-Encoding")\n\treturn e != "" && e != "identity"',
     ['./internal/platform/httpapi/', './internal/relations/', './internal/areas/'], 'TestControlsStreamingBodyBoundaries|TestEncodedRelationRequestsAreRefusedUnread|TestEditorHTTPBudgetsEncodingRefusalAndReadOnlyRoutes|TestAreaAbuseBeforeNativeWorkOverHTTP'),
    ('editor-guard', 'internal/areas/editor.go',
     'media != "application/json" || httpapi.HasContentEncoding(r) {', 'media != "application/json" {',
     ['./internal/areas/'], 'TestEditorHTTPBudgetsEncodingRefusalAndReadOnlyRoutes|TestAreaAbuseBeforeNativeWorkOverHTTP'),
    ('admission-guard', 'internal/areas/admission.go',
     '\tif httpapi.HasContentEncoding(r) {', '\tif false {',
     ['./internal/identity/'], 'TestJavaGuardAreaAdmissionIsHeaderOnlyBeforeAuthority'),
]


def run(packages, pattern):
    env = dict(os.environ, PATH=GO + os.pathsep + os.environ['PATH'])
    started = time.monotonic()
    proc = subprocess.run(['go', 'test', '-count=1', '-run', pattern, *packages], cwd=ROOT, env=env, capture_output=True, text=True, timeout=600)
    failed = [l.strip() for l in proc.stdout.splitlines() if l.strip().startswith('--- FAIL')][:60]
    return proc.returncode, round(time.monotonic() - started, 2), failed


def main():
    results, ok = [], True
    for name, path, old, new, packages, pattern in MUTATIONS:
        target = ROOT / path
        original = target.read_bytes()
        text = original.decode()
        if text.count(old) != 1:
            results.append({'mutation': name, 'error': 'anchor not found exactly once'}); ok = False; continue
        try:
            target.write_text(text.replace(old, new))
            code, elapsed, failed = run(packages, pattern)
        finally:
            target.write_bytes(original)
        assert hashlib.sha256(target.read_bytes()).digest() == hashlib.sha256(original).digest()
        restored, restored_elapsed, _ = run(packages, pattern)
        killed = code != 0 and bool(failed)
        ok &= killed and restored == 0
        results.append({'mutation': name, 'file': path, 'tests': pattern, 'mutant_exit': code, 'mutant_failures': failed,
                        'mutant_seconds': elapsed, 'killed': killed, 'restored_exit': restored, 'restored_seconds': restored_elapsed})
        print(name, 'killed' if killed else 'SURVIVED', 'restored' if restored == 0 else 'RESTORE-FAILED', flush=True)
    report = {'all_killed_and_restored': ok, 'results': results}
    (Path(__file__).parent / 'mutate-report.json').write_text(json.dumps(report, indent=2) + '\n')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
