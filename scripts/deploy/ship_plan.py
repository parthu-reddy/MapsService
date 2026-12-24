#!/usr/bin/env python3
"""What a ship of one commit would build, send and restart, found without changing anything (FasterPipeline P6.2).

`plan(commit)` runs this file from a clean copy of exactly that commit (as preflight.py runs the checks), so the copy's
code decides and nothing uncommitted or ignored in the working folder can. The copy has its own runtime folder: the map
data is prepared there, and the checkout's web build is linked only when it is the build of this commit. It only reads.

A ship ends early only when every question was answered and every answer says nothing differs. Any exception, timeout,
missing or unreadable answer means it goes on, with the reason named.
"""
import argparse
import base64
import contextlib
import json
import os
import re
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import image_inputs  # noqa: E402
import operate  # noqa: E402
import pins  # noqa: E402
import preflight  # noqa: E402  (puts scripts/testing on the path)
import publish_plan  # noqa: E402
import remote  # noqa: E402
import service_inputs  # noqa: E402
import stack  # noqa: E402
import clean_group  # noqa: E402

DEPLOY = Path(__file__).resolve().parent
ROOT = DEPLOY.parents[1]
# Seconds the child may take: a clone, the map data (a few MB), and the server questions of `pending`.
LIMIT = 3*60
NAMES_SHOWN = 8
SECRET_SCRIPTS = ('vault_secrets.sh', 'internal_ca.sh')


def failing(checks):
    return sorted(name for name, passed in checks.items() if not passed)


def secrets_due(config, target):
    """`differs:<file>` for a private file whose Vault value is another one, `due` when a certificate is to be issued.
    This commit's own scripts answer, sent with the question, so nothing is placed on the server."""
    sent = '\n'.join(f"echo {base64.b64encode((DEPLOY/name).read_bytes()).decode()} | base64 -d > \"$work/{name}\""
                     for name in SECRET_SCRIPTS)
    answer = stack.secrets_step(target, 'secrets_check', f'''work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
{sent}
{stack.vault_environment(target)}
export MAPS_SECRETS_CHECK=1
rc=0; sh "$work/vault_secrets.sh" {stack.SERVER_RUNTIME}/private || rc=$?
[ "$rc" = 0 ] || {{ echo "failed: vault_check_rc_$rc"; exit 0; }}
sh "$work/internal_ca.sh" {stack.SERVER_RUNTIME}/private {config['certificate_days']} {config['certificate_renew_days']} {config['certificate_ca_days']} || rc=$?
[ "$rc" = 0 ] || {{ echo "failed: internal_ca_check_rc_$rc"; exit 0; }}
echo secrets_ok''')
    stack.secrets_certificates(config, target, check=True)  # every private file's mode and owner
    return sorted(line for line in answer.splitlines() if line != 'secrets_ok')


def job_files_differ(target, files, stage):
    """The files of a scheduled job (path -> text) that are not on the server as a deploy would write them."""
    expected = {path: stack.sha256_text(text) for path, text in files.items()}
    if not expected:
        return []
    found = remote.run(target, f"sha256sum {' '.join(expected)} 2>/dev/null || true", 'ship_plan', stage, root=True)
    held = {path: digest for digest, path in (line.split(maxsplit=1) for line in found.splitlines())}
    return sorted(path for path, digest in expected.items() if held.get(path) != digest)


def pending(config, target, images):
    """reason -> names of everything a deploy of this checkout would change or refuse on the server; {} when there is
    nothing. It only reads. A question that is not answered raises, so silence is never taken for "nothing"."""
    with remote.shared_connection(target):
        files = stack.managed(config, None, images)
        settings = stack.backup_settings()
        inputs, _ = stack.rollout_state(target)
        mounts, _ = stack.mount_checks(target, files)
        found = dict(
            files=stack.differences(stack.expected_listing(files), stack.remote_listing(target)),
            images=failing(stack.image_checks(stack.running_images(target), images)),
            services=failing(stack.status_checks(stack.services(target))),
            inputs=failing(inputs),
            mounts=failing(mounts),
            boot=failing(stack.boot_checks(remote.run(target, stack.BOOT_CHECK, 'ship_plan', 'boot_unit', root=True))),
            secrets=secrets_due(config, target),
            backups=job_files_differ(target, stack.schedule_files(target, settings), 'backup_files') + failing(stack.backup_status(target, settings)),
            logs=job_files_differ(target, stack.log_files(config), 'log_files') + failing(stack.log_status(config, target)))
    return {reason: names for reason, names in found.items() if names}


# ---------------------------------------------------------------- restarts (a prediction, for --plan)

VARIABLE = re.compile(r'\$\{([A-Z0-9_]+)(?:(:?[?-])([^}]*))?\}')


def interpolate(value, env):
    if isinstance(value, dict):
        return {key: interpolate(item, env) for key, item in value.items()}
    if isinstance(value, list):
        return [interpolate(item, env) for item in value]
    if not isinstance(value, str):
        return value
    return VARIABLE.sub(lambda m: env.get(m[1]) or (m[3] if m[2] and m[2].endswith('-') else ''), value)


def compose_documents(texts=None):
    """The production compose files of this commit, or the ones given."""
    return [json.loads(text) for text in texts or
            [(stack.ROOT/'deploy'/name).read_text() for name in operate.COMPOSE_FILES]]


def resolved(documents, env):
    """service -> its mounts, secret files, environment and dependencies, as far as a prediction needs them."""
    declared, files = set(), {}
    for document in documents:
        declared |= set(document.get('volumes') or {})
        files.update(interpolate({k: v['file'] for k, v in (document.get('secrets') or {}).items()}, env))
    found = {}
    for document in documents:
        for name, spec in interpolate(document['services'], env).items():
            row = found.setdefault(name, dict(mounts={}, secrets=[], environment={}, depends_on={}))
            for text in spec.get('volumes') or []:
                source, target, *mode = text.split(':')
                row['mounts'][target] = (source, source in declared, mode == ['ro'])
            row['secrets'] += [files[key] for key in spec.get('secrets') or []]
            row['environment'].update(spec.get('environment') or {})
            row['depends_on'].update(spec.get('depends_on') or {})
    return found


def placements():
    """(folder in secrets-init, private file) for every `place` line of install-secrets.sh."""
    text = (stack.ROOT/'deploy/install-secrets.sh').read_text().replace('\\\n', ' ')
    return [(folder, name) for folder, names in re.findall(r'^\s*place \S+ (/\S+) (.+)$', text, re.M)
            for name in names.split()]


def readers(services, paths):
    """The services that have one of these server paths as an input: service_inputs' mount and READ_LIVE rules."""
    private = f'{stack.SERVER_RUNTIME}/private/'
    copied = services.get(service_inputs.INSTALLER, {}).get('mounts', {})
    filled = set()  # volumes whose files secrets-init would write anew
    for folder, name in placements():
        if private + name in paths and folder in copied:
            filled.add(copied[folder][0])
    found = set()
    for service, row in services.items():
        if filled and any(volume and read_only and source in filled for source, volume, read_only in row['mounts'].values()):
            found.add(service)
        if set(row['secrets']) & set(paths):
            found.add(service)
        for target, (source, volume, read_only) in row['mounts'].items():
            if volume or not read_only:
                continue
            live = (service, target) in service_inputs.READ_LIVE
            if any(path == source or (not live and service_inputs.under(path, source)) for path in paths):
                found.add(service)
            if stack.SERVER_NATIONAL_MANIFEST in paths and service_inputs.under(source, stack.SERVER_NATIONAL):
                found.add(service)
    return found


def followed(services, restarting):
    """The services that restart, then every one that follows one of them."""
    graph, found = service_inputs.follows(services), set(restarting)
    while True:
        more = {name for name, names in graph.items() if name not in found and found & set(names)}
        if not more:
            return found
        found |= more


def redefined(old_documents, old_env, new_documents, new_env):
    """The services whose compose definition, or a variable it uses, differs between the server's files and these."""
    def rows(documents, env):
        found = {}
        for document in documents:
            for name, spec in document['services'].items():
                used = sorted({m[1] for m in VARIABLE.finditer(json.dumps(spec))})
                found.setdefault(name, []).append((spec, [(key, env.get(key)) for key in used]))
        return found
    old, new = rows(old_documents, old_env), rows(new_documents, new_env)
    return {name for name in new if old.get(name) != new[name]}


def predicted_restarts(config, target, images, found, build):
    """The services a deploy would be expected to restart, from what `pending` found and what is to be built."""
    env = dict(line.split('=', 1) for line in stack.environment(None, config, images).splitlines())
    services = resolved(compose_documents(), env)
    paths = set(found.get('files', []))
    private = f'{stack.SERVER_RUNTIME}/private/'
    secret = found.get('secrets', [])
    paths |= {private + line.split(':', 1)[1] for line in secret if line.startswith('differs:')}
    if 'due' in secret:  # which certificate is not said: every one that is placed
        paths |= {private + name for _, name in placements() if name.endswith(('.pem', '.p12'))}
    restarting = readers(services, paths)
    variables = {pins.IMAGES[name] for name in build if pins.IMAGES.get(name)}
    restarting |= {name for name, variable in stack.service_variables().items() if variable in variables}
    for reason in ('images', 'inputs', 'mounts', 'services'):
        restarting |= {line.split(':', 1)[1] for line in found.get(reason, []) if ':' in line}
    if 'differs:secrets.env' in secret:
        documents = compose_documents()
        restarting |= {name for document in documents for name, spec in document['services'].items()
                       if {m[1] for m in VARIABLE.finditer(json.dumps(spec))} & stack.SECRET_ENV}
    definitions = [f'{stack.SERVER_REPO}/deploy/{name}' for name in operate.COMPOSE_FILES]
    environment = f'{stack.SERVER_RUNTIME}/compose.env'  # holds no secret: those are in secrets.env
    if paths & {*definitions, environment}:
        held = [remote.run(target, f'cat {path}', 'ship_plan', 'definitions', root=True)
                for path in (environment, *definitions)]
        old_env = dict(line.split('=', 1) for line in held[0].splitlines())
        restarting |= redefined(compose_documents(held[1:]), old_env, compose_documents(), env)
    return sorted(followed(services, restarting & set(services)))


# ---------------------------------------------------------------- the child: runs inside the copy

def named(failure):
    """A finite name for why a question has no answer. Never an exception's free text."""
    if isinstance(failure, stack.CheckFailed):
        return str(failure)
    return getattr(failure, 'kind', None) or getattr(failure, 'code', None) or type(failure).__name__


def shown(names):
    more = len(names) - NAMES_SHOWN
    return ', '.join(names[:NAMES_SHOWN]) + (f' and {more} more' if more > 0 else '')


def web_current(config, checkout):
    """True when the checkout's web build is what build_web would make for this commit; only then it is linked here."""
    stack.map_data(config)
    held = checkout/stack.RUNTIME.relative_to(stack.ROOT)
    marker = held/'web.inputs'
    if not (marker.is_file() and (held/'web/index.html').is_file() and marker.read_text().strip() == stack.web_key(config)):
        return False
    for name in ('web', 'web.inputs'):
        (stack.RUNTIME/name).symlink_to(held/name)
    return True


def link_shipment(checkout):
    """managed() names the national files from the shipment national_services.py prepared here; deploy reads the same."""
    folder = stack.national_services.OUT
    held = checkout/folder.relative_to(stack.ROOT)
    if held.is_dir() and not folder.exists():
        folder.parent.mkdir(parents=True, exist_ok=True)
        folder.symlink_to(held)


def files_opened(work):
    """The files of this copy that `work` opened, recorded by Python itself rather than kept as a list here."""
    root, seen, recording = os.path.realpath(stack.ROOT), set(), [True]

    def record(event, args):
        if recording and event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)):
            path = os.path.realpath(os.fsdecode(args[0]))
            if path.startswith(root + os.sep):
                seen.add(path[len(root)+1:])
    sys.addaudithook(record)
    try:
        work()
    finally:
        recording.clear()
    return seen


def waiting_commits(config, images, commit, checkout, now=None):
    """(base, [(short sha, subject, hours old)]) of the commits since the last ship that change something served,
    oldest first. base is None when no earlier ship is recorded."""
    import pipeline_report
    import ship
    folder = checkout/ship.RECEIPTS.relative_to(ship.ROOT)
    receipts, _ = pipeline_report.read_receipts(folder, '*-ship.json', pipeline_report.read_ship)
    bases = [r['commit'] for r in receipts if r['passed'] and not r['nothing_to_ship'] and r['commit']]
    if not bases:
        return None, []
    base = bases[-1]
    served = {path.split('#')[0] for at in (commit, base) for image in image_inputs.images(at, stack.ROOT).values()
              for path in image.files} | {image_inputs.CONFIG}
    served |= files_opened(lambda: stack.managed(config, None, images))
    log = ship.run(['git', 'log', '--reverse', '--no-merges', '--name-only', '--format=%x00%H%x01%ct%x01%s',
                    f'{base}..{commit}'])
    found = []
    for block in log.split('\0')[1:]:
        head, *paths = block.split('\n')
        sha, stamp, subject = head.split('\x01', 2)
        if any(p in served or p.startswith('apps/web/') for p in paths if p) and not ship.is_pins_commit(sha)[0]:
            found.append((sha[:9], subject, round(((now or time.time()) - int(stamp)) / 3600, 1)))
    return base, found


def answer(commit, checkout, full):
    """What the parent reads: nothing (bool), the live capabilities, the named unknowns and the lines to print.
    `full` (--plan) asks the server even when a build is already known to be needed, and adds what is only information."""
    import ship
    unknown, lines = [], [f'ship plan of {commit[:12]} (the registry was not asked)']

    def ask(question, work):
        try:
            return True, work()
        except Exception as failure:
            unknown.append(f'{question}: {named(failure)}')
            return False, None
    if ship.full_sha('HEAD') != commit:
        raise ValueError('the copy is not of the commit')
    config = stack.load_config()
    decided, build = ask('images', lambda: publish_plan.decide(
        commit, exists=lambda name, digest: True, root=stack.ROOT, pins_dir=pins.PINS)['build'])
    if decided:
        lines.append('images to build: ' + ('; '.join(f"{n} ({i['reason']})" for n, i in build.items()) or 'none'))
    link_shipment(checkout)
    mapped, current = ask('web', lambda: web_current(config, checkout))
    if mapped:
        lines.append('web app: current' if current else 'web app: needs a build')
    found, capabilities, images = None, None, None
    if mapped and (full or (decided and not build and current)):
        def server():
            target = remote.load_target()
            compose = pins.compose_images()
            with remote.shared_connection(target):
                differs = pending(config, target, compose)
            if not current and 'files' in differs:  # there is no web build of this commit to compare with
                differs['files'] = [p for p in differs['files'] if not p.startswith(stack.WEB + '/')]
            return target, compose, {reason: names for reason, names in differs.items() if names}
        answered, value = ask('server', server)
        if answered:
            target, images, found = value
            lines.append('server: ' + ('nothing differs' if not found else 'differs'))
            lines += [f'  {reason}: {shown(names)}' for reason, names in found.items()]
            _, capabilities = ask('capabilities', ship.capabilities)
            if capabilities is not None:
                lines.append('required capabilities: live')
    else:
        lines.append('server: not asked')
    nothing = bool(not unknown and decided and not build and current is True and found == {} and capabilities is not None)
    if full:
        def waiting():
            return waiting_commits(config, images or pins.compose_images(), commit, checkout)
        try:
            base, commits = waiting()
            if base is None:
                lines.append('served commits waiting: unknown, no earlier ship receipt')
            else:
                lines.append(f'served commits waiting since {base[:9]}: {len(commits)}')
                lines += [f'  {sha} {subject} ({hours} h)' for sha, subject, hours in commits]
        except Exception as failure:  # information only
            lines.append(f'served commits waiting: unknown ({named(failure)})')
        if found is not None and decided:
            try:
                restarts = predicted_restarts(config, target, images, found, build)
                note = ', before the new images exist' if build else ''
                lines.append(f"restarts (a prediction{note}): {', '.join(restarts) or 'none'}")
            except Exception as failure:  # information only
                lines.append(f'restarts: unknown ({named(failure)})')
    lines += [f'unknown, so not "nothing": {reason}' for reason in unknown]
    lines.append('nothing to ship' if nothing else 'a ship goes on')
    return dict(commit=commit, nothing=nothing, capabilities=capabilities, unknown=unknown, lines=lines)


# ---------------------------------------------------------------- the parent

def keep_stderr_files(tree):
    """A failed server call keeps its stderr under the copy, which is about to go."""
    held = tree/'evidence/deploy/remote-stderr'
    if held.is_dir():
        remote.STDERR_DIR.mkdir(parents=True, exist_ok=True)
        for path in held.iterdir():
            shutil.copy2(path, remote.STDERR_DIR/path.name)


def child_answer(commit, full, folder, stopped):
    """The child's answer, or an exception naming why there is none."""
    tree = folder/'tree'
    clean_group.clone(ROOT, commit, tree)
    env = {k: v for k, v in os.environ.items() if k != 'PYTHONPATH' and not k.startswith('MAPS_')}
    env['MAPS_DEPLOY_TARGET'] = str(remote.target_path().resolve())
    argv = [sys.executable, str(tree/'scripts/deploy/ship_plan.py'), '--child', '--commit', commit, '--checkout',
            str(ROOT), '--out', str(folder/'answer.json'), *(['--full'] if full else [])]
    process = subprocess.Popen(argv, cwd=tree, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               start_new_session=True)
    started = time.monotonic()
    try:
        while process.poll() is None and not stopped:
            if time.monotonic() - started > LIMIT:
                raise TimeoutError
            time.sleep(0.05)
    finally:
        clean_group.end_group(process)
        keep_stderr_files(tree)
    if stopped or process.returncode:
        raise ChildProcessError
    found = json.loads((folder/'answer.json').read_text())
    if found['commit'] != commit or not isinstance(found['nothing'], bool) or not isinstance(found['lines'], list) \
            or (found['nothing'] and not isinstance(found['capabilities'], dict)):
        raise ValueError('not an answer')
    return found


def plan(commit, full=False):
    """The answer for `commit` (a full sha). It never raises for a question without an answer: nothing is then False.
    A SIGINT, SIGTERM or SIGHUP ends the child and removes the copy, then reaches whatever handled it before."""
    run_id, started = secrets.token_hex(8), time.monotonic()
    stopped = []
    previous = {s: signal.signal(s, lambda number, _: stopped.append(number)) for s in preflight.SIGNALS}
    folder = None
    try:
        try:
            copies = preflight.copies_folder()
            copies.mkdir(exist_ok=True)
            preflight.remove_stale(copies)
            folder = Path(tempfile.mkdtemp(prefix=f'{os.getpid()}-', dir=copies))
            found = dict(child_answer(commit, full, folder, stopped), answered=True)
        except Exception as failure:  # never a reason to end early
            kind = {'TimeoutError': 'plan_timeout', 'ChildProcessError': 'plan_child_failed',
                    'Refused': 'plan_copy_failed'}.get(type(failure).__name__, 'plan_answer_unreadable')
            found = dict(commit=commit, nothing=False, capabilities=None, unknown=[kind], answered=False,
                         lines=[f'unknown, so not "nothing": plan: {kind}', 'a ship goes on'])
        remote.log('ship_plan', 'answer', run_id, started, found['unknown'][0] if found['unknown'] else None)
        return found
    finally:
        if folder:
            clean_group.remove_tree(folder)
        for number, handler in previous.items():
            signal.signal(number, handler)
        if stopped:
            signal.raise_signal(stopped[0])
            raise SystemExit(128 + stopped[0])


def main(argv=None):
    parser = argparse.ArgumentParser(description='The child of plan(); run `ship.py --plan`.')
    parser.add_argument('--child', action='store_true', required=True)
    parser.add_argument('--commit', required=True)
    parser.add_argument('--checkout', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--full', action='store_true')
    args = parser.parse_args(argv)
    with contextlib.redirect_stdout(sys.stderr):
        found = answer(args.commit, args.checkout, args.full)
    args.out.write_text(json.dumps(found))
    return 0


if __name__ == '__main__':
    sys.exit(main())
