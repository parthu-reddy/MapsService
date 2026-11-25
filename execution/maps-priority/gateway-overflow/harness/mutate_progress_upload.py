#!/usr/bin/env python3
"""Reintroduce each fixed-limit defect on the edge and in ApiGateway, run the tests that must catch it, restore.

Every mutation must make its tests fail; each file is restored byte-identical (SHA-256 checked). One JSON line each.
"""
import hashlib, json, os, subprocess, sys
from pathlib import Path

MAPS = Path(__file__).resolve().parents[4]
GATEWAY = MAPS.parent/'ApiGateway-body-overflow'
GOROOT = '/Users/parthureddy/Documents/MapsService.nosync/.tools/go/go1.27.3-darwin-arm64/go'
ENV = dict(os.environ, GOROOT=GOROOT, PATH=GOROOT + '/bin:' + os.environ['PATH'], JAVA_HOME='/opt/homebrew/opt/openjdk@21')
GO = lambda run: (MAPS, ['go', 'test', '-count=1', '-run', run, './internal/identity/'])
MVN = lambda tests: (GATEWAY, ['mvn', '-o', '-q', 'test', '-Dtest=' + tests])

MUTATIONS = [
    ('E1-upload-keeps-identity-slot', MAPS/'internal/identity/java_upload.go',
     '\t\tb.slot.release()\n', '', GO('TestJavaUploadIsBoundedByProgressNotByATotal')),
    ('E2-processing-from-request-start', MAPS/'internal/identity/java_relay.go',
     '\t\t\tfirst = uploadBackstop + javaOperationLimit\n', '', GO('TestJavaUploadIsBoundedByProgressNotByATotal')),
    ('E3-no-upload-floor', MAPS/'internal/identity/java_upload.go',
     'elapsed > uploadIdle && b.bytes <', 'false && b.bytes <', GO('TestJavaUploadIsBoundedByProgressNotByATotal')),
    # The previous rule exactly: a fifth renewal of one decision is refused.
    ('E4-renewal-count-cap', MAPS/'internal/identity/principal.go',
     [('\tchecked            time.Time\n}', '\tchecked            time.Time\n\tcount              int\n}'),
      ('\tr.checked = a.now()\n\tstarted, stage :=', '\tif r.count >= 4 {\n\t\treturn nil, access.ErrUnavailable\n\t}\n\tr.count++\n\tr.checked = a.now()\n\tstarted, stage :=')],
     None, GO('TestJavaRenewalIsSpacedNotCapped')),
    ('E5-domain-writes-after-refusal', MAPS/'internal/identity/java_relay.go',
     '\tif w.claimed {\n\t\treturn len(data), nil\n\t}\n', '', GO('TestJavaUploadIsBoundedByProgressNotByATotal')),
    # An edge refusal must be distinguishable from the domain/request summary of the same status.
    ('E6-no-upload-event', MAPS/'internal/identity/java_upload.go',
     '\tjavaDiagnostic(b.ctx, "upload", stage, cause, b.started)\n', '', GO('TestJavaUploadIsBoundedByProgressNotByATotal')),
    # Found by the first race run: the timer was stored after AfterFunc could already fire.
    ('E7-deadline-timer-unlocked', MAPS/'internal/platform/httpapi/deadline.go',
     [('\t\td.mu.Lock()\n\t\td.at = time.Now().Add(first)\n\t\td.timer = time.AfterFunc', '\t\td.at = time.Now().Add(first)\n\t\td.timer = time.AfterFunc'),
      ('context.DeadlineExceeded) })\n\t\td.mu.Unlock()\n', 'context.DeadlineExceeded) })\n')],
     None, (MAPS, ['go', 'test', '-race', '-count=20', '-run', 'TestMovingDeadlineStartsOnce', './internal/platform/httpapi/'])),
    # Found by the real-chain probe: the area handler's own 3 s timeout counted the upload (504 AREA_TIMEOUT).
    ('E8-domain-fixed-timeout', MAPS/'internal/areas/saved_http.go',
     '\t\tr, cancel := httpapi.ProcessingBudget(r, 3*time.Second)\n\t\tdefer cancel()\n',
     '\t\tctx, cancel := context.WithTimeout(r.Context(), 3*time.Second)\n\t\tdefer cancel()\n\t\tr = r.WithContext(ctx)\n',
     (MAPS, ['go', 'test', '-count=1', '-run', 'TestNoHandlerTimesItsUploadWithAFixedTimeout', './internal/platform/httpapi/'])),
    ('E9-budget-from-request-start', MAPS/'internal/platform/httpapi/deadline.go',
     '\td, cancel := NewMovingDeadline(r.Context(), 0)\n', '\td, cancel := NewMovingDeadline(r.Context(), budget)\n',
     (MAPS, ['go', 'test', '-count=1', '-run', 'TestProcessingBudgetRunsFromTheEndOfTheBody', './internal/platform/httpapi/'])),
    # Found by the full race run: a dropped connection answered 400, not 499.
    ('E10-parent-cancel-async', MAPS/'internal/platform/httpapi/deadline.go',
     '\t\tif err := d.Context.Err(); err != nil {\n\t\t\td.endLocked(err)\n\t\t}\n', '',
     (MAPS, ['go', 'test', '-count=1', '-run', 'TestMovingDeadlineStartsOnce|TestAreaBodyReadFailuresAreNotLabelledAsTheWrite', './internal/platform/httpapi/', './internal/areas/'])),
    # Also found by the full race run: the parent's deadline was hidden.
    ('E11-parent-deadline-hidden', MAPS/'internal/platform/httpapi/deadline.go',
     '\tparent, ok := d.Context.Deadline()\n', '\tparent, ok := time.Time{}, false\n',
     (MAPS, ['go', 'test', '-count=1', '-run', 'TestMovingDeadlineStartsOnce|TestSavedTransportBoundsConcurrentPrivateWorkAndRetainsParentDeadline', './internal/platform/httpapi/', './internal/areas/'])),
    ('G1-fixed-two-second-upload', GATEWAY/'src/main/java/com/fooddelivery/apigateway/filter/MapsGatewayFilter.java',
     '}).timeout(UPLOAD_IDLE,Flux.error(new BodyRefused(false)))',
     '}).takeUntilOther(Mono.delay(Duration.ofSeconds(2)).then(Mono.error(new BodyRefused(false))))',
     MVN('MapsGatewayFilterTest#aSteadyUploadLongerThanTheOldCutoffReachesTheEdgeAndProcessingStartsAfterIt')),
    ('G2-no-upload-floor', GATEWAY/'src/main/java/com/fooddelivery/apigateway/filter/MapsGatewayFilter.java',
     'else if(elapsed>UPLOAD_IDLE.toNanos()&&', 'else if(false&&', MVN('MapsGatewayFilterTest#anUploadBelowTheFloorIsRefusedAsAnUploadTimeout')),
    ('G3-budget-from-request-start', GATEWAY/'src/main/java/com/fooddelivery/apigateway/filter/MapsGatewayFilter.java',
     '        if(!upload)bodyEnded.tryEmitEmpty();\n', '        bodyEnded.tryEmitEmpty();\n',
     MVN('MapsGatewayFilterTest#processingBeyondTheRouteBudgetAfterTheBodyIsAGatewayTimeout')),
    ('G4-no-upload-cap', GATEWAY/'src/main/java/com/fooddelivery/apigateway/filter/MapsGatewayFilter.java',
     'if(uploads.incrementAndGet()>Math.max(1,properties.getConcurrentUploads()/replicas))', 'if(uploads.incrementAndGet()<0)',
     MVN('MapsGatewayFilterTest#concurrentUploadsAreCappedPerReplicaAndReleasedWhenTheBodyEnds')),
    ('G5-gateway-timeout-counts-upload', GATEWAY/'src/main/java/com/fooddelivery/apigateway/config/MapsGatewayConfiguration.java',
     '.metadata("connect-timeout",300).metadata("response-timeout",-1L)\n              .metadata(MapsGatewayFilter.PROCESSING_TIMEOUT,3000L)',
     '.metadata("connect-timeout",300).metadata("response-timeout",3000L)\n              .metadata(MapsGatewayFilter.PROCESSING_TIMEOUT,3000L)',
     MVN('MapsGatewayConfigurationTest')),
]

failed = False
for name, path, old, new, (cwd, argv) in MUTATIONS:
    original = path.read_bytes()
    digest = hashlib.sha256(original).hexdigest()
    text = original.decode()
    for o, r in (old if isinstance(old, list) else [(old, new)]):
        assert text.count(o) == 1, (name, 'anchor not unique')
        text = text.replace(o, r)
    try:
        path.write_text(text)
        run = subprocess.run(argv, cwd=cwd, env=ENV, capture_output=True, text=True, timeout=900)
        out = run.stdout + run.stderr
        fails = [l.strip() for l in out.splitlines() if l.startswith('--- FAIL') or '_test.go:' in l or 'Tests run:' in l and 'Failures: 0, Errors: 0' not in l or '[ERROR]   ' in l or 'DATA RACE' in l]
    finally:
        path.write_bytes(original)
    restored = hashlib.sha256(path.read_bytes()).hexdigest() == digest
    red = run.returncode != 0
    failed |= not red or not restored
    print(json.dumps({'mutation': name, 'file': str(path), 'exit': run.returncode, 'red': red, 'restored_sha256': digest, 'restored': restored, 'failures': fails[:6]}), flush=True)
sys.exit(1 if failed else 0)
