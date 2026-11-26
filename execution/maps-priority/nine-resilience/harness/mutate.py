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
        proc = subprocess.run(command, cwd=cwd[0] if cwd else ROOT, capture_output=True, text=True, timeout=600)
    finally:
        path.write_bytes(original)
    if sha(path.read_bytes()) != sha(original):
        raise SystemExit(f"{name}: restore failed")
    output = proc.stdout + proc.stderr
    log.write_text(output)
    # Probes write Go output under their evidence directory; scan it too.
    texts = [output]
    for match in sorted(set(re.findall(r'"(evidence/[^"]+-runs/[0-9TZ.]+)"', output))):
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
