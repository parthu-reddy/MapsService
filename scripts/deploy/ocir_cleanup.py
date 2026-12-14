#!/usr/bin/env python3
"""Delete unpinned images from the Maps OCIR repositories (`hyd.ocir.io/axboggo7hxqm/maps/*`).

Dry-run by default; pass `--apply` to delete manifests in OCIR. Always reads
`deploy/pins/*.env` through `scripts/deploy/pins.py`, refuses if any pin or the
configured registry is invalid, and refuses to delete in any repository whose
pinned tag or digest is missing in OCIR.

    python3 scripts/deploy/ocir_cleanup.py          # dry-run across all pinned repositories
    python3 scripts/deploy/ocir_cleanup.py --apply  # delete every unpinned manifest

Old images are found two ways: every tag the registry lists, and every digest ever pinned in the git history of
`deploy/pins/<name>.env`. The second catches images whose tag was reused (gateway is tagged by its Java commit,
so each rebuild moves the tag and leaves the previous manifest untagged, invisible to `tags/list`).
"""
import concurrent.futures
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pins  # noqa: E402

ACCEPT_MANIFESTS = ', '.join((
    'application/vnd.oci.image.index.v1+json',
    'application/vnd.docker.distribution.manifest.list.v2+json',
    'application/vnd.oci.image.manifest.v1+json',
    'application/vnd.docker.distribution.manifest.v2+json',
))
MAX_TAG_PAGES = 200
CHALLENGE_PARAM = re.compile(r'([A-Za-z_]+)="([^"]*)"')
LINK_NEXT = re.compile(r'<([^>]+)>\s*;\s*[^,]*\brel="?next"?', re.IGNORECASE)


class CleanupError(Exception):
    """Safe, non-credential error raised on registry or configuration failures."""


CLEANUP_WORKERS = 8  # concurrent repositories; each worker holds one token and one connection at a time


def registry_parts(registry_url=None):
    """Validate and split `hyd.ocir.io/axboggo7hxqm/maps` into `(host, prefix)`."""
    value = registry_url if registry_url is not None else pins.registry()
    expected = f'hyd.ocir.io/{pins.MAPS_NAMESPACE}/maps'
    if value != expected or any(forbidden in value for forbidden in pins.FORBIDDEN):
        raise CleanupError(f'refusing untrusted registry: {value!r}')
    host, prefix = value.split('/', 1)
    return host, prefix


def credentials(registry_host, env=None):
    """Return `(username, token)` from OCIR env vars or Docker credential config."""
    source = os.environ if env is None else env
    username = source.get('OCIR_USERNAME', '').strip()
    token = source.get('OCIR_TOKEN', '').strip()
    if username and token:
        return username, token

    docker_dir = Path(source['DOCKER_CONFIG']) if source.get('DOCKER_CONFIG') else Path.home()/'.docker'
    config_path = docker_dir/'config.json'
    if not config_path.is_file():
        raise CleanupError(f'credentials_missing: set OCIR_USERNAME/OCIR_TOKEN or log in ({config_path})')
    try:
        config = json.loads(config_path.read_text())
    except ValueError as failure:
        raise CleanupError('docker_config_invalid') from failure

    store = config.get('credsStore') or config.get('credStore')
    if store:
        try:
            proc = subprocess.run([f'docker-credential-{store}', 'get'], input=registry_host,
                                  text=True, capture_output=True, check=True)
            data = json.loads(proc.stdout)
            if data.get('Username') and data.get('Secret'):
                return data['Username'], data['Secret']
        except (OSError, subprocess.SubprocessError, ValueError) as failure:
            raise CleanupError(f'credential_helper_failed:{store}') from failure

    auths = config.get('auths') or {}
    for key in (registry_host, f'https://{registry_host}', f'https://{registry_host}/v2/'):
        raw = (auths.get(key) or {}).get('auth', '')
        if raw:
            try:
                decoded = base64.b64decode(raw).decode('utf-8')
            except (ValueError, UnicodeDecodeError) as failure:
                raise CleanupError('docker_auth_invalid') from failure
            if ':' in decoded:
                return tuple(decoded.split(':', 1))
    raise CleanupError(f'credentials_missing:{registry_host}')


def trusted_realm(realm_url, registry_host, allow_insecure=False):
    """Allow Basic auth only to HTTPS Oracle/OCIR endpoints (or loopback in tests)."""
    parsed = urllib.parse.urlparse(realm_url)
    host = (parsed.hostname or '').lower()
    if allow_insecure:
        return parsed.scheme in ('http', 'https') and host in ('127.0.0.1', 'localhost')
    if parsed.scheme != 'https' or not host:
        return False
    return host == registry_host.lower() or host.endswith('.ocir.io') or host.endswith('.oraclecloud.com')


def next_link(headers, current_url, base_url, expected_path_prefix):
    """Extract and validate the next pagination URL from HTTP `Link` headers."""
    values = headers.get_all('Link') or [] if hasattr(headers, 'get_all') else ([headers['Link']] if headers.get('Link') else [])
    base_parsed = urllib.parse.urlparse(base_url)
    for header in values:
        match = LINK_NEXT.search(header)
        if not match:
            continue
        candidate = urllib.parse.urljoin(current_url, match.group(1).strip())
        parsed = urllib.parse.urlparse(candidate)
        if parsed.scheme != base_parsed.scheme or parsed.netloc != base_parsed.netloc:
            raise CleanupError('pagination_origin_mismatch')
        if not parsed.path.startswith(expected_path_prefix):
            raise CleanupError('pagination_path_mismatch')
        return candidate
    return None


class RegistryClient:
    """Minimal Docker Registry V2 HTTP client scoped to one OCIR prefix."""

    def __init__(self, base_url, prefix, username, token, timeout=20, allow_insecure=False):
        self.base_url = base_url.rstrip('/')
        self.prefix = prefix.strip('/')
        self.username = username
        self.token = token
        self.timeout = timeout
        self.allow_insecure = allow_insecure
        self.host = urllib.parse.urlparse(self.base_url).hostname or ''
        self._opener = (urllib.request.build_opener(urllib.request.ProxyHandler({}))
                        if allow_insecure else urllib.request.build_opener())

    def _open(self, method, url, headers=None):
        req = urllib.request.Request(url, method=method, headers=headers or {})
        return self._opener.open(req, timeout=self.timeout)

    def bearer_token(self, repo):
        """Perform the V2 Bearer token exchange with `pull,push` scope (required for OCIR DELETE)."""
        probe_url = f'{self.base_url}/v2/{self.prefix}/{repo}/tags/list?n=1'
        try:
            with self._open('HEAD', probe_url):
                return None
        except urllib.error.HTTPError as challenge:
            code, header = challenge.code, challenge.headers.get('Www-Authenticate', '')
            challenge.close()
            if code != 401:
                raise CleanupError(f'auth_probe_failed:{repo}:{code}') from challenge
        except urllib.error.URLError as failure:
            raise CleanupError(f'auth_probe_unreachable:{repo}') from failure

        params = dict(CHALLENGE_PARAM.findall(header))
        realm = params.get('realm', '')
        if not trusted_realm(realm, self.host, allow_insecure=self.allow_insecure):
            raise CleanupError(f'untrusted_auth_realm:{repo}')
        service = params.get('service') or self.host
        # OCIR rejects scope containing "delete" (HTTP 400); a pull,push token is accepted for DELETE.
        scope = f'repository:{self.prefix}/{repo}:pull,push'
        query = urllib.parse.urlencode({'service': service, 'scope': scope})
        separator = '&' if '?' in realm else '?'
        token_url = f'{realm}{separator}{query}'
        basic = base64.b64encode(f'{self.username}:{self.token}'.encode('utf-8')).decode('ascii')
        try:
            with self._open('GET', token_url, {'Authorization': f'Basic {basic}'}) as resp:
                payload = json.loads(resp.read().decode('utf-8'))
        except urllib.error.HTTPError as failure:
            code = failure.code
            failure.close()
            raise CleanupError(f'token_exchange_failed:{repo}:{code}') from failure
        except (urllib.error.URLError, ValueError) as failure:
            raise CleanupError(f'token_exchange_invalid:{repo}') from failure
        token = payload.get('token') or payload.get('access_token')
        if not token:
            raise CleanupError(f'token_missing:{repo}')
        return token

    def _auth_headers(self, token, extra=None):
        headers = dict(extra or {})
        if token:
            headers['Authorization'] = f'Bearer {token}'
        return headers

    def tags(self, repo, token):
        """List every tag in `repo`, following Registry V2 `Link` pagination."""
        path_prefix = f'/v2/{self.prefix}/{repo}/'
        url = f'{self.base_url}{path_prefix}tags/list?n=1000'
        found, seen_urls = [], set()
        for _ in range(MAX_TAG_PAGES):
            if url in seen_urls:
                raise CleanupError(f'pagination_loop:{repo}')
            seen_urls.add(url)
            try:
                with self._open('GET', url, self._auth_headers(token)) as resp:
                    body = json.loads(resp.read().decode('utf-8'))
                    headers = resp.headers
            except urllib.error.HTTPError as failure:
                code = failure.code
                failure.close()
                if code == 404:
                    return []
                raise CleanupError(f'tags_list_failed:{repo}:{code}') from failure
            except (urllib.error.URLError, ValueError) as failure:
                raise CleanupError(f'tags_list_invalid:{repo}') from failure
            found.extend(body.get('tags') or [])
            url = next_link(headers, url, self.base_url, path_prefix)
            if not url:
                return list(dict.fromkeys(found))
        raise CleanupError(f'pagination_limit_exceeded:{repo}')

    def manifest(self, repo, reference, token):
        """Return `{parent, children, digests}` for one tag or digest; `None` if 404."""
        ref = urllib.parse.quote(reference, safe=':@')
        url = f'{self.base_url}/v2/{self.prefix}/{repo}/manifests/{ref}'
        try:
            with self._open('GET', url, self._auth_headers(token, {'Accept': ACCEPT_MANIFESTS})) as resp:
                parent = (resp.headers.get('Docker-Content-Digest') or '').strip()
                payload = json.loads(resp.read().decode('utf-8'))
        except urllib.error.HTTPError as failure:
            code = failure.code
            failure.close()
            if code == 404:
                return None
            raise CleanupError(f'manifest_fetch_failed:{repo}:{code}') from failure
        except (urllib.error.URLError, ValueError) as failure:
            raise CleanupError(f'manifest_fetch_invalid:{repo}') from failure
        if not pins.DIGEST.fullmatch(parent):
            raise CleanupError(f'manifest_digest_missing:{repo}')
        children = []
        for entry in payload.get('manifests') or ():
            child = (entry.get('digest') or '').strip()
            if pins.DIGEST.fullmatch(child) and child != parent and child not in children:
                children.append(child)
        return dict(parent=parent, children=children, digests={parent, *children})

    def delete_manifest(self, repo, digest, token, missing_ok=False):
        """Delete one manifest digest from `repo`."""
        if not pins.DIGEST.fullmatch(digest):
            raise CleanupError(f'invalid_digest:{repo}')
        url = f'{self.base_url}/v2/{self.prefix}/{repo}/manifests/{digest}'
        try:
            with self._open('DELETE', url, self._auth_headers(token)) as resp:
                if resp.status not in (200, 202):
                    raise CleanupError(f'delete_unexpected_status:{repo}:{resp.status}')
                return True
        except urllib.error.HTTPError as failure:
            code = failure.code
            failure.close()
            if code == 404 and missing_ok:
                return False
            raise CleanupError(f'delete_failed:{repo}:{code}') from failure
        except urllib.error.URLError as failure:
            raise CleanupError(f'delete_unreachable:{repo}') from failure


def pin_history(pins_dir, names):
    """Return `{name: {digest, ...}}` for every digest ever committed to `<pins_dir>/<name>.env`.

    Reads git history, so the checkout must be complete (`fetch-depth: 0`). A shallow or missing history is refused:
    cleaning without it would silently leave every untagged earlier build in the registry.
    """
    folder = Path(pins_dir).resolve()
    where = [folder]  # the first two calls run in the pins folder; then every call runs at the repository top

    def git(*args):
        proc = subprocess.run(['git', '-C', str(where[0]), *args], text=True, capture_output=True)
        if proc.returncode != 0:
            raise CleanupError(f'pin_history_unavailable:{args[0]}')
        return proc.stdout
    if git('rev-parse', '--is-shallow-repository').strip() != 'false':
        raise CleanupError('pin_history_shallow: check out with fetch-depth 0')
    top = Path(git('rev-parse', '--show-toplevel').strip()).resolve()
    where[0] = top  # pathspecs below are relative to the top, not to the pins folder
    history = {}
    for name in names:
        relative = (folder/f'{name}.env').relative_to(top).as_posix()
        digests = set()
        for commit in git('log', '--format=%H', '--', relative).split():
            proc = subprocess.run(['git', '-C', str(top), 'show', f'{commit}:{relative}'], text=True, capture_output=True)
            if proc.returncode != 0:
                continue  # the file was deleted in this commit
            for line in proc.stdout.splitlines():
                key, _, value = line.partition('=')
                if key.endswith('_DIGEST') and pins.DIGEST.fullmatch(value.strip()):
                    digests.add(value.strip())
        history[name] = digests
    return history


def plan_deletions(tag_manifests, pinned_tag, pinned_digest):
    """Compute `{keep, parents, children, stale_tags}` protecting the pinned manifest and its children.

    Refuses with `CleanupError` if `pinned_tag` is missing or its top-level digest disagrees with `pinned_digest`.
    """
    pinned_info = tag_manifests.get(pinned_tag)
    if not pinned_info:
        raise CleanupError(f'pinned_tag_missing:{pinned_tag}')
    if pinned_info['parent'] != pinned_digest:
        raise CleanupError(f"pinned_digest_mismatch:{pinned_tag}:expected={pinned_digest}:got={pinned_info['parent']}")
    protected = {pinned_digest} | set(pinned_info['digests'])
    parents = sorted({info['parent'] for tag, info in tag_manifests.items()
                      if tag != pinned_tag and info['parent'] not in protected})
    parent_set = set(parents)
    children = sorted({child for tag, info in tag_manifests.items() if tag != pinned_tag
                       for child in info['children'] if child not in protected and child not in parent_set})
    stale_tags = sorted(tag for tag in tag_manifests if tag != pinned_tag)
    return dict(keep=sorted(protected), parents=parents, children=children, stale_tags=stale_tags)


def clean_repository(client, repo, pin, apply=False, historic=()):
    """Inspect one OCIR repository and delete all unpinned manifests when `apply` is True.

    `historic` lists digests pinned earlier; any still in the registry is deleted too, tagged or not.
    """
    token = client.bearer_token(repo)
    repo_tags = client.tags(repo, token)
    if pin['tag'] not in repo_tags:
        raise CleanupError(f"{repo}:pinned_tag_missing:{pin['tag']}")
    tag_manifests = {}
    for tag in repo_tags:
        info = client.manifest(repo, tag, token)
        if info is None:
            if tag == pin['tag']:
                raise CleanupError(f"{repo}:pinned_manifest_missing:{pin['tag']}")
            continue
        tag_manifests[tag] = info
    plan = plan_deletions(tag_manifests, pin['tag'], pin['digest'])
    protected = set(plan['keep'])
    untagged = []
    for digest in sorted(set(historic) - protected - set(plan['parents']) - set(plan['children'])):
        info = client.manifest(repo, digest, token)
        if info is None:
            continue  # already gone
        untagged.append(digest)
        plan['parents'].append(info['parent'])
        plan['children'].extend(child for child in info['children']
                                if child not in protected and child not in plan['children'])
    plan['parents'] = sorted(set(plan['parents']))
    plan['children'] = sorted(set(plan['children']) - set(plan['parents']))
    deleted_parents, deleted_children = [], []
    if apply:
        for digest in plan['parents']:
            client.delete_manifest(repo, digest, token, missing_ok=False)
            deleted_parents.append(digest)
        for digest in plan['children']:
            if client.delete_manifest(repo, digest, token, missing_ok=True):
                deleted_children.append(digest)
    return dict(
        repo=repo,
        pinned_tag=pin['tag'],
        pinned_digest=pin['digest'],
        tags_total=len(tag_manifests),
        stale_tags=plan['stale_tags'],
        untagged_pinned_earlier=len(untagged),
        parents_planned=len(plan['parents']),
        children_planned=len(plan['children']),
        deleted_digests=len(deleted_parents) + len(deleted_children),
    )


def run_cleanup(pins_dir=pins.PINS, repos=None, apply=False, registry_url=None, client_factory=None, env=None,
                history=None):
    """Validate pins and run cleanup across all pinned repositories (or a selected subset).

    `history` maps a repository to digests pinned earlier (see `pin_history`); `main` always supplies it.
    """
    host, prefix = registry_parts(registry_url)
    found, failures = pins.load(Path(pins_dir))
    if failures:
        raise CleanupError('invalid_pins: ' + '; '.join(failures))
    selected = list(repos) if repos else sorted(found)
    unknown = [name for name in selected if name not in found]
    if unknown:
        raise CleanupError('unknown_repositories: ' + ', '.join(sorted(unknown)))
    username, token = credentials(host, env=env)
    client = (client_factory or RegistryClient)(f'https://{host}', prefix, username, token)
    results, errors = [], []
    # Each repository is independent and every call is a round trip to OCIR (publish-images run 49200166781: 348 s
    # serially), so CLEANUP_WORKERS repositories run at once; results and errors keep the repositories' order.
    with concurrent.futures.ThreadPoolExecutor(max_workers=CLEANUP_WORKERS) as pool:
        futures = [pool.submit(clean_repository, client, repo, found[repo], apply=apply, historic=(history or {}).get(repo, ()))
                   for repo in selected]
        for future in futures:
            try:
                results.append(future.result())
            except CleanupError as failure:
                errors.append(str(failure))
    return dict(registry=f'{host}/{prefix}', apply=apply, repositories=results, errors=errors)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--apply', action='store_true', help='actually delete unpinned OCIR manifests (dry-run by default)')
    parser.add_argument('--pins-dir', type=Path, default=pins.PINS, help='directory containing <name>.env pin files')
    parser.add_argument('--repo', action='append', dest='repos', help='limit cleanup to specific repository name(s)')
    args = parser.parse_args(argv)
    try:
        found, _ = pins.load(Path(args.pins_dir))
        history = pin_history(args.pins_dir, args.repos or sorted(found))
        summary = run_cleanup(pins_dir=args.pins_dir, repos=args.repos, apply=args.apply, history=history)
    except CleanupError as failure:
        print(f'FAIL {failure}', file=sys.stderr)
        return 1
    print(json.dumps(summary, indent=2))
    if summary['errors']:
        for error in summary['errors']:
            print(f'FAIL {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
