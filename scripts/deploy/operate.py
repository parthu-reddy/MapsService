"""Phase 11: operate, deploy and recover (docs/deployment/OracleStagingDeployment/Phase11_OperateDeployAndRecover).

Called by stack.py (`deploy`, `reconcile`, `prune`, `backup`, `restore-check`, `reboot-check`). The Food Delivery
Deployment repository is the standard (`deploy.sh`, `reconcile.sh`, `check_published_ports.py`, `DEPLOY_LOG.md`): a
healthy container is not deployed until it runs its pinned digest, nothing is removed without `--apply`, and only the
proxy publishes ports. Every remote step goes through remote.run and is checked by its effect (CP-081).
"""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COMPOSE_FILES = ('compose.production.json', 'compose.local-identity.json', 'compose.cloudflare.json')
DEPLOY_LOG = ROOT/'docs/deployment/OracleStagingDeployment/DEPLOY_LOG.md'
PUBLIC_TARGETS = {'80', '443'}
LOOPBACK = ('127.0.0.1', '::1')
BACKUP_KEEP = 14
RESTORE_PROJECT = 'maps-restore-check'


class GateRefused(Exception):
    pass


# ---------------------------------------------------------------- deploy-time gates (before contacting the VM)
def _bind(value, env):
    """Resolve ${NAME:-default} / ${NAME} in a compose port string from the rendered compose.env values."""
    def one(match):
        name, rest = match.group(1), match.group(2) or ''
        return env.get(name) or (rest[2:] if rest.startswith(':-') else '')
    return re.sub(r'\$\{([A-Z0-9_]+)(:?[-?][^}]*)?\}', one, value)


def published(spec, env):
    """[(host_ip, host_port, container_port)] of one service's `ports`."""
    found = []
    for item in spec.get('ports') or []:
        if isinstance(item, dict):
            found.append((item.get('host_ip') or '0.0.0.0', str(item.get('published', '')), str(item.get('target', ''))))
            continue
        parts = _bind(str(item), env).rsplit(':', 2)
        if len(parts) == 3:
            host_ip, host_port, target = parts
        elif len(parts) == 2:
            host_ip, (host_port, target) = '0.0.0.0', parts
        else:
            host_ip, host_port, target = '0.0.0.0', parts[0], parts[0]
        found.append((host_ip.strip('[]'), host_port, target.split('/')[0]))
    return found


def gates(env, compose_dir=ROOT/'deploy'):
    """Refusals, by name, of the production compose set: a port published beyond loopback other than the proxy's
    80/443 (Food Delivery check_published_ports.py: loopback binds are allowed), a service without a memory limit, and a
    TZ other than UTC."""
    refusals = []
    services = {}
    for name in COMPOSE_FILES:
        for service, spec in json.loads((Path(compose_dir)/name).read_text())['services'].items():
            merged = services.setdefault(service, {})
            for key, value in spec.items():
                if isinstance(value, dict) and isinstance(merged.get(key), dict):
                    merged[key] = {**merged[key], **value}
                elif key == 'ports':
                    merged[key] = (merged.get(key) or []) + list(value)
                else:
                    merged[key] = value
    for service, spec in sorted(services.items()):
        for host_ip, host_port, target in published(spec, env):
            if host_ip in LOOPBACK:
                continue  # operators reach these over SSH as localhost, as Food Delivery allows
            if service != 'proxy' or target not in PUBLIC_TARGETS or host_port != target:
                refusals.append(f'published_port:{service}:{host_ip}:{host_port}->{target}')
        if not spec.get('mem_limit') and not ((spec.get('deploy') or {}).get('resources') or {}).get('limits', {}).get('memory'):
            refusals.append(f'no_memory_limit:{service}')
        environment = spec.get('environment') or {}
        if isinstance(environment, list):
            environment = dict(item.split('=', 1) for item in environment if '=' in item)
        if environment.get('TZ') not in (None, 'UTC', 'Etc/UTC'):
            refusals.append(f'timezone_not_utc:{service}')
    return refusals


UTC_SCRIPT = r"""for id in $(__COMPOSE__ ps -q); do
  docker inspect --format '{{index .Config.Labels "com.docker.compose.service"}} {{range .Config.Env}}{{println .}}{{end}}' "$id" \
    | awk 'NR==1{s=$1} /^TZ=/{tz=substr($0,4)} END{print s, (tz==""?"unset":tz)}'
done
echo "host $(timedatectl show -p Timezone --value)"
"""


def utc_checks(text):
    """Every running container's TZ is unset (UTC in every base image Maps uses) or UTC, and the host runs UTC."""
    results = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2:
            results[f'utc:{parts[0]}'] = parts[1] in ('unset', 'UTC', 'Etc/UTC')
    return results


# ---------------------------------------------------------------- deploy stages
STAGES = ('pins', 'gates', 'configure', 'pull', 'up', 'images', 'utc', 'verify')
MUTATING = ('configure', 'pull', 'up')


def expect_noop(receipt):
    """`deploy --expect-noop`: every changing stage reused, nothing pulled, no container recreated, every check green."""
    stages = receipt['stages']
    return (all(stages.get(name) == 'reused' for name in MUTATING) and receipt['pulled'] == 0
            and receipt['containers_before'] == receipt['containers_after'] and receipt['passed'])


CONTAINERS = "for id in $(__COMPOSE__ ps -aq); do docker inspect --format '{{.Name}} {{.Id}}' \"$id\"; done | sort"
IMAGE_IDS = "docker images --no-trunc --format '{{.ID}}' | sort -u"


def parse_containers(text):
    return dict(line.split() for line in text.splitlines() if len(line.split()) == 2)


# ---------------------------------------------------------------- rollback from pin history
def previous_pin(name, repo=ROOT):
    """The pin file content before the latest change to deploy/pins/<name>.env, from git history (tag + digest)."""
    path = f'deploy/pins/{name}.env'
    commits = subprocess.run(['git', '-C', str(repo), 'log', '--format=%H', '-n', '2', '--', path], capture_output=True,
                             text=True, check=True).stdout.split()
    if len(commits) < 2:
        raise GateRefused(f'rollback_unavailable:{name}: no earlier pin in git history')
    return subprocess.run(['git', '-C', str(repo), 'show', f'{commits[1]}:{path}'], capture_output=True, text=True,
                          check=True).stdout


# ---------------------------------------------------------------- reconcile
def reconcile(found, expected, image_results):
    """Declared vs running services and image drift. Returns (results, undeclared)."""
    undeclared = sorted(set(found) - expected)
    results = {f'declared:{name}': name in found for name in sorted(expected)}
    results['no_undeclared'] = not undeclared
    results.update({f'drift:{k.split(":", 1)[1]}': v for k, v in image_results.items()})
    return results, undeclared


# ---------------------------------------------------------------- deploy log
def log_line(when, pins_sha256, result, receipt):
    return f'| {when} | `{pins_sha256[:16]}` | {result} | `{receipt}` |\n'


def append_log(when, pins_sha256, result, receipt, path=DEPLOY_LOG):
    if not path.is_file():
        path.write_text('# Maps deploy log (maps.labouffe.in)\n\nOne line per `stack.py deploy`, appended by '
                        '`scripts/deploy/operate.py` (Food Delivery `Deployment/DEPLOY_LOG.md` convention).\n\n'
                        '| UTC | Pins (SHA-256 of deploy/pins) | Result | Receipt |\n|---|---|---|---|\n')
    with path.open('a') as handle:
        handle.write(log_line(when, pins_sha256, result, receipt))


# ---------------------------------------------------------------- prune by pin reference
PRUNE_LIST = "docker images --no-trunc --format '{{.Repository}} {{.Digest}} {{.ID}}'; echo ---; docker ps -a --no-trunc --format '{{.Image}}' ; docker ps -aq | xargs -r docker inspect --format '{{.Image}}'"


def prune_candidates(text, registry, pinned_digests):
    """Image IDs under the Maps registry that no pin references and no container uses. Nothing else is touched."""
    listing, _, used = text.partition('---')
    used = set(used.split())
    candidates = []
    for line in listing.splitlines():
        parts = line.split()
        if len(parts) != 3:
            continue
        repository, digest, image_id = parts
        if repository.startswith(registry + '/') and digest not in pinned_digests and image_id not in used:
            candidates.append(image_id)
    return sorted(set(candidates))


# ---------------------------------------------------------------- backup and restore
COUNTS_SQL = ("SELECT n.nspname||'.'||c.relname, (xpath('/row/c/text()', query_to_xml(format('SELECT count(*) AS c FROM %I.%I', "
              "n.nspname, c.relname), false, true, '')))[1]::text FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
              "WHERE c.relkind IN ('r','p') AND n.nspname NOT IN ('pg_catalog','information_schema') AND n.nspname NOT LIKE 'pg_toast%' "
              "ORDER BY 1")
VERSION_SQL = 'SELECT coalesce(max(version), 0) FROM maps_migrations.versions'

BACKUP_SCRIPT = r"""set -euo pipefail
C="__COMPOSE__"
dir=__BACKUPS__; install -d -m 0700 "$dir"
name=maps-$(date -u +%Y%m%dT%H%M%SZ).dump
$C exec -T database pg_dump -U maps_bootstrap -d maps -Fc > "$dir/$name.tmp"
mv "$dir/$name.tmp" "$dir/$name"; chmod 0600 "$dir/$name"
(cd "$dir" && sha256sum "$name" > "$name.sha256")
for f in "$name" "$name.sha256"; do
  oci os object put --auth instance_principal --namespace __NAMESPACE__ --bucket-name __BUCKET__ --file "$dir/$f" --name "$f" --force >/dev/null
done
# Keep the newest __KEEP__ dumps in the bucket (names sort by time).
oci os object list --auth instance_principal --namespace __NAMESPACE__ --bucket-name __BUCKET__ --prefix maps- --all \
  --query 'data[].name' --raw-output | tr -d '[]", ' | grep -E '^maps-[0-9TZ]+\.dump$' | sort -r | tail -n +$((__KEEP__ + 1)) |
  while read -r old; do for f in "$old" "$old.sha256"; do
    oci os object delete --auth instance_principal --namespace __NAMESPACE__ --bucket-name __BUCKET__ --object-name "$f" --force >/dev/null
  done; done
ls -1t "$dir"/maps-*.dump | tail -n +2 | while read -r old; do rm -f "$old" "$old.sha256"; done
echo "backup=$name sha256=$(cut -c1-64 "$dir/$name.sha256")"
"""

RESTORE_SCRIPT = r"""set -uo pipefail
C="__COMPOSE__"
P=__PROJECT__; dir=$(mktemp -d); trap 'rm -rf "$dir"' EXIT
cleanup() { docker rm -f "$P-db" >/dev/null 2>&1; docker volume rm "$P-data" >/dev/null 2>&1; }
cleanup
name=__NAME__
if [ "__SOURCE__" = bucket ]; then
  [ "$name" = latest ] && name=$(oci os object list --auth instance_principal --namespace __NAMESPACE__ --bucket-name __BUCKET__ \
    --prefix maps- --all --query 'data[].name' --raw-output | tr -d '[]", ' | grep -E '^maps-[0-9TZ]+\.dump$' | sort | tail -1)
  for f in "$name" "$name.sha256"; do
    oci os object get --auth instance_principal --namespace __NAMESPACE__ --bucket-name __BUCKET__ --name "$f" --file "$dir/$f" >/dev/null || { echo failed:download; exit 1; }
  done
else
  cp __BACKUPS__/"$name" __BACKUPS__/"$name".sha256 "$dir/" || { echo failed:missing_local_backup; exit 1; }
fi
echo "backup=$name"
# The checksum is verified before anything is restored; a changed byte stops here.
(cd "$dir" && sha256sum -c --quiet "$name.sha256") || { echo failed:checksum; exit 1; }
image=$(docker inspect --format '{{.Config.Image}}' $($C ps -q database))
docker volume create --label com.docker.compose.project=$P "$P-data" >/dev/null
docker run -d --name "$P-db" --label com.docker.compose.project=$P --network none -e POSTGRES_USER=maps_bootstrap \
  -e POSTGRES_DB=maps -e POSTGRES_HOST_AUTH_METHOD=trust -v "$P-data":/var/lib/postgresql "$image" >/dev/null
for i in $(seq 60); do docker exec "$P-db" pg_isready -h 127.0.0.1 -U maps_bootstrap -d maps >/dev/null 2>&1 && break; sleep 2; done
docker exec "$P-db" psql -X -q -U maps_bootstrap -d maps -c 'SELECT 1' >/dev/null 2>&1 || { echo failed:scratch_database; cleanup; exit 1; }
docker cp "$dir/$name" "$P-db:/tmp/restore.dump" >/dev/null
docker exec "$P-db" pg_restore -U maps_bootstrap -d maps --no-owner --no-privileges --exit-on-error /tmp/restore.dump >/dev/null 2>"$dir/restore.err" \
  || { echo "failed:restore"; cleanup; exit 1; }
live() { printf '%s\n' "$1" | $C exec -T database psql -X -q -At -F ' ' -U maps_bootstrap -d maps; }
scratch() { printf '%s\n' "$1" | docker exec -i "$P-db" psql -X -q -At -F ' ' -U maps_bootstrap -d maps; }
version=$(cat <<'SQL'
__VERSION__
SQL
)
counts=$(cat <<'SQL'
__COUNTS__
SQL
)
echo "live_version=$(live "$version")"
echo "scratch_version=$(scratch "$version")"
live "$counts" > "$dir/live"
scratch "$counts" > "$dir/scratch"
echo "tables=$(wc -l < "$dir/live")"
cmp -s "$dir/live" "$dir/scratch" && echo counts=equal || { echo counts=differ; diff "$dir/live" "$dir/scratch" | grep '^[<>]' | cut -d' ' -f2 | sort -u | sed 's/^/differs:/'; }
cleanup
echo "left_containers=$(docker ps -aq --filter label=com.docker.compose.project=$P | wc -l)"
echo "left_volumes=$(docker volume ls -q --filter label=com.docker.compose.project=$P | wc -l)"
"""


def restore_checks(text):
    """restore-check passes only on equal schema versions and per-table row counts, and nothing left behind."""
    values = dict(line.split('=', 1) for line in text.splitlines() if '=' in line and not line.startswith('differs:'))
    return {
        'checksum_verified': 'failed:checksum' not in text and 'backup' in values,
        'restored': not any(line.startswith('failed:') for line in text.splitlines()),
        'schema_version_equal': bool(values.get('live_version')) and values.get('live_version') == values.get('scratch_version'),
        'row_counts_equal': values.get('counts') == 'equal' and int(values.get('tables') or 0) > 0,
        'scratch_removed': values.get('left_containers') == '0' and values.get('left_volumes') == '0',
    }


def render(script, **values):
    for key, value in values.items():
        script = script.replace(f'__{key.upper()}__', str(value))
    if re.search(r'__[A-Z]+__', script):
        raise GateRefused('unrendered placeholder: ' + re.search(r'__[A-Z]+__', script).group(0))
    return script
