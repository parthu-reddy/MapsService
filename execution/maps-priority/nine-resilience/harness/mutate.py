#!/usr/bin/env python3
"""Prove guards red: apply one named source mutation, run its suite, restore.

Each mutation replaces one exact snippet (refusing unless it occurs once), runs
the owning probe, records the exit code and the first failure lines, and
restores the original bytes even on interruption. The restored file's SHA-256
must equal the original. A mutation that leaves the suite green is reported as
`survived` and makes this script exit 1.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
GO = str(ROOT / ".tools/go/go1.27.3-darwin-arm64/go/bin/go")
GATEWAY = "/Users/parthureddy/Documents/MapsDependenciesClones.nosync/ApiGateway-body-overflow"
GW_FILTER = GATEWAY + "/src/main/java/com/fooddelivery/apigateway/filter/MapsGatewayFilter.java"
GW_TESTS = ["env", "JAVA_HOME=/opt/homebrew/opt/openjdk@21", "mvn", "-o", "-q", "test", "-Dtest=MapsGatewayFilterTest,MapsGatewayConfigurationTest"]
EDGE_HEAVY = [GO, "test", "-race", "-count=1", "-run", "TestEdgeHeavy", "./internal/identity/"]
LOGS = Path(__file__).resolve().parents[1] / "logs"
CONTROLS = ["python3", "scripts/implementation/probe_controls.py"]
DIRECTIONS = ["python3", "scripts/directions/probe.py", "--native-only"]
MUTATIONS = {
    "watermark-not-monotonic": (
        "internal/access/mutation.go",
        " WHERE spatial.resource_invalidations.epoch<EXCLUDED.epoch`",
        "`",
        ["python3", "scripts/implementation/probe_controls.py"],
    ),
    "failed-event-not-deferred": (
        "internal/access/mutation.go",
        "next_attempt_at=clock_timestamp()+$2::bigint*interval '1 microsecond' WHERE",
        "next_attempt_at=clock_timestamp()+$2::bigint*interval '0 microsecond' WHERE",
        ["python3", "scripts/implementation/probe_controls.py"],
    ),
    "no-dead-letter": (
        "internal/access/mutation.go",
        "if attempts+1 >= policy.MaxAttempts {",
        "if false && attempts+1 >= policy.MaxAttempts {",
        ["python3", "scripts/implementation/probe_controls.py"],
    ),
    "heavy-budget-unbounded": (
        "internal/identity/java_store.go",
        "OR heavy_operation_admission.used<$2",
        "OR heavy_operation_admission.used<$2+1000",
        ["python3", "scripts/testing/java_relay.py"],
    ),
    "edge-size-after-authority": (
        "internal/edge/heavy.go",
        "if limit, ok := declaredLimit(r); ok && r.ContentLength > limit {",
        "if limit, ok := declaredLimit(r); false && ok && r.ContentLength > limit {",
        EDGE_HEAVY,
    ),
    "edge-forwards-client-pseudonym": (
        "internal/edge/heavy.go",
        '"X-CSRF-Token", ClientHeader, "Origin"',
        '"X-CSRF-Token", "Origin"',
        EDGE_HEAVY,
    ),
    "edge-one-budget-for-all-clients": (
        "internal/edge/heavy.go",
        "return values[0], nil",
        'return strings.Repeat("0", 64), nil',
        EDGE_HEAVY,
    ),
    "editor-admits-anonymous": (
        "internal/mapadmission/admission.go",
        "if err == nil && principal == nil && editor {",
        "if false && err == nil && principal == nil && editor {",
        [GO, "test", "-race", "-count=1", "./internal/mapadmission/"],
    ),
    "edge-listens-before-ready": (
        "internal/platform/server/server.go",
        "	if !ready.Ready() {\n		slog.Info(\"service waiting for readiness\"",
        "	if false {\n		slog.Info(\"service waiting for readiness\"",
        [GO, "test", "-race", "-count=1", "-run", "TestMutualTLSListenerOpensOnlyAfterReadiness", "./internal/platform/server/"],
    ),
    "identity-only-edge-checks-areas": (
        "cmd/maps-edge/readiness.go",
        "	if repo != nil {",
        "	if true {",
        [GO, "test", "-race", "-count=1", "./cmd/maps-edge/"],
    ),
    "edge-copies-upstream-request-id": (
        "internal/edge/heavy.go",
        '			res.Header.Del("X-Request-ID")\n',
        "",
        EDGE_HEAVY,
    ),
    "heavy-overload-as-unavailable": (
        "internal/mapadmission/admission.go",
        "	if errors.Is(err, access.ErrOverloaded) {\n",
        "	if false {\n",
        [GO, "test", "-race", "-count=1", "-run", "TestUnavailableExpiredAndDeniedPrincipalsNeverFallBack", "./internal/mapadmission/"],
    ),
    "identity-hides-retry-after": (
        "internal/identity/java_client.go",
        "func (e *identityRateLimitError) RetryAfterSeconds() int { return e.retryAfterSeconds }",
        "func (e *identityRateLimitError) RetryAfterSeconds() int { return 0 }",
        [GO, "test", "-race", "-count=1", "-run", "TestActorAdmissionRetryAfterIsTheWindowReset", "./internal/identity/"],
    ),
    # Gateway mutations run in the ApiGateway integration checkout (absolute path, own cwd).
    "gateway-omits-client-pseudonym": (GW_FILTER, "if(pseudonym!=null)headers.set(CLIENT_HEADER,pseudonym);", "", GW_TESTS, GATEWAY),
    "gateway-forwards-raw-client": (GW_FILTER, "return HexFormat.of().formatHex(mac.doFinal(client.getBytes(StandardCharsets.UTF_8)));",
                                    "return client;", GW_TESTS, GATEWAY),
    "gateway-keeps-inbound-pseudonym": (GW_FILTER, '"X-E2E-Runner-Secret",CLIENT_HEADER))', '"X-E2E-Runner-Secret"))', GW_TESTS, GATEWAY),
    "gateway-editor-envelope-default": (GW_FILTER, 'String envelope = operation.startsWith("editor-") ? operation.substring("editor-".length()) : operation;',
                                        "String envelope = operation;", GW_TESTS, GATEWAY),
    "gateway-routes-bypass-edge": (GATEWAY + "/src/main/java/com/fooddelivery/apigateway/security/MapsRoutes.java",
                                   'return new Policy("edge", "route-calculate", true, POST);', 'return new Policy("postal", "route-calculate", true, POST);', GW_TESTS, GATEWAY),
    # P15-T012: security journal and restore reconciliation.
    "revoke-not-journaled": (
        "internal/access/journal.go",
        "if j == nil || !securityReducing(c.Action) || ctx.Value(replayingKey{}) != nil {",
        "if true || j == nil || !securityReducing(c.Action) || ctx.Value(replayingKey{}) != nil {",
        CONTROLS,
    ),
    "keyless-revoke-acknowledged": (
        "internal/access/access.go",
        "if m == nil && securityReducing(action) && journal.Load() != nil {",
        "if false && m == nil && securityReducing(action) && journal.Load() != nil {",
        CONTROLS,
    ),
    "replays-rejournaled": (
        "internal/access/journal.go",
        " || ctx.Value(replayingKey{}) != nil {",
        " {",
        CONTROLS,
    ),
    "journal-coverage-unchecked": (
        "internal/securityrecovery/reconcile.go",
        "if newest != nil && h.Since.After(*newest) {",
        "if false && newest != nil && h.Since.After(*newest) {",
        CONTROLS,
    ),
    "lost-revoke-trusted-not-replayed": (
        "internal/securityrecovery/reconcile.go",
        "receipt, err = d.Authority.Mutate(replaying, who, c, nil)",
        "receipt, err = e.Receipt, nil",
        CONTROLS,
    ),
    "verify-ignores-effective-grant": (
        "internal/securityrecovery/reconcile.go",
        "\t\t\tif unsafe {\n\t\t\t\treturn ErrState",
        "\t\t\tif false && unsafe {\n\t\t\t\treturn ErrState",
        CONTROLS,
    ),
    "invalidation-not-awaited": (
        "internal/securityrecovery/reconcile.go",
        "if due > 0 || watermark != epoch {",
        "if false {",
        CONTROLS,
    ),
    "fence-opens-on-any-scope": (
        "internal/recoveryfence/http.go",
        "\t\tif !f.open[s] {\n\t\t\treturn false",
        "\t\tif f.open[s] {\n\t\t\treturn true",
        [GO, "test", "-race", "-count=1", "-run", "TestCovering", "./internal/recoveryfence"],
    ),
    "recovery-serves-areas-unfenced": (
        "cmd/maps-edge/recovery_paths.go",
        '"/api/v1/auth/", "/api/v1/maps-session/", "/terrain/"}',
        '"/api/v1/auth/", "/api/v1/maps-session/", "/terrain/", "/api/v1/areas"}',
        [GO, "test", "-race", "-count=1", "-run", "TestRecovering", "./cmd/maps-edge"],
    ),
    # P15-T021: per-hop policy and degraded capabilities.
    "hop-retries-sent-request": (
        "internal/platform/hop/hop.go",
        "NeverSent(err) && replayable(r)",
        "replayable(r)",
        [GO, "test", "-race", "-count=1", "./internal/platform/hop"],
    ),
    "hop-caller-cancel-trips-breaker": (
        "internal/platform/hop/hop.go",
        "done(Abandoned) // the caller",
        "done(Failed) // the caller",
        [GO, "test", "-race", "-count=1", "./internal/platform/hop"],
    ),
    "degraded-profile-reported-unvalidated": (
        "internal/routing/directions.go",
        'mode.Reason = "GRAPH_UNAVAILABLE"',
        'mode.Reason = "PROFILE_NOT_VALIDATED"',
        DIRECTIONS,
    ),
    # XC-T002: an unexportable resource is never queued.
    "unexportable-resource-queued": (
        "internal/delivery/jobs.go",
        'if _, err := h.Domain.Project(ctx, tx, res, View{Name: "export"}); err != nil {',
        'if _, err := h.Domain.Project(ctx, tx, res, View{Name: "export"}); false && err != nil {',
        ["python3", "scripts/implementation/probe_delivery.py"],
    ),
    # P10-T043: a control approved on G1 is incompatible with G2.
    "control-compiles-across-graphs": (
        "internal/routingcontrols/compiler.go",
        "if c == nil || r.Graph != c.doc.Graph || r.ProfileRelease != c.doc.Profile {",
        "if c == nil || r.ProfileRelease != c.doc.Profile {",
        # The native probe's store path also pins graph and catalogue hash (internal/routingcontrols/store.go),
        # so the compiler's own check is proved by its unit test.
        [GO, "test", "-race", "-count=1", "-run", "TestCompilerRefusesARuleFromAnotherGraphOrProfileRelease", "./internal/routingcontrols"],
    ),
    # Receipt rebinding: bytes never committed are refused; a failed audit leaves nothing behind.
    "bind-accepts-uncommitted-bytes": (
        "scripts/testing/bind_receipt_inputs.py",
        "            if sha == digest:\n",
        "            if True:\n",
        ["python3", "-m", "unittest", "tests/foundation/test_bind_receipt_inputs.py"],
    ),
    "bind-hides-merge-versions": (
        "scripts/testing/bind_receipt_inputs.py",
        "'--no-renames', '--full-history', '-m', 'HEAD'",
        "'--no-renames', 'HEAD'",
        ["python3", "-m", "unittest", "tests/foundation/test_bind_receipt_inputs.py"],
    ),
    "bind-shares-folder-snapshots": (
        "scripts/testing/bind_receipt_inputs.py",
        "    if manifest_path.name == 'manifest.json':\n        return manifest_path.parent / 'inputs'",
        "    if True:\n        return manifest_path.parent / 'inputs'",
        ["python3", "-m", "unittest", "tests/foundation/test_bind_receipt_inputs.py"],
    ),
    # The deploy contract: the gateway profile at the pinned commit, and every installed edge secret read.
    "compose-drops-gateway-setting": (
        "deploy/compose.production.json",
        '        "MAPS_POSTAL_URI": "http://spatial:8781",\n',
        "",
        ["python3", "-m", "unittest", "discover", "-s", "tests/foundation", "-p", "test_production_deploy.py"],
    ),
    "edge-journal-key-unread": (
        "deploy/compose.production.json",
        '        "MAPS_SECURITY_JOURNAL_KEY_FILE": "/run/maps/security-journal-key",\n',
        "",
        ["python3", "-m", "unittest", "discover", "-s", "tests/foundation", "-p", "test_production_deploy.py"],
    ),
    "bind-ignores-kept-snapshots": (
        "scripts/testing/bind_receipt_inputs.py",
        "            kept = kept_artifact(root, manifest, path, recorded)\n",
        "            kept = None\n",
        ["python3", "-m", "unittest", "tests/foundation/test_bind_receipt_inputs.py"],
    ),
    "bind-trusts-kept-snapshot-unhashed": (
        "scripts/testing/bind_receipt_inputs.py",
        "        if hashlib.sha256(data).hexdigest() == digest:\n            return item['path'], data",
        "        if True:\n            return item['path'], data",
        ["python3", "-m", "unittest", "tests/foundation/test_bind_receipt_inputs.py"],
    ),
    "bind-rebinds-run-outputs": (
        "scripts/testing/bind_receipt_inputs.py",
        "        if path.startswith(RUN_OUTPUTS):\n",
        "        if False:\n",
        ["python3", "-m", "unittest", "tests/foundation/test_bind_receipt_inputs.py"],
    ),
    "bind-unauditable-reported-unchanged": (
        "scripts/testing/bind_receipt_inputs.py",
        "        if errors:\n            raise BindError('fails audit and nothing can be rebound: '",
        "        if False:\n            raise BindError('fails audit and nothing can be rebound: '",
        ["python3", "-m", "unittest", "tests/foundation/test_bind_receipt_inputs.py"],
    ),
    "bind-skips-audit": (
        "scripts/testing/bind_receipt_inputs.py",
        "        if errors:\n            raise BindError('still fails audit",
        "        if False:\n            raise BindError('still fails audit",
        ["python3", "-m", "unittest", "tests/foundation/test_bind_receipt_inputs.py"],
    ),
    "hop-reserve-dropped": (
        "internal/platform/hop/policies.go",
        "OpenMax: 2 * time.Second, Reserve: 250 * time.Millisecond}",
        "OpenMax: 2 * time.Second}",
        [GO, "test", "-race", "-count=1", "-run", "TestAdoptedRoutingPolicy", "./internal/platform/hop"],
    ),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(name):
    rel, old, new, command, *cwd = MUTATIONS[name]
    path = ROOT / rel  # an absolute rel names a file in another checkout
    original = path.read_bytes()
    text = original.decode()
    if text.count(old) != 1:
        raise SystemExit(f"{name}: snippet not found exactly once in {rel}")
    log = LOGS / f"mutation-{name}.log"
    try:
        path.write_text(text.replace(old, new))
        proc = subprocess.run(command, cwd=cwd[0] if cwd else ROOT, capture_output=True, text=True, timeout=1200)
    finally:
        path.write_bytes(original)
    if sha(path.read_bytes()) != sha(original):
        raise SystemExit(f"{name}: restore failed")
    output = proc.stdout + proc.stderr
    log.write_text(output)
    # Probes write Go output under their evidence directory; scan it too.
    texts = [output]
    for match in sorted(set(re.findall(r'"(evidence/[^"]+-runs/[0-9TZ.]+)(?:/[^"]*)?"', output))):
        for item in sorted((ROOT / match).rglob("*")):
            if item.is_file() and item.stat().st_size < 4 << 20:
                texts.append(item.read_text(errors="replace"))
    failures = []
    for text in texts:
        for line in text.splitlines():
            if ("--- FAIL" in line or re.search(r"_test\.go:\d+: ", line) or re.match(r"\[ERROR\]   \w+Test\.\w+", line)) and line.strip() not in failures:
                failures.append(line.strip())
    failures = [f for f in failures if "--- FAIL" in f or "Test." in f or "fatal" in f.lower() or not f.endswith("denied")][:8]
    return {"mutation": name, "file": rel, "exit_code": proc.returncode, "outcome": "killed" if proc.returncode else "survived",
            "first_failures": failures, "log": str(log.relative_to(ROOT)), "restored_sha256": sha(original)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="*", default=list(MUTATIONS))
    args = parser.parse_args()
    results = [run(name) for name in args.names]
    print(json.dumps(results, indent=2))
    return 1 if any(r["outcome"] == "survived" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
