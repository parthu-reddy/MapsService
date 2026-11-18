#!/usr/bin/env python3
"""Connect the real area/road repositories and public services to the review core."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys

import actors
import bootstrap
import core

ROOT, WORK, RUNTIME = bootstrap.ROOT, bootstrap.WORK, core.RUNTIME
COVERAGE = "91000000-0000-4000-8000-000000000108"


def martin_dsn():
    # Rust's PostgreSQL URL parser does not accept libpq's sslrootcert option.
    # Keep verify-full and supply that same CA using Martin's native CLI flag.
    dsn = (core.stack.PRIVATE / "martin-dsn").read_text().strip()
    suffix = "&sslrootcert=/run/maps/database-ca.pem"
    if not dsn.endswith(suffix) or "?sslmode=verify-full" not in dsn:
        raise RuntimeError("exact verified Martin source credential required")
    # Keep the login NOINHERIT, just like the other capability-scoped logins.
    # Martin has no pgx AfterConnect hook; select its sole granted role through
    # PostgreSQL's startup options rather than granting inherited privileges.
    return dsn.removesuffix(suffix) + "&options=-crole%3Dmaps_martin"


def martin_command():
    return ["--config", "/martin.yaml", "--ca-root-file", "/run/maps/database-ca.pem"]


def write(path, value, private=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n")
    path.chmod(0o600 if private else 0o644)


def prepare():
    core.owned()
    if (RUNTIME / "portable-domains.json").exists():
        raise RuntimeError("domain fixture already prepared; no database or credential replacement")
    import local_routing_fixture as helper
    helper.DB = core.PROJECT + "-database-1"
    for filename, username, role in [
        ("areas-dsn", "maps_review_spatial", "maps_spatial"),
        ("routing-dsn", "maps_review_routing", "maps_routing"),
        ("martin-dsn", "maps_review_martin", "maps_martin"),
    ]:
        helper.credentials(filename, username, role)
    fixture = ROOT / "tests/fixtures/areas/geometry.json"
    coverage = json.loads(fixture.read_bytes())["coverage"]
    if [r["id"] for r in coverage] != ["west", "east", "island", "north", "political"]:
        raise RuntimeError("the original hole/island coverage oracle changed")
    statements = [
        f"INSERT INTO spatial.postal_releases VALUES('{COVERAGE}','IN','synthetic','{COVERAGE}','{COVERAGE}','{COVERAGE}',false,false);",
        f"INSERT INTO spatial.postal_sources(release_id,role,source_id,source_sha256) VALUES('{COVERAGE}','coverage','owned-area-geometry-fixture','{hashlib.sha256(fixture.read_bytes()).hexdigest()}');",
    ]
    for region in coverage:
        if not re.fullmatch("[a-z]+", region["id"]) or region["purpose"] not in ["product_supported", "political_display"]:
            raise RuntimeError("bounded authored coverage required")
        geom = json.dumps(region["geometry"]).replace("'", "''")
        statements.append(
            f"INSERT INTO spatial.postal_coverage VALUES('{COVERAGE}','{region['id']}','{region['purpose']}',"
            f"public.ST_Multi(public.ST_SetSRID(public.ST_GeomFromGeoJSON('{geom}'),4326)));")
    road_result = json.loads((WORK / "road-source-result.json").read_text())
    if road_result["status"] != "passed":
        raise RuntimeError("native road source construction has not passed")
    catalog_path, graph = ROOT / road_result["catalog"], ROOT / road_result["graph"]
    raw, owner, road = catalog_path.read_bytes(), "11111111-1111-4111-8111-111111111111", "71000000-0000-4000-8000-000000000001"
    catalog, digest = json.loads(raw), hashlib.sha256(raw).hexdigest()
    if {e["road_id"] for e in catalog["edges"]} != {road}:
        raise RuntimeError("the owned road identity differs")
    for key in ["graph_release", "profile_release"]:
        if not re.fullmatch("[A-Za-z0-9_.:-]{1,128}", catalog[key]):
            raise RuntimeError("bounded native catalogue identifiers required")
    statements += [
        f"INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES('urn:owned-private-routing-operator','{owner}','editor',true);",
        f"INSERT INTO routing.resource_authorities(id,kind,owner_issuer,owner_subject) VALUES('{road}','road','urn:owned-private-routing-operator','{owner}');",
        f"INSERT INTO routing.road_assets(id,label) VALUES('{road}','Synthetic integration road');",
        "INSERT INTO routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256,canonical_document) "
        f"VALUES('{catalog['graph_release']}','{catalog['profile_release']}','{digest}',decode('{raw.hex()}','hex'));",
    ]
    helper.sql("BEGIN;\n" + "\n".join(statements) + "\nCOMMIT;")
    write(core.stack.PRIVATE / "areas-config.json", {
        "version": 1, "mode": "synthetic", "database_file": "/run/maps/areas-dsn",
        "coverage_release": COVERAGE,
    }, True)
    write(core.stack.PRIVATE / "routing-config.json", {
        "version": 1, "mode": "synthetic", "database_file": "/run/maps/routing-dsn",
        "reviewed_road_publication": True,
        "catalog": {k: catalog[k] for k in ["graph_release", "profile_release"]}
        | {"catalog_sha256": digest, "source_manifest_file": "/run/maps/routing-source-manifest.json"},
    }, True)
    shutil.copyfile(graph / "source-manifest.json", core.stack.PRIVATE / "routing-source-manifest.json")
    (core.stack.PRIVATE / "routing-source-manifest.json").chmod(0o600)
    adapter_path = core.stack.PRIVATE / "java-adapter.json"
    adapter = json.loads(adapter_path.read_text())
    adapter["reviewed_machine_exports"] = True
    write(adapter_path, adapter, True)
    tile = core.ORIGIN + "/public/" + hashlib.sha256(
        (RUNTIME / "public-maps/snapshot/manifest.json").read_bytes()).hexdigest() + "/basemap.json"
    write(RUNTIME / "public-maps/public.json", {
        "directory": "/data/snapshot", "public_url": core.ORIGIN + "/",
        "martin_url": "http://martin:3000", "live_fixtures": True,
    })
    write(RUNTIME / "map-assets/assets.json", {
        "directory": "/data/bundle", "public_url": core.ORIGIN + "/", "tilejson": tile,
    })
    shutil.copyfile(core.stack.PRIVATE / "database-ca.pem", RUNTIME / "public-maps/database-ca.pem")
    (RUNTIME / "public-maps/database-ca.pem").chmod(0o644)
    publisher = actors.prepare()
    overlay = actors.overlay(publisher)
    overlay["services"].update({
        "public": {"entrypoint": ["/maps-public"]},
        "assets": {"entrypoint": ["/maps-assets"]},
        "martin": {"command": martin_command(), "volumes": [
            str(RUNTIME / "public-maps/snapshot") + ":/snapshot:ro",
            str(RUNTIME / "public-maps/database-ca.pem") + ":/run/maps/database-ca.pem:ro",
            str(WORK / "public-bin/maps-probe") + ":/maps-probe:ro",
        ], "healthcheck": {
            "test": ["CMD", "/maps-probe", "http://127.0.0.1:3000/catalog"],
            "interval": "2s", "timeout": "4s", "retries": 20,
        }},
    })
    write(RUNTIME / "portable-domains.json", overlay)
    envfile = RUNTIME / "compose.env"
    env = dict(line.split("=", 1) for line in envfile.read_text().splitlines())
    pins = json.loads((ROOT / "config/technology/P02-candidates.json").read_text())["images"]
    env.update(
        MAPS_PRIVATE_AREAS_CONFIG="/run/maps/areas-config.json",
        MAPS_PRIVATE_ROUTING_CONFIG="/run/maps/routing-config.json",
        MAPS_PUBLIC_IMAGE="maps-pr25-portable-public:review",
        MAPS_ASSETS_IMAGE="maps-pr25-portable-public:review",
        MAPS_MARTIN_IMAGE=pins["martin"]["platforms"]["linux/amd64"],
        MAPS_MARTIN_DSN=martin_dsn(),
    )
    envfile.write_text("".join(f"{key}={value}\n" for key, value in env.items()))
    print("Prepared the original area coverage, publisher MFA and native road repositories.")


def images():
    core.owned()
    directory = WORK / "public-bin"
    directory.mkdir(exist_ok=True)
    go = Path(bootstrap.output(["go", "env", "GOROOT"])) / "bin/go"
    env = {**core.stack.go_environment(), "CGO_ENABLED": "0", "GOOS": "linux", "GOARCH": "amd64"}
    sys.path.insert(0, str(ROOT / "scripts/testing"))
    from go_closure import project_inputs
    paths = project_inputs(ROOT, go, {**os.environ, **env},
                           ["./cmd/maps-public", "./cmd/maps-assets", "./cmd/maps-probe"])
    paths += [ROOT / "go.mod", ROOT / "go.sum"]
    before = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    for binary in ["maps-public", "maps-assets", "maps-probe"]:
        bootstrap.call("build-" + binary, [
            go, "build", "-trimpath", "-o", directory / binary, "./cmd/" + binary], env=env)
    recipe = directory / "Dockerfile"
    recipe.write_text("FROM scratch\nCOPY maps-public maps-assets maps-probe /\nUSER 65532:65532\n")
    image = core.stack.image_from(recipe, {p.name: p for p in directory.iterdir() if p.name != "Dockerfile"},
                                  "maps-pr25-portable-public:review")
    after = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    if before != after:
        raise RuntimeError("public serving inputs changed during the image build")
    write(WORK / "public-image.json", {"image_id": image, "inputs_sha256": before, "binaries_sha256": {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.iterdir() if p.name != "Dockerfile"}})


def web():
    core.owned()
    output = RUNTIME / "web"
    if output.exists() and output.stat().st_uid != os.getuid():
        if any(output.iterdir()):
            raise RuntimeError("unexpected files in a foreign-owned review web output")
        # Docker can create a missing bind directory as root during a cold core
        # start. Repair only this empty, owned output, never repository sources.
        core.stack.run("docker", "run", "--rm", "--network", "none", "--read-only",
                       "--user", "0", "--cap-drop", "ALL", "--cap-add", "CHOWN",
                       "--mount", "type=bind,src=" + str(output) + ",dst=/web",
                       "--entrypoint", "chown", bootstrap.CADDY,
                       str(os.getuid()) + ":" + str(os.getgid()), "/web")
    os.environ["VITE_MAPS_RESOURCE_OBSERVER"] = "owned-test"
    core.stack.web()
    core.stack.run(ROOT / "apps/web/node_modules/.bin/vite", "build", "--config",
                   ROOT / "tests/e2e/independent-vite.config.ts", "--outDir",
                   RUNTIME / "web/owned-overlay-client", "--emptyOutDir",
                   env={"MAPS_PUBLIC_BASE": "/owned-overlay-client/"})
    tile = json.loads((RUNTIME / "map-assets/assets.json").read_text())["tilejson"]
    bundle = (RUNTIME / "map-assets/bundle/manifest.json").read_bytes()
    release = hashlib.sha256(bundle + ("\n" + tile + "\n" + core.ORIGIN + "/").encode()).hexdigest()
    write(RUNTIME / "web/owned-overlay-client/config.json", {
        "tilejson": tile, "dense_tilejson": tile,
        "styles": {s: core.ORIGIN + "/assets/" + release + "/styles/" + s + ".json" for s in ["streets", "dark"]},
        "private_overlay_url": "/api/v1/areas/overlay/0/0/0",
    })


def start():
    core.owned()
    core.stack.run(*core.compose(), "up", "--detach", "--wait", "--wait-timeout", "60", "martin", timeout=90)
    core.stack.run(*core.compose(), "up", "--detach", "public", "assets", "keys-canary", timeout=60)
    core.start()
    actors.CONTROL.joinpath("active-origin").write_text(core.ORIGIN)
    write(actors.CONTROL / "ready.json", {"project": core.PROJECT, "origin": core.ORIGIN})


def refresh_martin():
    core.owned()
    overlay = json.loads((RUNTIME / "portable-domains.json").read_text())
    overlay["services"]["martin"]["command"] = martin_command()
    write(RUNTIME / "portable-domains.json", overlay)
    file = RUNTIME / "compose.env"
    env = dict(line.split("=", 1) for line in file.read_text().splitlines())
    env["MAPS_MARTIN_DSN"] = martin_dsn()
    file.write_text("".join(f"{key}={value}\n" for key, value in env.items()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["prepare", "images", "web", "start", "refresh-martin"])
    args = parser.parse_args()
    globals()[args.stage.replace("-", "_")]()
