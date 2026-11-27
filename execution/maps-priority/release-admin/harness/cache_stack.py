#!/usr/bin/env python3
"""P13-T025 owned stack: stack.py (imported unchanged; P13-T028/P15-T024 receipts pin it) plus two retained releases.

Additions, each needed by P13-T025:
- public-maps/snapshot-s2: the S1 snapshot with a narrower TileJSON bound, so its manifest (and so its immutable public
  revision) differs while Martin serves the same verified tiles. maps-public serves both (retained_directories).
- map-assets: the same bundle also bound to S2's TileJSON (retained), so S2 has its own immutable asset revision.
- the edge's release administration names public_url, so GET /api/v1/capabilities advertises the active release's URLs.

  python3 cache_stack.py up | down
"""
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

# Load this batch's stack.py under its own name: it imports its predecessor as `stack`.
_spec = importlib.util.spec_from_file_location("release_admin_stack", Path(__file__).resolve().with_name("stack.py"))
stack = importlib.util.module_from_spec(_spec)
sys.modules["release_admin_stack"] = stack
_spec.loader.exec_module(stack)

prior, lis = stack.prior, stack.lis
original_prepare = prior.prepare_public


def revisions():
    """Independent of the Go code: public revision = sha256(manifest bytes); asset revision = sha256(manifest +
    "\\n" + tilejson + "\\n" + public_url) (internal/publicmaps/hosting.go load, internal/mapassets/assets.go load)."""
    public = lis.RUNTIME / "public-maps"
    assets = json.loads((lis.RUNTIME / "map-assets/assets.json").read_text())
    bundle = (lis.RUNTIME / "map-assets/bundle/manifest.json").read_bytes()
    out = {}
    for name, directory in (("S1", "snapshot"), ("S2", "snapshot-s2")):
        tiles = hashlib.sha256((public / directory / "manifest.json").read_bytes()).hexdigest()
        tilejson = f"{assets['public_url'].rstrip('/')}/public/{tiles}/basemap.json"
        out[name] = {"tiles": tiles, "tilejson": tilejson,
                     "assets": hashlib.sha256(bundle + b"\n" + tilejson.encode() + b"\n" + assets["public_url"].encode()).hexdigest()}
    return out


def prepare_public(port):
    original_prepare(port)
    public = lis.RUNTIME / "public-maps"
    s2 = public / "snapshot-s2"
    shutil.copytree(public / "snapshot", s2, ignore=shutil.ignore_patterns("basemap.mbtiles"))
    manifest = json.loads((s2 / "manifest.json").read_text())
    assert manifest["synthetic"] is True and manifest["production_admitted"] is False
    bounds = manifest["tilejson"]["bounds"]
    manifest["tilejson"]["bounds"] = [bounds[0], bounds[1], bounds[2], round(bounds[3] - 0.001, 6)]
    (s2 / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    config = public / "public.json"
    value = json.loads(config.read_text())
    value["retained_directories"] = ["/data/snapshot-s2"]
    config.write_text(json.dumps(value, indent=2) + "\n")
    s2_tilejson = revisions()["S2"]["tilejson"]
    config = lis.RUNTIME / "map-assets/assets.json"
    value = json.loads(config.read_text())
    value["retained"] = [{"directory": value["directory"], "tilejson": s2_tilejson}]
    config.write_text(json.dumps(value, indent=2) + "\n")


def enable_release_admin():
    """stack.enable_release_admin with public_url: the base maps-public and maps-assets are served under."""
    dsn = (lis.PRIVATE / "areas-dsn").read_bytes()
    target = lis.PRIVATE / "release-admin-dsn"
    target.write_bytes(dsn)
    target.chmod(0o600)
    public_url = json.loads((lis.RUNTIME / "map-assets/assets.json").read_text())["public_url"]
    config = lis.PRIVATE / "release-admin-config.json"
    config.write_text(json.dumps({"version": 1, "database_file": "/run/maps/release-admin-dsn", "synthetic_artifacts": True, "public_url": public_url}, indent=2) + "\n")
    config.chmod(0o600)
    env = lis.RUNTIME / "compose.env"
    lines = [line for line in env.read_text().splitlines() if not line.startswith("MAPS_RELEASE_ADMIN_CONFIG=")]
    env.write_text("\n".join(lines) + "\nMAPS_RELEASE_ADMIN_CONFIG=/run/maps/release-admin-config.json\n")
    env.chmod(0o600)
    compose = lis.compose_command()
    for args in (("up", "--no-deps", "--force-recreate", "--exit-code-from", "secrets-init", "secrets-init"),
                 ("up", "--no-deps", "--force-recreate", "--detach", "--wait", "--wait-timeout", "90", "edge")):
        result = subprocess.run([*compose, *args], capture_output=True, text=True, timeout=150)
        assert result.returncode == 0, result.stderr[-2000:]
    inspected = stack.docker("inspect", "--format", "{{range .Config.Env}}{{println .}}{{end}}", stack.PROJECT + "-edge-1").stdout.split()
    assert "MAPS_RELEASE_ADMIN_CONFIG=/run/maps/release-admin-config.json" in inspected, "edge lacks release administration"


prior.prepare_public = prepare_public
stack.enable_release_admin = enable_release_admin

if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    if action == "up":
        stack.up(lis.free_port())
        (stack.OUT / "cache-revisions.json").write_text(json.dumps(revisions(), indent=2) + "\n")
    elif action == "down":
        stack.down(sys.argv[2] if len(sys.argv) > 2 else "cleanup")
    else:
        raise SystemExit("usage: cache_stack.py up|down [label]")
