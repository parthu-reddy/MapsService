#!/usr/bin/env python3
"""What a ship of one commit would build, send and restart, found without changing anything (FasterPipeline P6.2)."""
import base64
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import remote  # noqa: E402
import stack  # noqa: E402

DEPLOY = Path(__file__).resolve().parent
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


def backup_files_differ(target, settings):
    """The files of the hourly backup that are not on the server as a deploy would write them."""
    expected = {path: stack.sha256_text(text) for path, text in stack.schedule_files(target, settings).items()}
    if not expected:
        return []
    found = remote.run(target, f"sha256sum {' '.join(expected)} 2>/dev/null || true", 'ship_plan', 'backup_files', root=True)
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
            backups=backup_files_differ(target, settings) + failing(stack.backup_status(target, settings)))
    return {reason: names for reason, names in found.items() if names}
