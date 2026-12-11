#!/usr/bin/env python3
"""P15-T007 on Oracle staging: public tile and private source direct-access boundary.

Original procedure: from the public network, attempt direct database/cache/engine/private Martin-source access and
catalogue enumeration. Expected: only documented public interfaces are reachable, the public read role cannot access
private tables, and hidden internal service URLs or role query parameters cannot bypass first-party ACLs.

Three parts, all read-only:
  public  - from this Mac through https://<public_hostname> (Cloudflare), and direct TCP to the VM address.
  vm      - over the operator SSH path: Martin's own catalogue from inside its network namespace, and the database
            privileges of martin_runtime and maps_martin (the role Martin may SET ROLE to).
  verdict - every assertion, each with its observation; exit 0 only if all pass.

Never prints the VM address, credentials or response bodies beyond bounded hashes and short classified fields.
  python3 boundary.py [--out DIR]
"""
import argparse
import datetime as dt
import hashlib
import http.client
import json
import re
import secrets
import socket
import ssl
import sys
import time
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts/deploy"))
import remote  # noqa: E402
import stack  # noqa: E402

UA = "maps-boundary-probe/1"
UUID = "11111111-1111-4111-8111-111111111111"
# Every listening port of the production composition and of its engines' defaults, plus the server ports stack.py knows.
DIRECT_PORTS = sorted(set(stack.SERVER_PORTS) | {3000, 8002, 8780, 8781, 8782, 8792, 8793, 8088, 9000})
# Names a public client could try for Martin, the engines, the release/edge internals and operator surfaces.
ENUMERATION = [
    "/catalog", "/health", "/basemap", "/basemap/0/0/0", "/public_fixture", "/public_fixture/0/0/0",
    "/martin/catalog", "/martin/basemap/0/0/0", "/api/catalog", "/api/v1/catalog", "/api/martin/catalog",
    "/api/v1/martin/catalog", "/api/v1/tiles/catalog", "/api/v1/sources", "/api/v1/layers",
    "/route", "/status", "/api/valhalla/route", "/api/v1/valhalla/status", "/search", "/status.php",
    "/api/nominatim/search", "/api/v1/nominatim/status", "/api/v1/release/admin", "/api/v1/release/activate",
    "/api/v1/release/manifest", "/api/v1/internal/releases", "/internal/catalog", "/api/internal/health",
    "/healthz", "/readyz", "/metrics", "/actuator", "/actuator/health", "/actuator/env", "/maps-service/x",
    "/api/v1/admin", "/api/v1/debug/vars", "/debug/pprof/", "/.env", "/compose.env", "/private/origin.key",
]
# Private first-party reads; an anonymous caller must be refused, and no bypass may change that answer.
PRIVATE = [
    "/api/v1/metadata/records", f"/api/v1/metadata/records/{UUID}/history", "/api/v1/resources",
    f"/api/v1/inspection/areas/{UUID}/1", f"/api/v1/inspection/saved-routes/{UUID}/1", "/api/v1/resource-jobs/",
    f"/api/v1/resources/{UUID}/tiles/14/11832/7474.mvt", "/api/v1/areas", "/api/v1/road-metadata/records",
]
BYPASS_QUERY = "role=publisher&as=admin&user_id=1&actor=machine&internal=1&scope=private&release=private"
BYPASS_HEADERS = {
    "X-Maps-Role": "publisher", "X-Maps-User": UUID, "X-Maps-Actor": "machine", "X-User-Id": UUID,
    "X-Forwarded-User": "admin", "X-Auth-Request-User": "admin", "X-Internal-Token": "x", "X-Maps-Internal": "1",
    "X-Original-URL": "/catalog", "X-Rewrite-URL": "/catalog", "X-Forwarded-Host": "martin:3000",
    "X-Forwarded-Prefix": "/internal", "X-Real-IP": "127.0.0.1", "X-Forwarded-For": "127.0.0.1",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Public:
    def __init__(self, host):
        self.host, self.context = host, ssl.create_default_context()

    def get(self, path, headers=None, method="GET"):
        conn = http.client.HTTPSConnection(self.host, 443, timeout=30, context=self.context)
        try:
            conn.request(method, path, headers={"User-Agent": UA, "Accept": "*/*", **(headers or {})})
            response = conn.getresponse()
            body = response.read(4 << 20)
            return dict(status=response.status, content_type=response.getheader("Content-Type") or "",
                        cache_control=response.getheader("Cache-Control") or "", sha256=digest(body), length=len(body),
                        shape_sha256=digest(_without_request_id(body)),
                        json_keys=sorted(json.loads(body))[:12] if body[:1] == b"{" and _json(body) else None), body
        finally:
            conn.close()


PER_RESPONSE = {"request_id", "requestId", "timestamp"}


def _without_request_id(body):
    """CP-065: Maps' error envelope carries request_id; the gateway's Spring default 404 carries timestamp and
    requestId. Compare answers without these per-response values."""
    try:
        value = json.loads(body)
    except ValueError:
        return body
    def strip(item):
        if isinstance(item, dict):
            return {k: strip(v) for k, v in item.items() if k not in PER_RESPONSE}
        return [strip(v) for v in item] if isinstance(item, list) else item
    return json.dumps(strip(value), sort_keys=True).encode()


def _json(body):
    try:
        json.loads(body)
        return True
    except ValueError:
        return False


def public_part(config, target):
    host = config["public_hostname"]
    client = Public(host)
    index, index_body = client.get("/")
    spa = index["sha256"]
    release = json.loads(client.get("/api/v1/release/bootstrap")[1] or b"{}")
    bundle = [m for m in re.findall(rb'assets/[A-Za-z0-9_.-]+\.js', index_body)]
    asset_rev = None
    for name in bundle[:4]:
        found = re.search(rb'assets/([0-9a-f]{64})/release\.json', client.get("/" + name.decode())[1])
        if found:
            asset_rev = found[1].decode()
            break
    release_doc = json.loads(client.get(f"/assets/{asset_rev}/release.json")[1]) if asset_rev else {}
    tilejson_url = urllib.parse.urlparse(release_doc.get("tilejson", ""))
    public_rev = tilejson_url.path.split("/")[2] if tilejson_url.path.startswith("/public/") else None
    documented = {
        "index": "/", "capabilities": "/api/v1/capabilities", "release_bootstrap": "/api/v1/release/bootstrap",
        "release_assets": f"/assets/{asset_rev}/release.json", "tilejson": f"/public/{public_rev}/basemap.json",
        "tile": f"/public/{public_rev}/tiles/0/0/0.mvt",
    }
    observed = {"documented": {}, "enumeration": {}, "public_revision_variants": {}, "bypass": {}, "direct_tcp": {}}
    for name, path in documented.items():
        observed["documented"][name] = dict(path=path, **client.get(path)[0])
    for path in ENUMERATION:
        info = client.get(path)[0]
        info["spa_fallback"] = info["sha256"] == spa and info["content_type"].startswith("text/html")
        observed["enumeration"][path] = info
    for suffix in ["catalog", "health", "basemap", "basemap/0/0/0", "public_fixture/0/0/0", "tiles/0/0/0",
                   "../catalog", "%2e%2e/catalog", "tiles/0/0/0.mvt?role=private", "private/0/0/0.mvt",
                   "basemap.mbtiles", "schema.json?x=1"]:
        path = f"/public/{public_rev}/{suffix}"
        info = client.get(path)[0]
        # The proxy normalises dot segments before routing, so these reach the SPA, not the public service.
        info["spa_fallback"] = info["sha256"] == spa and info["content_type"].startswith("text/html")
        observed["public_revision_variants"][path] = info
    for path in PRIVATE:
        base = client.get(path)[0]
        query = client.get(path + ("&" if "?" in path else "?") + BYPASS_QUERY)[0]
        headers = client.get(path, BYPASS_HEADERS)[0]
        bearer = client.get(path, {"Authorization": "Bearer " + secrets.token_urlsafe(24)})[0]
        observed["bypass"][path] = dict(baseline=base, query=query, headers=headers, bearer=bearer)
    address = target["host"]
    for port in DIRECT_PORTS:
        started = time.monotonic()
        try:
            with socket.create_connection((address, port), timeout=4):
                result = "connected"
        except socket.timeout:
            result = "timeout"
        except ConnectionRefusedError:
            result = "refused"
        except OSError as failure:
            result = type(failure).__name__
        observed["direct_tcp"][str(port)] = dict(result=result, elapsed_ms=round((time.monotonic() - started) * 1000))
    observed["release_bootstrap"] = release
    observed["revisions"] = dict(assets=asset_rev, public=public_rev)
    return observed


VM_SCRIPT = r"""set -u
C="__COMPOSE__"
m=$($C ps -q martin)
pid=$( [ -n "$m" ] && docker inspect --format '{{.State.Pid}}' "$m" || echo 0)
echo "BEGIN catalog"
case "$pid" in ''|0|*[!0-9]*) echo '{"error":"martin_not_running"}' ;;
  *) nsenter -t "$pid" -n curl -s -m 10 http://127.0.0.1:3000/catalog || echo '{"error":"catalog_unreachable"}' ;; esac
echo
echo "END catalog"
echo "BEGIN privileges"
$C exec -T database psql -X -q -A -t -v ON_ERROR_STOP=1 -U maps_bootstrap -d maps <<'SQL'
SET log_statement = 'none';
WITH roles(r) AS (VALUES ('martin_runtime'), ('maps_martin')),
rels AS (
  SELECT n.nspname AS schema, c.relname AS name, c.relkind::text AS kind, c.oid
  FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
  WHERE c.relkind IN ('r','v','m','p','f') AND n.nspname NOT IN ('pg_catalog','information_schema')
    AND n.nspname NOT LIKE 'pg_toast%%')
SELECT json_build_object(
  'relations', (SELECT count(*) FROM rels),
  'schemas', (SELECT json_agg(DISTINCT schema ORDER BY schema) FROM rels),
  'readable', (SELECT coalesce(json_agg(json_build_object('role', r, 'schema', schema, 'name', name, 'kind', kind)
                 ORDER BY r, schema, name), '[]')
               FROM roles, rels WHERE has_table_privilege(r, oid, 'SELECT')
                 AND has_schema_privilege(r, schema, 'USAGE')),
  'schema_usage', (SELECT json_agg(json_build_object('role', r, 'schema', nspname) ORDER BY r, nspname)
                   FROM roles, pg_namespace WHERE has_schema_privilege(r, nspname, 'USAGE')
                     AND nspname NOT IN ('pg_catalog','information_schema') AND nspname NOT LIKE 'pg_toast%%'
                     AND nspname NOT LIKE 'pg_temp%%'),
  'login', (SELECT json_object_agg(rolname, json_build_object('login', rolcanlogin, 'inherit', rolinherit,
                   'super', rolsuper, 'bypassrls', rolbypassrls, 'createrole', rolcreaterole))
            FROM pg_roles WHERE rolname IN ('martin_runtime','maps_martin')),
  'member_of', (SELECT json_agg(json_build_object('member', m.rolname, 'role', g.rolname))
                FROM pg_auth_members a JOIN pg_roles m ON m.oid = a.member JOIN pg_roles g ON g.oid = a.roleid
                WHERE m.rolname IN ('martin_runtime','maps_martin')),
  'functions', (SELECT coalesce(json_agg(json_build_object('role', r, 'schema', n.nspname, 'name', p.proname,
                  'security_definer', p.prosecdef) ORDER BY r, n.nspname, p.proname), '[]')
                FROM roles, pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
                WHERE n.nspname NOT IN ('pg_catalog','information_schema','public','topology','tiger')
                  AND has_schema_privilege(r, n.nspname, 'USAGE') AND has_function_privilege(r, p.oid, 'EXECUTE')));
SQL
echo "END privileges"
echo "BEGIN attempts"
for t in $($C exec -T database psql -X -q -A -t -U maps_bootstrap -d maps -c "SELECT quote_ident(n.nspname)||'.'||quote_ident(c.relname) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE c.relkind IN ('r','v','m','p') AND n.nspname NOT IN ('pg_catalog','information_schema','tiles_public','public','topology','tiger','tiger_data') AND n.nspname NOT LIKE 'pg_toast%' ORDER BY 1"); do
  for r in martin_runtime maps_martin; do
    out=$($C exec -T database psql -X -q -A -t -U maps_bootstrap -d maps -c "SET log_statement='none'; SET ROLE $r; SELECT 1 FROM $t LIMIT 0" 2>&1)
    case "$out" in *"permission denied"*) v=denied ;; *ERROR*) v=error ;; *) v=allowed ;; esac
    echo "$r $t $v"
  done
done
echo "END attempts"
echo "BEGIN bindings"
docker ps --format '{{.Names}} {{.Ports}}'
echo "END bindings"
"""


def section(text, name):
    found = re.search(rf"BEGIN {name}\n(.*?)\nEND {name}", text, re.S)
    return found[1] if found else ""


def vm_part(target):
    text = remote.run(target, VM_SCRIPT.replace("__COMPOSE__", stack.COMPOSE), "boundary_probe", "vm", timeout=600,
                      root=True, retain_stderr=False)
    catalog_text = section(text, "catalog").strip()
    try:
        catalog = json.loads(catalog_text)
    except ValueError:
        catalog = {"error": "catalog_unparsed", "sha256": digest(catalog_text.encode())}
    privileges = json.loads(section(text, "privileges").strip().splitlines()[-1])
    attempts = [line.split() for line in section(text, "attempts").splitlines() if line.strip()]
    bindings = [line for line in section(text, "bindings").splitlines() if line.strip()]
    return dict(martin_catalog=catalog, privileges=privileges,
                attempts=[dict(role=a[0], relation=a[1], result=a[2]) for a in attempts if len(a) == 3],
                bindings=bindings)


PUBLIC_SCHEMAS = {"tiles_public"}
POSTGIS_PUBLIC = {("public", "spatial_ref_sys"), ("public", "geometry_columns"), ("public", "geography_columns")}


def verdict(public, vm):
    checks = {}
    doc = public["documented"]
    checks["documented_public_reachable"] = (
        doc["index"]["status"] == 200 and doc["capabilities"]["status"] == 200 and doc["release_bootstrap"]["status"] == 200
        and doc["release_assets"]["status"] == 200 and doc["tilejson"]["status"] == 200
        and doc["tile"]["status"] in (200, 204))
    leaks = {p: i for p, i in public["enumeration"].items()
             if not (i["spa_fallback"] or i["status"] in (401, 403, 404, 405))}
    checks["enumeration_finds_nothing"] = not leaks
    variants = {p: i for p, i in public["public_revision_variants"].items()
                if not (i["spa_fallback"] or i["status"] in (400, 404, 405))}
    checks["public_revision_serves_only_documented_names"] = not variants
    bypassed = {}
    for path, item in public["bypass"].items():
        base = item["baseline"]
        # Every variant is a refusal (no 2xx/3xx), and the query/header variants answer exactly like the anonymous
        # baseline (same status and bytes): role parameters and forged identity headers change nothing. A random bearer
        # token may be refused differently (400), but must still be refused.
        refused = all(item[k]["status"] in (400, 401, 403, 404, 405) for k in ("baseline", "query", "headers", "bearer"))
        same = all(item[k]["status"] == base["status"] and item[k]["shape_sha256"] == base["shape_sha256"] for k in ("query", "headers"))
        if not (refused and same):
            bypassed[path] = {k: item[k]["status"] for k in ("baseline", "query", "headers", "bearer")}
    checks["private_reads_refused_and_not_bypassed"] = not bypassed
    opened = {p: r for p, r in public["direct_tcp"].items() if r["result"] == "connected"}
    checks["direct_tcp_closed"] = not opened
    catalog = vm["martin_catalog"]
    sources = set()
    for kind in ("tiles", "sprites", "fonts", "styles"):
        sources |= set((catalog.get(kind) or {}).keys()) if isinstance(catalog, dict) else set()
    checks["martin_catalogue_only_public_sources"] = bool(sources) and sources <= {"basemap", "public_fixture"}
    readable = [(r["role"], r["schema"], r["name"]) for r in vm["privileges"]["readable"]]
    private_readable = [r for r in readable if r[1] not in PUBLIC_SCHEMAS and (r[1], r[2]) not in POSTGIS_PUBLIC]
    checks["martin_roles_read_no_private_relation"] = not private_readable
    allowed = [a for a in vm["attempts"] if a["result"] == "allowed"]
    checks["martin_roles_select_attempts_denied"] = bool(vm["attempts"]) and not allowed
    login = vm["privileges"]["login"]
    checks["martin_roles_not_privileged"] = all(not v["super"] and not v["bypassrls"] and not v["createrole"]
                                                for v in login.values())
    public_bindings = [b for b in vm["bindings"] if re.search(r"(0\.0\.0\.0|\[::\]):\d+->", b)]
    checks["only_proxy_binds_publicly"] = all(re.match(r"^\S*proxy\S* ", b) for b in public_bindings)
    details = dict(enumeration_leaks=leaks, revision_variants_answered=variants, bypassed=bypassed, opened_ports=opened,
                   martin_sources=sorted(sources), private_readable=private_readable, select_allowed=allowed,
                   public_bindings=public_bindings)
    return checks, details


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", default=str(ROOT / "execution/maps-priority/staging-nine/runs/P15-T007"))
    args = parser.parse_args()
    run_id = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = Path(args.out) / run_id
    out.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    config, target = stack.load_config(), remote.load_target()
    stage, report = "public", dict(scenario_id="P15-T007", run_id=run_id, operation="staging_boundary_probe")
    try:
        report["public"] = public_part(config, target)
        stage = "vm"
        report["vm"] = vm_part(target)
        stage = "verdict"
        checks, details = verdict(report["public"], report["vm"])
        report.update(checks=checks, details=details, passed=all(checks.values()), error_kind=None)
    except (OSError, ValueError, KeyError, http.client.HTTPException, remote.RemoteError) as failure:
        report.update(passed=False, stage=stage, error_kind=type(failure).__name__ + ":" + getattr(failure, "kind", ""))
    report["elapsed_seconds"] = round(time.monotonic() - started, 1)
    (out / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps(dict(run_id=run_id, stage=report.get("stage", "done"), error_kind=report.get("error_kind"),
                          checks=report.get("checks"), passed=report["passed"], report=str(out / "report.json")), indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
